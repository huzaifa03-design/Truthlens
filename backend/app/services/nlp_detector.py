import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import joblib
from sqlalchemy.orm import Session
from app.config import get_settings
from app.services.legal_helper import get_recommended_tutorial_slug, get_relevant_laws
from app.services.url_detector import analyze_url

settings = get_settings()

URL_REGEX = re.compile(r"(https?://[^\s<>\"'()]+|www\.[^\s<>\"'()]+)", re.IGNORECASE)
UPI_REGEX = re.compile(r"\b[a-zA-Z0-9._-]{2,64}@[a-zA-Z]{2,24}\b")
PHONE_REGEX = re.compile(r"(?:\+91[\-\s]?)?[6-9]\d{9}\b")

SCAM_RULES: List[Dict[str, Any]] = [
    {
        "category": "Digital Arrest Scam",
        "severity": "high",
        "weight": 0.45,
        "patterns": [
            r"\bdigital\s+arrest\b", r"\bcbi\b", r"\benforcement\s+directorate\b", r"\bnarcotics\b",
            r"\bcustoms\s+(?:parcel|department|seized)\b", r"\btrai\b.*\bdisconnect",
            r"\bskype\b.*\b(?:police|statement|investigation)\b", r"\bmoney\s+laundering\b.*\bverify\b",
            r"\brbi\s+(?:safe|verification|custody)\s+account\b", r"\bcyber\s+cell\s+warrant\b",
        ],
        "description": "Impersonates law enforcement or telecom regulators with 'digital arrest' or parcel-seizure coercion.",
    },
    {
        "category": "OTP Scam",
        "severity": "high",
        "weight": 0.42,
        "patterns": [
            r"\bshare\s+(?:your\s+)?otp\b", r"\bsend\s+(?:me\s+)?(?:the\s+)?otp\b",
            r"\botp\b.*\b(?:cancel|refund|verify|kyc|delivery)\b",
            r"\bcall\s+forwarding\b", r"\*401\*", r"\*\*21\*",
            r"\b6[\s-]?digit\s+(?:code|otp)\b.*\b(?:mistake|accidentally|forward)\b",
        ],
        "description": "Solicits an OTP, verification code, or USSD call-forwarding dial code.",
    },
    {
        "category": "Fake KYC Request",
        "severity": "high",
        "weight": 0.40,
        "patterns": [
            r"\bkyc\b.*\b(?:expired|suspend|blocked|update|pending|deactivate)\b",
            r"\bpan\s+card\b.*\b(?:update|blocked|suspend)\b",
            r"\baadhaar\b.*\b(?:kyc|update|suspend)\b",
            r"\bsim\b.*\b(?:block|deactivat|24\s*hours|2\s*hours)\b",
        ],
        "description": "Threatens account/SIM suspension for urgent KYC or PAN/Aadhaar update.",
    },
    {
        "category": "UPI Scam",
        "severity": "high",
        "weight": 0.40,
        "patterns": [
            r"\benter\s+(?:your\s+)?upi\s*pin\b.*\b(?:receive|cashback|refund|claim)\b",
            r"\bscan\s+(?:this\s+)?qr\b.*\b(?:receive|get\s+money|refund|advance)\b",
            r"\bcollect\s+request\b.*\b(?:approve|accept|refund)\b",
            r"\bupi\s*pin\b",
        ],
        "description": "Deceptively asks user to enter a UPI PIN or scan a QR code to receive money or refunds.",
    },
    {
        "category": "Investment Scam",
        "severity": "high",
        "weight": 0.38,
        "patterns": [
            r"\bguaranteed\s+(?:profit|return|income)\b", r"\bdouble\s+your\s+money\b",
            r"\b(?:daily|weekly)\s+(?:profit|return)\s+of\s+\d+%", r"\bvip\s+(?:trading|ipo|stock)\s+group\b",
            r"\binstitutional\s+(?:ipo|block\s+trade)\b", r"\bcrypto\s+(?:doubler|guaranteed)\b",
        ],
        "description": "Promises unrealistic or guaranteed investment returns via private chat/trading groups.",
    },
    {
        "category": "Fake Job Offer",
        "severity": "high",
        "weight": 0.36,
        "patterns": [
            r"\bwork\s+from\s+home\b.*\b(?:like|subscribe|rating|review|task)\b",
            r"\bearn\s+(?:rs\.?|inr|₹)?\s*\d{3,6}\s*(?:per\s+day|daily)\b",
            r"\b(?:registration|training|laptop|security)\s+fee\b",
            r"\bselected\s+without\s+interview\b", r"\bprepaid\s+task\b",
        ],
        "description": "Offers easy daily income or job selection requiring upfront fees or prepaid tasks.",
    },
    {
        "category": "Fake Cashback / Lottery",
        "severity": "high",
        "weight": 0.36,
        "patterns": [
            r"\bwon\s+(?:a\s+)?(?:lottery|jackpot|prize|car|iphone)\b",
            r"\bcongratulations\b.*\b(?:lucky\s+winner|claim\s+prize|cashback)\b",
            r"\b(?:gst|processing|release)\s+fee\b.*\b(?:prize|lottery|reward)\b",
            r"\bkbc\s+(?:lottery|winner)\b",
        ],
        "description": "Claims unsolicited lottery/prize winnings or cashback requiring action/fees.",
    },
    {
        "category": "Loan Scam",
        "severity": "high",
        "weight": 0.35,
        "patterns": [
            r"\binstant\s+loan\b.*\b(?:no\s+cibil|no\s+documents|zero\s+interest)\b",
            r"\bloan\s+(?:approved|sanctioned)\b.*\b(?:processing\s+fee|file\s+charge)\b",
            r"\binstall\b.*\bloan\.apk\b",
        ],
        "description": "Pushes suspicious instant loan offers demanding upfront fees or sideloaded APKs.",
    },
    {
        "category": "Banking Fraud",
        "severity": "high",
        "weight": 0.35,
        "patterns": [
            r"\baccount\b.*\b(?:debited|freeze|frozen|blocked|closed)\b.*\b(?:click|call|verify)\b",
            r"\bcredit\s+card\s+(?:points|limit)\b.*\b(?:expire|redeem|cvv)\b",
            r"\banydesk\b|\bteamviewer\b|\bquicksupport\b",
            r"\belectricity\s+bill\b.*\bdisconnect(?:ed)?\s+tonight\b",
        ],
        "description": "Uses bank freeze, card point expiry, remote-access apps, or utility disconnection threats.",
    },
    {
        "category": "Malicious APK / Malware",
        "severity": "high",
        "weight": 0.40,
        "patterns": [
            r"\.apk\b", r"\binstall\s+(?:this\s+)?app\s+from\s+(?:link|whatsapp)\b",
            r"\bwedding[_\s]?card\.apk\b|\bchallan[_\s]?pay\.apk\b",
        ],
        "description": "Encourages downloading an external .apk Android installer outside official app stores.",
    },
    {
        "category": "Phishing",
        "severity": "medium",
        "weight": 0.25,
        "patterns": [
            r"\bclick\s+(?:here|the\s+link)\s+(?:immediately|now|to\s+verify)\b",
            r"\bconfirm\s+your\s+(?:password|pin|cvv|bank\s+details)\b",
            r"\btraffic\s+(?:e-?challan|challan)\b.*\b(?:pay|click)\b",
        ],
        "description": "Directs recipient to click an urgent link to verify sensitive personal or payment details.",
    },
]

BENIGN_PROMO_PATTERNS = [
    r"\bunsubscribe\b", r"\bflat\s+\d+%\s+off\b", r"\bnewsletter\b", r"\bweekend\s+sale\b",
    r"\bfree\s+delivery\s+on\s+orders\b", r"\bapply\s+coupon\b",
]

_text_model_cache = None
_text_vectorizer_cache = None
_text_model_loaded = False


def _load_text_model():
    global _text_model_cache, _text_vectorizer_cache, _text_model_loaded
    if _text_model_loaded:
        return _text_model_cache, _text_vectorizer_cache
    _text_model_loaded = True
    model_path = Path(settings.MODEL_DIR) / "text_lr_model.joblib"
    vec_path = Path(settings.MODEL_DIR) / "text_tfidf.joblib"
    if model_path.exists() and vec_path.exists():
        try:
            _text_model_cache = joblib.load(model_path)
            _text_vectorizer_cache = joblib.load(vec_path)
        except Exception:
            _text_model_cache = None
            _text_vectorizer_cache = None
    return _text_model_cache, _text_vectorizer_cache


def reset_text_model_cache():
    global _text_model_cache, _text_vectorizer_cache, _text_model_loaded
    _text_model_cache = None
    _text_vectorizer_cache = None
    _text_model_loaded = False


def preprocess_text(text: str) -> str:
    cleaned = text.lower().strip()
    cleaned = re.sub(r"https?://\S+|www\.\S+", " URL_TOKEN ", cleaned)
    cleaned = re.sub(r"\b[a-z0-9._-]+@[a-z]+\b", " UPI_TOKEN ", cleaned)
    cleaned = re.sub(r"(?:rs\.?|inr|₹)\s*\d[\d,]*(?:\.\d+)?", " CURRENCY_TOKEN ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


async def analyze_text(
    text: str,
    db: Optional[Session] = None,
    channel: str = "message",
    source_modality: str = "text",
) -> Dict[str, Any]:
    raw_text = text.strip()
    lower_text = raw_text.lower()
    indicators: List[Dict[str, Any]] = []
    matched_categories: Dict[str, float] = {}
    rule_score = 0.0

    # 1. Rule-based fraud pattern scanning
    for rule in SCAM_RULES:
        hits = []
        for pat in rule["patterns"]:
            m = re.search(pat, lower_text, re.IGNORECASE)
            if m:
                hits.append(m.group(0))
        if hits:
            cat = rule["category"]
            matched_categories[cat] = matched_categories.get(cat, 0.0) + rule["weight"]
            rule_score += rule["weight"]
            indicators.append({
                "indicator_type": f"scam_pattern_{cat.lower().replace(' ', '_').replace('/', '_')}",
                "severity": rule["severity"],
                "description": rule["description"],
                "evidence": ", ".join(hits[:3])[:160],
            })

    # 2. Extract URLs and run them through URL detector
    extracted_urls = list(dict.fromkeys(URL_REGEX.findall(raw_text)))
    url_analyses = []
    for u in extracted_urls[:5]:
        normalized_u = u if u.lower().startswith(("http://", "https://")) else f"https://{u}"
        u_res = await analyze_url(normalized_u, db=None, check_reputation=False)
        url_analyses.append(u_res)
        if u_res["risk_level"] == "High Risk":
            rule_score += 0.35
            indicators.append({
                "indicator_type": "embedded_high_risk_url",
                "severity": "high",
                "description": f"Embedded link flagged as High Risk ({u_res['fraud_category']}).",
                "evidence": u[:140],
            })
        elif u_res["risk_level"] == "Suspicious":
            rule_score += 0.18
            indicators.append({
                "indicator_type": "embedded_suspicious_url",
                "severity": "medium",
                "description": "Embedded link exhibits suspicious structural features.",
                "evidence": u[:140],
            })

    # 3. Payment request & phone extraction
    upi_ids = list(dict.fromkeys(UPI_REGEX.findall(raw_text)))
    # Filter out obvious email providers from UPI handles
    email_domains = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "proton.me", "icloud.com"}
    suspected_upis = [u for u in upi_ids if u.split("@", 1)[1].lower() not in email_domains and "." not in u.split("@", 1)[1]]
    phones = list(dict.fromkeys(PHONE_REGEX.findall(raw_text)))

    payment_keywords = any(k in lower_text for k in ["pay", "transfer", "deposit", "fee", "rs", "inr", "₹", "upi", "bank account"])
    if suspected_upis and payment_keywords:
        rule_score += 0.18
        indicators.append({
            "indicator_type": "payment_request_upi",
            "severity": "medium",
            "description": "Message requests payment or references UPI handle(s).",
            "evidence": ", ".join(suspected_upis[:3]),
        })

    # 4. ML TF-IDF + Logistic Regression classification
    model, vectorizer = _load_text_model()
    model_confidence: Optional[float] = None
    model_name: Optional[str] = None
    if model is not None and vectorizer is not None:
        try:
            proc = preprocess_text(raw_text)
            vec = vectorizer.transform([proc])
            probs = model.predict_proba(vec)[0]
            model_confidence = round(float(probs[1]), 3)
            model_name = "TFIDF_LogisticRegressionScamClassifier"
        except Exception:
            model_confidence = None

    # 5. Distinguish harmless marketing spam from financial fraud
    promo_hits = [p for p in BENIGN_PROMO_PATTERNS if re.search(p, lower_text, re.IGNORECASE)]
    is_only_promotional_spam = bool(promo_hits) and not matched_categories and not suspected_upis and not any(
        u["risk_level"] == "High Risk" for u in url_analyses
    )

    rule_risk_score = round(min(1.0, rule_score), 3)

    if is_only_promotional_spam:
        combined_score = min(0.32, rule_risk_score)
        risk_level = "Low Risk"
        fraud_category = "General / Promotional Spam"
        indicators.append({
            "indicator_type": "promotional_marketing_only",
            "severity": "low",
            "description": "Contains promotional/marketing cues without financial fraud or credential-theft indicators.",
            "evidence": "Promotional language",
        })
    else:
        combined_score = rule_risk_score
        if model_confidence is not None:
            combined_score = round(0.45 * model_confidence + 0.55 * rule_risk_score, 3)
            if rule_risk_score >= 0.42:
                combined_score = max(combined_score, rule_risk_score)
            elif rule_risk_score == 0.0 and model_confidence >= 0.72:
                # ML flagged suspicious spam-like phrasing without financial fraud rules -> keep Suspicious, not automatic High Risk financial fraud
                combined_score = min(0.55, model_confidence * 0.65)

        if matched_categories:
            fraud_category = max(matched_categories.items(), key=lambda kv: kv[1])[0]
        elif any(u["risk_level"] == "High Risk" for u in url_analyses):
            fraud_category = "Phishing"
        elif model_confidence is not None and model_confidence >= 0.65:
            fraud_category = "General / Promotional Spam"
        else:
            fraud_category = "No Immediate Threat Indicators"

        if combined_score >= 0.60 or (rule_risk_score >= 0.42 and len(indicators) >= 1 and matched_categories):
            risk_level = "High Risk"
        elif combined_score >= 0.25 or len(indicators) >= 1:
            risk_level = "Suspicious"
        else:
            risk_level = "Low Risk"

    explanation_parts = []
    if model_name and model_confidence is not None:
        explanation_parts.append(
            f"NLP classifier {model_name} produced a spam/scam probability of {model_confidence * 100:.1f}%, evaluated alongside rule-based fraud indicators (rule score: {rule_risk_score * 100:.0f}/100)."
        )
    else:
        explanation_parts.append(
            f"Evaluated in Rule-Based Detection Mode (rule score: {rule_risk_score * 100:.0f}/100)."
        )
    if is_only_promotional_spam:
        explanation_parts.append("This appears to be general promotional spam rather than targeted financial fraud.")
    elif matched_categories:
        explanation_parts.append(f"Primary pattern matched: {fraud_category}.")
    else:
        explanation_parts.append("No high-confidence financial scam patterns were detected. Low risk does not guarantee safety.")

    precautions = [
        "Never share OTPs, UPI PINs, banking passwords, or card CVVs with anyone.",
        "Verify urgent bank, courier, or government claims exclusively through official apps or verified helplines.",
        "Do not install .apk files or remote-access apps received via SMS or WhatsApp.",
    ]
    if fraud_category == "Digital Arrest Scam":
        precautions.insert(0, "Disconnect immediately: Indian police/CBI/ED/TRAI never conduct 'digital arrests' over video calls.")

    legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []

    return {
        "modality": source_modality,
        "input_summary": raw_text[:220] + ("..." if len(raw_text) > 220 else ""),
        "risk_level": risk_level,
        "fraud_category": fraud_category,
        "model_confidence": model_confidence,
        "model_name": model_name or "RuleBasedNLPScamDetector",
        "rule_risk_score": rule_risk_score,
        "media_manipulation_status": "Not Applicable",
        "indicators": indicators,
        "explanation": " ".join(explanation_parts),
        "precautions": precautions,
        "legal_references": legal_refs,
        "recommended_tutorial_slug": get_recommended_tutorial_slug(fraud_category),
        "metadata": {
            "channel": channel,
            "extracted_urls": extracted_urls,
            "url_analyses": url_analyses,
            "suspected_upi_ids": suspected_upis,
            "extracted_phones": phones,
            "matched_categories": list(matched_categories.keys()),
            "detection_mode": "ml_plus_rules" if model_confidence is not None else "rule_based_only",
        },
    }
