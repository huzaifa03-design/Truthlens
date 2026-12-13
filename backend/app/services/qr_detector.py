import re
import time
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse
import cv2
import numpy as np
from sqlalchemy.orm import Session
from app.services.legal_helper import get_relevant_laws
from app.services.url_detector import analyze_url


def decode_qr_from_image_bytes(image_bytes: bytes) -> List[str]:
    """Decode QR code payloads from image bytes using OpenCV QRCodeDetector with preprocessing fallback."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return []

    detector = cv2.QRCodeDetector()
    results: List[str] = []

    try:
        ok, decoded_info, _, _ = detector.detectAndDecodeMulti(img)
        if ok and decoded_info:
            results.extend([d.strip() for d in decoded_info if d and d.strip()])
    except Exception:
        pass

    if not results:
        data, _, _ = detector.detectAndDecode(img)
        if data and data.strip():
            results.append(data.strip())

    if not results:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        for scale in (1.5, 2.0):
            resized = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
            data, _, _ = detector.detectAndDecode(resized)
            if data and data.strip():
                results.append(data.strip())
                break
            _, thresh = cv2.threshold(resized, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            data2, _, _ = detector.detectAndDecode(thresh)
            if data2 and data2.strip():
                results.append(data2.strip())
                break

    return list(dict.fromkeys(results))


def parse_upi_payload(payload: str) -> Optional[Dict[str, str]]:
    if not payload.lower().startswith("upi://"):
        return None
    parsed = urlparse(payload)
    qs = parse_qs(parsed.query)
    return {
        "payee_upi_id": (qs.get("pa", [""])[0] or "").strip(),
        "payee_name": (qs.get("pn", [""])[0] or "").strip(),
        "amount": (qs.get("am", [""])[0] or "").strip(),
        "transaction_note": (qs.get("tn", [""])[0] or "").strip(),
        "currency": (qs.get("cu", ["INR"])[0] or "INR").strip(),
        "merchant_code": (qs.get("mc", [""])[0] or "").strip(),
    }


async def analyze_qr_payload(payload: str, db: Optional[Session] = None) -> Dict[str, Any]:
    t0 = time.perf_counter()
    raw = payload.strip()
    indicators: List[Dict[str, Any]] = []
    rule_score = 0.0
    upi_details = parse_upi_payload(raw)
    url_result = None

    if upi_details is not None:
        fraud_category = "QR Code Payment Fraud"
        note_lower = (upi_details.get("transaction_note") or "").lower()
        name_lower = (upi_details.get("payee_name") or "").lower()
        suspicious_note_terms = ["cashback", "refund", "claim", "lottery", "reward", "prize", "receive", "verification", "kyc"]
        matched_terms = [t for t in suspicious_note_terms if t in note_lower or t in name_lower]

        indicators.append({
            "indicator_type": "upi_payment_qr",
            "source_modality": "qr",
            "severity": "medium",
            "description": "QR code encodes a UPI payment instruction. Decoded UPI IDs do not prove recipient legitimacy, and entering your UPI PIN always sends money.",
            "evidence": upi_details.get("payee_upi_id") or "upi://pay",
            "model_or_rule": "UPI QR Parser",
        })
        rule_score += 0.25

        if matched_terms:
            rule_score += 0.45
            indicators.append({
                "indicator_type": "deceptive_upi_note",
                "source_modality": "qr",
                "severity": "high",
                "description": f"UPI payee name or transaction note uses deceptive lure keyword(s): {', '.join(matched_terms)}.",
                "evidence": upi_details.get("transaction_note") or upi_details.get("payee_name"),
                "model_or_rule": "UPI Lure Rule",
            })

        if upi_details.get("amount"):
            try:
                amt = float(upi_details["amount"])
                if amt >= 10000:
                    rule_score += 0.15
                    indicators.append({
                        "indicator_type": "high_pre_filled_amount",
                        "source_modality": "qr",
                        "severity": "medium",
                        "description": f"QR code pre-fills a payment amount of {upi_details['currency']} {amt:,.2f}.",
                        "evidence": upi_details["amount"],
                        "model_or_rule": "UPI Amount Rule",
                    })
            except ValueError:
                pass

        if not upi_details.get("payee_name"):
            rule_score += 0.15
            indicators.append({
                "indicator_type": "missing_payee_name",
                "source_modality": "qr",
                "severity": "medium",
                "description": "UPI QR payload omits a human-readable Payee Name (`pn`).",
                "evidence": upi_details.get("payee_upi_id"),
                "model_or_rule": "UPI Metadata Rule",
            })

        risk_level = "High Risk" if rule_score >= 0.60 else "Suspicious"
        explanation = (
            "Decoded as a UPI payment QR code. TruthLens never initiates payments and a decoded UPI ID (`pa`) does not verify "
            "the identity or trustworthiness of the payee. Scanning a payment QR and entering your UPI PIN always debits money."
        )
    elif raw.lower().startswith(("http://", "https://")) or re.match(r"^[a-z0-9.-]+\.[a-z]{2,}(/|$)", raw.lower()):
        target_url = raw if raw.lower().startswith(("http://", "https://")) else f"https://{raw}"
        url_result = await analyze_url(target_url, db=db, check_reputation=False)
        indicators = list(url_result["indicators"])
        indicators.insert(0, {
            "indicator_type": "qr_encoded_url",
            "source_modality": "qr",
            "severity": "low" if url_result["risk_level"] == "Low Risk" else "medium",
            "description": "QR code encodes a web URL rather than plain text.",
            "evidence": target_url[:160],
            "model_or_rule": "OpenCV / ZXing QR Decoder",
        })
        rule_score = url_result.get("rule_risk_score") or 0.0
        risk_level = url_result["risk_level"]
        fraud_category = url_result["fraud_category"]
        explanation = f"QR code decoded to a web link. {url_result['explanation']}"
    else:
        fraud_category = "No Immediate Threat Indicators"
        risk_level = "Low Risk"
        explanation = "QR code contains plain text without an embedded URL or UPI payment instruction. Low risk does not guarantee safety."

    precautions = [
        "Remember: Entering your UPI PIN always sends money out of your account — never scan a QR code to receive money or refunds.",
        "A decoded UPI ID does not verify the recipient's identity; confirm the Payee Name with the merchant directly.",
        "Do not open shortened or unverified website links decoded from unknown public QR stickers.",
    ]

    legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []
    proc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    return {
        "modality": "qr",
        "input_summary": raw[:220],
        "risk_level": risk_level,
        "fraud_risk_level": risk_level,
        "manipulation_risk_level": "Not Applicable",
        "fraud_category": fraud_category,
        "model_confidence": url_result.get("model_confidence") if url_result else None,
        "model_name": url_result.get("model_name") if url_result else "OpenCV_QR_UPI_Analyzer",
        "model_version": "1.1.0",
        "model_availability": url_result.get("model_availability") if url_result else "Ready",
        "rule_risk_score": round(min(1.0, rule_score), 3),
        "media_manipulation_status": "Not Applicable",
        "processing_time_ms": proc_ms,
        "limitations": "QR decoding inspects payload structure without opening destination links or verifying real-world UPI merchant identity.",
        "indicators": indicators,
        "explanation": explanation,
        "precautions": precautions,
        "legal_references": legal_refs,
        "metadata": {
            "decoded_payload": raw,
            "payload_type": "upi" if upi_details else ("url" if url_result else "text"),
            "upi_details": upi_details,
            "url_analysis": url_result,
        },
    }
