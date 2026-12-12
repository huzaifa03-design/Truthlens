import io
import os
import re
from typing import Any, Dict, List, Optional
import anyio
import cv2
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
from sqlalchemy.orm import Session
from app.config import get_settings
from app.services.legal_helper import get_recommended_tutorial_slug, get_relevant_laws
from app.services.nlp_detector import URL_REGEX, analyze_text
from app.services.qr_detector import analyze_qr_payload, decode_qr_from_image_bytes

settings = get_settings()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
_ocr_reader = None
_ocr_init_attempted = False


def get_easyocr_reader():
    """Lazy-load EasyOCR reader; returns None gracefully if model weights cannot be loaded."""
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


def extract_text_from_cv_image(img_bgr: np.ndarray) -> tuple[str, List[str], str]:
    """Preprocess image with OpenCV and extract text via EasyOCR."""
    # Resize very large images to bound CPU time while keeping text crisp
    h, w = img_bgr.shape[:2]
    max_dim = 1600
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        img_bgr = cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

    # Contrast enhancement (CLAHE on luminance)
    lab = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced_l = clahe.apply(l_chan)
    enhanced = cv2.cvtColor(cv2.merge((enhanced_l, a_chan, b_chan)), cv2.COLOR_LAB2BGR)

    reader = get_easyocr_reader()
    if reader is None:
        return "", [], "ocr_unavailable"

    try:
        raw_results = reader.readtext(enhanced, detail=0, paragraph=True)
        lines = [str(line).strip() for line in raw_results if str(line).strip()]
        return "\n".join(lines), lines, "easyocr"
    except Exception:
        return "", [], "ocr_failed"


def _analyze_image_manipulation_ela(image_bytes: bytes) -> Dict[str, Any]:
    """Compute Error Level Analysis (ELA) variance and EXIF editing tool hints."""
    try:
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

        # High local ELA disparity or explicit editor metadata -> Potential Manipulation indicator
        suspicious_ela = bool(editing_tools) or (std_diff > 14.0 and max_diff > 85)
        status = "Potential Manipulation" if suspicious_ela else "Inconclusive"
        return {
            "status": status,
            "editing_tools_detected": editing_tools,
            "ela_mean": round(mean_diff, 2),
            "ela_std": round(std_diff, 2),
            "ela_max": int(max_diff),
        }
    except Exception:
        return {"status": "Inconclusive", "editing_tools_detected": []}


async def analyze_image_bytes(
    image_bytes: bytes,
    filename: str,
    db: Optional[Session] = None,
) -> Dict[str, Any]:
    # 1. Validate image via PIL & OpenCV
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

    # 2. OCR Extraction (run in worker thread so event loop never blocks)
    extracted_text, text_lines, ocr_engine = await anyio.to_thread.run_sync(extract_text_from_cv_image, img_bgr)
    if ocr_engine != "easyocr":
        indicators.append({
            "indicator_type": "ocr_engine_notice",
            "severity": "low",
            "description": "EasyOCR model weights are unavailable offline; visual QR and forensic checks still ran.",
            "evidence": ocr_engine,
        })

    # 3. Payment screenshot detection heuristic
    payment_screenshot_terms = [
        r"\bpaid\s+to\b", r"\bpayment\s+successful\b", r"\btransaction\s+successful\b",
        r"\bupi\s+ref\s*no\b", r"\butr\b", r"\bdebited\s+from\b", r"\bgoogle\s+pay\b", r"\bphonepe\b", r"\bpaytm\b",
    ]
    is_payment_screenshot = any(re.search(p, extracted_text, re.IGNORECASE) for p in payment_screenshot_terms)

    # 4. Run reusable NLP detector on extracted text
    nlp_result = None
    suspicious_snippets: List[str] = []
    if extracted_text.strip():
        nlp_result = await analyze_text(extracted_text, db=None, channel="image_ocr", source_modality="image")
        for ind in nlp_result.get("indicators", []):
            indicators.append(ind)
            if ind.get("evidence"):
                suspicious_snippets.append(ind["evidence"])
        rule_score = max(rule_score, float(nlp_result.get("rule_risk_score") or 0.0))

    # 5. QR detection inside the image
    qr_payloads = await anyio.to_thread.run_sync(decode_qr_from_image_bytes, image_bytes)
    qr_analyses = []
    for qp in qr_payloads[:3]:
        q_res = await analyze_qr_payload(qp, db=None)
        qr_analyses.append(q_res)
        if q_res["risk_level"] in ("High Risk", "Suspicious"):
            rule_score = max(rule_score, float(q_res.get("rule_risk_score") or 0.45))
        for q_ind in q_res.get("indicators", []):
            indicators.append(q_ind)

    # 6. Image manipulation / ELA check
    ela_info = await anyio.to_thread.run_sync(_analyze_image_manipulation_ela, image_bytes)
    manipulation_status = ela_info["status"]
    if ela_info["editing_tools_detected"]:
        rule_score = max(rule_score, 0.45)
        indicators.append({
            "indicator_type": "image_editor_metadata",
            "severity": "medium",
            "description": f"Image metadata references editing software: {', '.join(ela_info['editing_tools_detected'])}.",
            "evidence": ", ".join(ela_info["editing_tools_detected"]),
        })
    elif manipulation_status == "Potential Manipulation":
        rule_score = max(rule_score, 0.35)
        indicators.append({
            "indicator_type": "ela_compression_anomaly",
            "severity": "medium",
            "description": "Error Level Analysis detected uneven JPEG recompression patterns suggesting possible localized edits.",
            "evidence": f"ELA std={ela_info.get('ela_std')}",
        })

    if is_payment_screenshot:
        indicators.append({
            "indicator_type": "payment_screenshot_warning",
            "severity": "medium",
            "description": "Image resembles a digital payment confirmation screenshot. Screenshots can be forged and are NOT proof of settled payment.",
            "evidence": "Payment receipt text detected",
        })
        rule_score = max(rule_score, 0.35)

    # 7. Final fraud category & risk level
    fraud_category = "No Immediate Threat Indicators"
    if nlp_result and nlp_result["fraud_category"] != "No Immediate Threat Indicators":
        fraud_category = nlp_result["fraud_category"]
    elif qr_analyses:
        fraud_category = qr_analyses[0]["fraud_category"]
    elif is_payment_screenshot:
        fraud_category = "Unverified Payment Screenshot"

    model_confidence = nlp_result.get("model_confidence") if nlp_result else None
    model_name = nlp_result.get("model_name") if nlp_result else "OpenCV_EasyOCR_Forensics"

    if rule_score >= 0.60 or (nlp_result and nlp_result["risk_level"] == "High Risk"):
        risk_level = "High Risk"
    elif rule_score >= 0.25 or indicators:
        if len(indicators) == 1 and indicators[0]["indicator_type"] == "ocr_engine_notice":
            risk_level = "Inconclusive"
        else:
            risk_level = "Suspicious"
    elif not extracted_text.strip() and not qr_payloads:
        risk_level = "Inconclusive" if ocr_engine != "easyocr" else "Low Risk"
    else:
        risk_level = "Low Risk"

    explanation_parts = [
        f"Image '{filename}' ({img_format}) scanned via OpenCV preprocessing, QR detection, and Error Level Analysis."
    ]
    if extracted_text.strip():
        explanation_parts.append(f"Extracted {len(text_lines)} text line(s) for NLP scam inspection.")
    if qr_payloads:
        explanation_parts.append(f"Detected {len(qr_payloads)} embedded QR code(s).")
    if is_payment_screenshot:
        explanation_parts.append(
            "IMPORTANT: Never treat a payment screenshot as proof of a successful transaction. Always verify funds in your official banking app."
        )

    precautions = [
        "Never accept a payment screenshot as proof of a completed transfer — verify the credit inside your official bank or UPI app.",
        "Do not call helpline numbers or visit links extracted from suspicious screenshot notices.",
        "Keep original uncropped screenshots as evidence if reporting fraud on 1930 or cybercrime.gov.in.",
    ]

    legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []

    return {
        "modality": "image",
        "input_summary": f"Image: {filename} ({img_format})",
        "risk_level": risk_level,
        "fraud_category": fraud_category,
        "model_confidence": model_confidence,
        "model_name": model_name,
        "rule_risk_score": round(min(1.0, rule_score), 3),
        "media_manipulation_status": manipulation_status,
        "indicators": indicators,
        "explanation": " ".join(explanation_parts),
        "precautions": precautions,
        "legal_references": legal_refs,
        "recommended_tutorial_slug": get_recommended_tutorial_slug(fraud_category),
        "metadata": {
            "image_format": img_format,
            "extracted_text": extracted_text,
            "suspicious_text_snippets": list(dict.fromkeys(suspicious_snippets)),
            "extracted_urls": nlp_result["metadata"]["extracted_urls"] if nlp_result else [],
            "suspected_upi_ids": nlp_result["metadata"]["suspected_upi_ids"] if nlp_result else [],
            "qr_payloads": qr_payloads,
            "qr_analyses": qr_analyses,
            "manipulation_forensics": ela_info,
            "is_payment_screenshot": is_payment_screenshot,
            "ocr_engine": ocr_engine,
        },
    }
