from typing import List
from sqlalchemy.orm import Session
from app.models.legal_chat import CyberLaw


def get_relevant_laws(db: Session, fraud_category: str) -> List[dict]:
    """Match detected fraud or manipulation category to verified Indian cyber laws in the database."""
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
        k in cat_lower for k in ("scam", "fraud", "phishing", "impersonation", "arrest", "otp", "upi", "deepfake", "manipulation")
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
