from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.legal_chat import CyberLaw

FRAUD_TO_TUTORIAL = {
    "Phishing": "phishing-attacks-explained",
    "OTP Scam": "otp-scam-defense",
    "UPI Scam": "upi-fraud-prevention",
    "QR Code Payment Fraud": "qr-code-scam-awareness",
    "Digital Arrest Scam": "digital-arrest-scams",
    "Fake Job Offer": "online-job-task-scams",
    "Investment Scam": "investment-trading-scams",
    "Deepfake / Impersonation Scam": "deepfake-voice-video-awareness",
    "Banking Fraud": "upi-fraud-prevention",
    "Fake KYC Request": "phishing-attacks-explained",
    "Fake Cashback / Lottery": "upi-fraud-prevention",
    "Loan Scam": "online-job-task-scams",
    "Online Shopping Fraud": "online-shopping-fraud-guide",
    "Malicious APK / Malware": "password-2fa-hygiene",
    "General / Promotional Spam": "phishing-attacks-explained",
    "No Immediate Threat Indicators": "password-2fa-hygiene",
}


def get_relevant_laws(db: Session, fraud_category: str) -> List[dict]:
    """Match detected fraud category to verified Indian cyber laws in the database."""
    laws = db.query(CyberLaw).all()
    matched = []
    cat_lower = fraud_category.lower()
    for law in laws:
        cats = [c.lower() for c in (law.fraud_categories or [])]
        if any(c in cat_lower or cat_lower in c for c in cats):
            matched.append(
                {
                    "title": law.title,
                    "section_code": law.section_code,
                    "official_source_url": law.official_source_url,
                }
            )
    if not matched and any(
        k in cat_lower for k in ("scam", "fraud", "phishing", "impersonation", "arrest", "otp", "upi")
    ):
        for law in laws:
            if law.section_code in ("IT Act Sec. 66C", "IT Act Sec. 66D"):
                matched.append(
                    {
                        "title": law.title,
                        "section_code": law.section_code,
                        "official_source_url": law.official_source_url,
                    }
                )
    return matched[:4]


def get_recommended_tutorial_slug(fraud_category: str) -> Optional[str]:
    for key, slug in FRAUD_TO_TUTORIAL.items():
        if key.lower() in fraud_category.lower() or fraud_category.lower() in key.lower():
            return slug
    return "cybercrime-reporting-1930"
