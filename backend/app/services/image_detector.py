import io
import os
import re
import time
from typing import Any, Dict, List, Optional
import anyio
import cv2
import numpy as np
from PIL import Image, ImageChops
from sqlalchemy.orm import Session
from app.config import get_settings
from app.services.legal_helper import get_relevant_laws
from app.services.nlp_detector import analyze_text
from app.services.provenance_service import extract_image_provenance
from app.services.qr_detector import analyze_qr_payload, decode_qr_from_image_bytes

settings = get_settings()

_ocr_reader = None
_ocr_init_attempted = False
_img_manip_pipeline = None
_img_manip_attempted = False
_img_manip_error = ""


def get_easyocr_reader():
    global _ocr_reader, _ocr_init_attempted
    if _ocr_init_attempted:
        return _ocr_reader
    _ocr_init_attempted = True
    try:
        import easyocr
        download_ok = os.environ.get("SAFENET_OFFLINE_TEST_MODE") != "1"
        _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False, download_enabled=download_ok)
    except Exception:
        _ocr_reader = None
    return _ocr_reader


def _load_image_manipulation_pipeline():
    """
    Load a dedicated compatible AI/tampering image detector only when locally cached or enabled.
    Never uses a generic ImageNet classifier as a manipulation detector.
    """
    global _img_manip_pipeline, _img_manip_attempted, _img_manip_error
    if _img_manip_attempted:
        return _img_manip_pipeline
    _img_manip_attempted = True
    if os.environ.get("SAFENET_OFFLINE_TEST_MODE") == "1":
        _img_manip_error = "Skipped remote model check in offline test mode."
        return None
    try:
        from transformers import AutoImageProcessor, AutoModelForImageClassification, pipeline
        processor = AutoImageProcessor.from_pretrained(settings.IMAGE_MANIPULATION_MODEL_NAME, local_files_only=True)
        model = AutoModelForImageClassification.from_pretrained(settings.IMAGE_MANIPULATION_MODEL_NAME, local_files_only=True)
        _img_manip_pipeline = pipeline(
            "image-classification",
            model=model,
            image_processor=processor,
            device=-1,
        )
    except Exception as exc:
        _img_manip_pipeline = None
        _img_manip_error = f"Specialized AI-image detector '{settings.IMAGE_MANIPULATION_MODEL_NAME}' not cached locally ({str(exc)[:100]})."
    return _img_manip_pipeline


def extract_text_from_cv_image(img_bgr: np.ndarray) -> tuple[str, List[str], List[Dict[str, Any]], str]:
    """Preprocess image with OpenCV and extract text + bounding boxes via EasyOCR."""
    h, w = img_bgr.shape[:2]
    max_dim = 1600
    scale_applied = 1.0
    if max(h, w) > max_dim:
        scale_applied = max_dim / max(h, w)
        img_bgr = cv2.resize(img_bgr, (int(w * scale_applied), int(h * scale_applied)), interpolation=cv2.INTER_AREA)

    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_l = clahe.apply(l_chan)
    enhanced = cv2.cvtColor(cv2.merge((enhanced_l, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    reader = get_easyocr_reader()
    if reader is None:
        return "", [], [], "ocr_unavailable"

    try:
        raw_results = reader.readtext(enhanced, detail=1, paragraph=False)
        lines: List[str] = []
        boxes: List[Dict[str, Any]] = []
        eh, ew = enhanced.shape[:2]
        for entry in raw_results:
            if not isinstance(entry, (list, tuple)) or len(entry) < 2:
                continue
            pts, txt = entry[0], str(entry[1]).strip()
            conf = float(entry[2]) if len(entry) > 2 else None
            if not txt:
                continue
            lines.append(txt)
            xs = [float(p[0]) for p in pts]
            ys = [float(p[1]) for p in pts]
            boxes.append({
                "text": txt,
                "confidence": round(conf, 3) if conf is not None else None,
                "bbox_norm": [
                    round(min(xs) / max(1, ew), 4),
                    round(min(ys) / max(1, eh), 4),
                    round((max(xs) - min(xs)) / max(1, ew), 4),
                    round((max(ys) - min(ys)) / max(1, eh), 4),
                ],
            })
        return "\n".join(lines), lines, boxes, "easyocr"
    except Exception:
        return "", [], [], "ocr_failed"


def _analyze_image_manipulation_ela(image_bytes: bytes) -> Dict[str, Any]:
    """Run dedicated AI-image detector if locally cached, plus ELA compression & editor metadata checks."""
    pil_img = Image.open(io.BytesIO(image_bytes))
    info = pil_img.info or {}
    software_tag = str(info.get("Software") or info.get("software") or "").lower()
    editing_tools = [t for t in ("photoshop", "gimp", "canva", "picsart", "snapseed", "lightroom") if t in software_tag]

    rgb = pil_img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=90)
    buf.seek(0)
    recompressed = Image.open(buf)
    diff = ImageChops.difference(rgb, recompressed)
    extrema = diff.getextrema()
    max_diff = max(e[1] for e in extrema) if extrema else 0
    arr = np.asarray(diff, dtype=np.float32)
    mean_diff = float(np.mean(arr))
    std_diff = float(np.std(arr))

    # Optional dedicated AI-image detector
    clf = _load_image_manipulation_pipeline()
    ai_prob = None
    model_used = None
    if clf is not None:
        try:
            preds = clf(rgb)
            for p in preds:
                lbl = str(p.get("label", "")).lower()
                if "artificial" in lbl or "fake" in lbl or "ai" in lbl or "sdxl" in lbl:
                    ai_prob = max(ai_prob or 0.0, float(p.get("score", 0.0)))
            model_used = settings.IMAGE_MANIPULATION_MODEL_NAME
        except Exception:
            ai_prob = None

    if ai_prob is not None:
        status = "High Risk" if ai_prob >= 0.70 else ("Suspicious" if ai_prob >= 0.40 else "Low Risk")
    elif editing_tools or (std_diff > 15.0 and max_diff > 90):
        status = "Suspicious"
    else:
        status = "Inconclusive"

    return {
        "status": status,
        "model_used": model_used,
        "model_confidence": round(ai_prob, 3) if ai_prob is not None else None,
        "model_availability": "Ready" if model_used else f"Checkpoint missing ({_img_manip_error or 'Not cached'})",
        "editing_tools_detected": editing_tools,
        "ela_mean": round(mean_diff, 2),
        "ela_std": round(std_diff, 2),
        "ela_max": int(max_diff),
    }


async def analyze_image_bytes(
    image_bytes: bytes,
    filename: str,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    try:
        pil_check = Image.open(io.BytesIO(image_bytes))
        pil_check.verify()
        img_format = (pil_check.format or "").upper()
    except Exception:
        raise ValueError("Uploaded file is not a valid JPG, JPEG, PNG, or WEBP image.")

    if img_format not in {"JPEG", "JPG", "PNG", "WEBP"}:
        raise ValueError(f"Unsupported image format '{img_format}'. Allowed: JPG, JPEG, PNG, WEBP.")

    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img_bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError("Unable to decode image pixels safely.")

    indicators: List[Dict[str, Any]] = []
    rule_score = 0.0

    extracted_text, text_lines, ocr_boxes, ocr_engine = await anyio.to_thread.run_sync(extract_text_from_cv_image, img_bgr)
    if ocr_engine != "easyocr":
        indicators.append({
            "indicator_type": "ocr_engine_notice",
            "source_modality": "image_ocr",
            "severity": "low",
            "description": "EasyOCR model weights unavailable; visual QR, provenance, and forensic checks still ran.",
            "evidence": ocr_engine,
            "model_or_rule": "EasyOCR",
        })

    payment_screenshot_terms = [
        r"\bpaid\s+to\b", r"\bpayment\s+successful\b", r"\btransaction\s+successful\b",
        r"\bupi\s+ref\s*no\b", r"\butr\b", r"\bdebited\s+from\b", r"\bgoogle\s+pay\b", r"\bphonepe\b", r"\bpaytm\b",
    ]
    is_payment_screenshot = any(re.search(p, extracted_text, re.IGNORECASE) for p in payment_screenshot_terms)

    nlp_result = None
    suspicious_snippets: List[str] = []
    if extracted_text.strip():
        nlp_result = await analyze_text(extracted_text, db=None, channel="image_ocr", source_modality="image_ocr")
        for ind in nlp_result.get("indicators", []):
            ev = ind.get("evidence") or ""
            matched_box = None
            for b in ocr_boxes:
                if ev and any(tok in b["text"].lower() for tok in ev.lower().split()[:2] if len(tok) >= 3):
                    matched_box = b["bbox_norm"]
                    break
            indicators.append({**ind, "bounding_box": matched_box})
            if ev:
                suspicious_snippets.append(ev)
        rule_score = max(rule_score, float(nlp_result.get("rule_risk_score") or 0.0))

    qr_payloads = await anyio.to_thread.run_sync(decode_qr_from_image_bytes, image_bytes)
    qr_analyses = []
    for qp in qr_payloads[:3]:
        q_res = await analyze_qr_payload(qp, db=None)
        qr_analyses.append(q_res)
        if q_res["risk_level"] in ("High Risk", "Suspicious"):
            rule_score = max(rule_score, float(q_res.get("rule_risk_score") or 0.45))
        indicators.extend(q_res.get("indicators", []))

    ela_info = await anyio.to_thread.run_sync(_analyze_image_manipulation_ela, image_bytes)
    provenance = await anyio.to_thread.run_sync(extract_image_provenance, image_bytes, db)

    manipulation_risk = ela_info["status"]
    if ela_info["editing_tools_detected"]:
        indicators.append({
            "indicator_type": "image_editor_metadata",
            "source_modality": "image_forensics",
            "severity": "medium",
            "description": f"Image metadata references editing software: {', '.join(ela_info['editing_tools_detected'])}.",
            "evidence": ", ".join(ela_info["editing_tools_detected"]),
            "model_or_rule": "EXIF Metadata Check",
        })
    elif manipulation_risk == "Suspicious" and not ela_info["model_used"]:
        indicators.append({
            "indicator_type": "ela_compression_anomaly",
            "source_modality": "image_forensics",
            "severity": "medium",
            "description": "Error Level Analysis observed uneven JPEG recompression patterns (heuristic cue only, not proof of tampering).",
            "evidence": f"ELA std={ela_info.get('ela_std')}",
            "model_or_rule": "ELA Forensics",
        })

    if is_payment_screenshot:
        indicators.append({
            "indicator_type": "payment_screenshot_warning",
            "source_modality": "image_ocr",
            "severity": "medium",
            "description": "Image resembles a digital payment confirmation screenshot. Screenshots can be forged and are NOT proof of settled payment.",
            "evidence": "Payment receipt text detected",
            "model_or_rule": "Payment Screenshot Guard",
        })
        rule_score = max(rule_score, 0.35)

    fraud_category = "No Immediate Threat Indicators"
    if nlp_result and nlp_result["fraud_category"] != "No Immediate Threat Indicators":
        fraud_category = nlp_result["fraud_category"]
    elif qr_analyses:
        fraud_category = qr_analyses[0]["fraud_category"]
    elif is_payment_screenshot:
        fraud_category = "Unverified Payment Screenshot"

    fraud_conf = nlp_result.get("model_confidence") if nlp_result else None

    if rule_score >= 0.60 or (nlp_result and nlp_result["risk_level"] == "High Risk"):
        fraud_risk = "High Risk"
    elif rule_score >= 0.25 or any(i["indicator_type"] != "ocr_engine_notice" and i["source_modality"] != "image_forensics" for i in indicators):
        fraud_risk = "Suspicious"
    elif not extracted_text.strip() and not qr_payloads and ocr_engine != "easyocr":
        fraud_risk = "Inconclusive"
    else:
        fraud_risk = "Low Risk"

    explanation_parts = [
        f"Image '{filename}' ({img_format}) evaluated independently for Fraud Risk ({fraud_risk}) and Media Manipulation ({manipulation_risk})."
    ]
    if extracted_text.strip():
        explanation_parts.append(f"EasyOCR extracted {len(text_lines)} text block(s) with bounding boxes for NLP scam analysis.")
    if qr_payloads:
        explanation_parts.append(f"Decoded {len(qr_payloads)} embedded QR code(s).")
    if is_payment_screenshot:
        explanation_parts.append("Never treat a payment screenshot as proof of funds; verify in your official bank app.")
    if manipulation_risk == "Inconclusive":
        explanation_parts.append(f"Manipulation detection is Inconclusive ({ela_info['model_availability']}).")

    precautions = [
        "Never accept a payment screenshot as proof of a completed transfer — verify settled balance inside your official bank or UPI app.",
        "Do not call helpline numbers or visit URLs extracted from suspicious screenshot notices or job posters.",
        "Preserve original uncropped images and metadata if filing a cybercrime complaint on 1930 or cybercrime.gov.in.",
    ]

    legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []
    proc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "modality": "image",
        "input_summary": f"Image: {filename} ({img_format})",
        "risk_level": fraud_risk,
        "fraud_risk_level": fraud_risk,
        "manipulation_risk_level": manipulation_risk,
        "fraud_category": fraud_category,
        "model_confidence": fraud_conf,
        "manipulation_model_confidence": ela_info.get("model_confidence"),
        "model_name": f"{nlp_result.get('model_name') if nlp_result else 'EasyOCR+NLP'} | {ela_info.get('model_used') or 'ELA_Metadata_Forensics'}",
        "model_version": "1.1.0",
        "model_availability": f"OCR: {ocr_engine} | Manip: {ela_info['model_availability']}",
        "rule_risk_score": round(min(1.0, rule_score), 3),
        "media_manipulation_status": manipulation_risk,
        "processing_time_ms": proc_ms,
        "limitations": (
            "Screenshots compressed by messaging apps often lose EXIF/C2PA metadata and exhibit JPEG recompression variance; "
            "specialized AI-image manipulation returns Inconclusive unless its pretrained checkpoint is cached locally."
        ),
        "provenance": provenance,
        "indicators": indicators,
        "highlighted_phrases": nlp_result.get("highlighted_phrases", []) if nlp_result else [],
        "explanation": " ".join(explanation_parts),
        "precautions": precautions,
        "legal_references": legal_refs,
        "metadata": {
            "image_format": img_format,
            "extracted_text": extracted_text,
            "ocr_boxes": ocr_boxes,
            "suspicious_text_snippets": list(dict.fromkeys(suspicious_snippets)),
            "highlighted_phrases": nlp_result.get("highlighted_phrases", []) if nlp_result else [],
            "extracted_urls": nlp_result["metadata"]["extracted_urls"] if nlp_result else [],
            "suspected_upi_ids": nlp_result["metadata"]["suspected_upi_ids"] if nlp_result else [],
            "extracted_phones": nlp_result["metadata"]["extracted_phones"] if nlp_result else [],
            "qr_payloads": qr_payloads,
            "qr_analyses": qr_analyses,
            "manipulation_forensics": ela_info,
            "provenance": provenance,
            "is_payment_screenshot": is_payment_screenshot,
            "ocr_engine": ocr_engine,
        },
    }
