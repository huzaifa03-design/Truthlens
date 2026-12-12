import ipaddress
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import httpx
import joblib
import numpy as np
from sqlalchemy.orm import Session
from app.config import get_settings
from app.services.legal_helper import get_recommended_tutorial_slug, get_relevant_laws
from app.utils.ssrf import validate_public_url

settings = get_settings()

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly",
    "rebrand.ly", "cutt.ly", "rb.gy", "shorturl.at", "tiny.cc", "soo.gd",
}

SUSPICIOUS_URL_KEYWORDS = [
    "login", "verify", "update", "kyc", "secure", "account", "banking", "refund",
    "claim", "prize", "lottery", "bonus", "cashback", "otp", "wallet", "suspend",
    "blocked", "urgent", "confirm", "unlock", "signin", "webscr", "challan", "epay",
]

PROTECTED_BRANDS = [
    "sbi", "onlinesbi", "yono", "hdfc", "icici", "axis", "kotak", "pnb", "canara",
    "paytm", "phonepe", "gpay", "googlepay", "bhim", "npci", "uidai", "aadhaar",
    "epfo", "incometax", "parivahan", "indiapost", "amazon", "flipkart", "paypal",
    "microsoft", "apple", "whatsapp", "instagram", "facebook",
]

OFFICIAL_DOMAINS = {
    "sbi.co.in", "onlinesbi.sbi", "hdfcbank.com", "icicibank.com", "axisbank.com",
    "kotak.com", "paytm.com", "phonepe.com", "npci.org.in", "uidai.gov.in",
    "incometax.gov.in", "parivahan.gov.in", "cybercrime.gov.in", "rbi.org.in",
    "cert-in.org.in", "staysafeonline.in", "meity.gov.in", "indiacode.nic.in",
    "amazon.in", "amazon.com", "flipkart.com", "google.com", "microsoft.com",
}

SUSPICIOUS_TLDS = {
    "xyz", "top", "club", "online", "site", "website", "icu", "vip", "work",
    "click", "link", "loan", "buzz", "tk", "ml", "ga", "cf", "gq", "info",
}

# Synthetic/known test malicious domain patterns (never live-fetched)
KNOWN_SUSPICIOUS_PATTERNS = [
    "sbi-kyc", "hdfc-verify", "paytm-claim", "npci-refund", "challan-pay",
    "aadhaar-update", "lottery-winner", "phishing-demo.example",
]

URL_FEATURE_NAMES = [
    "url_length",
    "hostname_length",
    "path_length",
    "num_subdomains",
    "num_dots",
    "num_hyphens",
    "num_digits",
    "special_char_count",
    "has_ip_address",
    "is_https",
    "is_shortener",
    "has_punycode_or_non_ascii",
    "suspicious_keyword_count",
    "brand_impersonation_flag",
    "suspicious_tld_flag",
    "domain_entropy",
    "has_at_symbol",
    "has_double_slash_in_path",
]

_rf_model_cache = None
_rf_model_loaded = False


def _load_url_model():
    global _rf_model_cache, _rf_model_loaded
    if _rf_model_loaded:
        return _rf_model_cache
    _rf_model_loaded = True
    model_path = Path(settings.MODEL_DIR) / "url_rf_model.joblib"
    if model_path.exists():
        try:
            _rf_model_cache = joblib.load(model_path)
        except Exception:
            _rf_model_cache = None
    return _rf_model_cache


def reset_url_model_cache():
    global _rf_model_cache, _rf_model_loaded
    _rf_model_cache = None
    _rf_model_loaded = False


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def _is_official_or_subdomain(hostname: str) -> bool:
    return any(hostname == d or hostname.endswith(f".{d}") for d in OFFICIAL_DOMAINS)


def extract_url_features(url: str) -> Dict[str, Any]:
    """Deterministic feature extraction shared identically between ML training and runtime inference."""
    candidate = url.strip()
    if not candidate.lower().startswith(("http://", "https://")):
        candidate = "http://" + candidate

    parsed = urlparse(candidate)
    hostname = (parsed.hostname or "").lower()
    path_query = f"{parsed.path or ''}?{parsed.query or ''}".strip("?")

    labels = [p for p in hostname.split(".") if p]
    num_subdomains = max(0, len(labels) - 2)
    tld = labels[-1] if labels else ""

    has_ip = 0
    try:
        ipaddress.ip_address(hostname.strip("[]"))
        has_ip = 1
    except ValueError:
        if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", hostname):
            has_ip = 1

    is_https = 1 if parsed.scheme == "https" else 0
    is_shortener = 1 if hostname in URL_SHORTENERS or any(hostname.endswith(f".{s}") for s in URL_SHORTENERS) else 0

    has_punycode_or_non_ascii = 1 if ("xn--" in hostname or any(ord(c) > 127 for c in candidate)) else 0

    lower_full = candidate.lower()
    kw_hits = [kw for kw in SUSPICIOUS_URL_KEYWORDS if kw in lower_full]

    is_official = _is_official_or_subdomain(hostname)
    matched_brands = [b for b in PROTECTED_BRANDS if b in hostname and not is_official]
    brand_impersonation_flag = 1 if matched_brands else 0

    suspicious_tld_flag = 1 if tld in SUSPICIOUS_TLDS else 0
    special_char_count = sum(candidate.count(ch) for ch in ["@", "-", "_", "=", "&", "%", "$", "!", "~", "?"])
    num_digits = sum(c.isdigit() for c in hostname)
    domain_entropy = round(_shannon_entropy(hostname), 3)

    features = {
        "url_length": len(candidate),
        "hostname_length": len(hostname),
        "path_length": len(path_query),
        "num_subdomains": num_subdomains,
        "num_dots": candidate.count("."),
        "num_hyphens": hostname.count("-"),
        "num_digits": num_digits,
        "special_char_count": special_char_count,
        "has_ip_address": has_ip,
        "is_https": is_https,
        "is_shortener": is_shortener,
        "has_punycode_or_non_ascii": has_punycode_or_non_ascii,
        "suspicious_keyword_count": len(kw_hits),
        "brand_impersonation_flag": brand_impersonation_flag,
        "suspicious_tld_flag": suspicious_tld_flag,
        "domain_entropy": domain_entropy,
        "has_at_symbol": 1 if "@" in candidate else 0,
        "has_double_slash_in_path": 1 if "//" in (parsed.path or "") else 0,
        # Extra human-readable details
        "_hostname": hostname,
        "_matched_keywords": kw_hits,
        "_matched_brands": matched_brands,
        "_tld": tld,
        "_is_official": is_official,
    }
    return features


def features_to_vector(feat: Dict[str, Any]) -> np.ndarray:
    return np.array([[float(feat[name]) for name in URL_FEATURE_NAMES]], dtype=float)


async def _check_optional_reputation(url: str) -> Optional[Dict[str, Any]]:
    """Query Google Safe Browsing or VirusTotal only if API key configured and URL passes SSRF checks."""
    ok, _ = validate_public_url(url, resolve_dns=True)
    if not ok:
        return None

    if settings.GOOGLE_SAFE_BROWSING_API_KEY:
        endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={settings.GOOGLE_SAFE_BROWSING_API_KEY}"
        payload = {
            "client": {"clientId": "safenet-edu", "clientVersion": "1.0.0"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(endpoint, json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    matches = data.get("matches", [])
                    return {
                        "provider": "Google Safe Browsing",
                        "flagged": len(matches) > 0,
                        "details": matches,
                    }
        except Exception:
            return {"provider": "Google Safe Browsing", "flagged": None, "error": "Lookup unavailable"}
    return None


async def analyze_url(
    url: str,
    db: Optional[Session] = None,
    check_reputation: bool = False,
    external_consent: bool = False,
) -> Dict[str, Any]:
    raw_url = url.strip()
    is_valid, reason = validate_public_url(raw_url, resolve_dns=False)
    if not is_valid:
        return {
            "modality": "url",
            "input_summary": raw_url[:180],
            "risk_level": "High Risk" if "Blocked" in reason else "Inconclusive",
            "fraud_category": "Restricted / Invalid Target URL",
            "model_confidence": None,
            "model_name": None,
            "rule_risk_score": 0.9 if "Blocked" in reason else 0.3,
            "indicators": [
                {
                    "indicator_type": "ssrf_or_validation_guard",
                    "severity": "high" if "Blocked" in reason else "medium",
                    "description": reason,
                    "evidence": raw_url[:120],
                }
            ],
            "explanation": f"URL analysis stopped by safety validation: {reason}",
            "precautions": [
                "Do not open links pointing to local or private network addresses.",
                "Verify full public https:// web addresses before visiting.",
            ],
            "legal_references": [],
            "recommended_tutorial_slug": "phishing-attacks-explained",
            "metadata": {"ssrf_blocked": "Blocked" in reason},
        }

    feat = extract_url_features(raw_url)
    indicators: List[Dict[str, Any]] = []
    rule_score = 0.0

    if feat["has_ip_address"]:
        rule_score += 0.30
        indicators.append({
            "indicator_type": "raw_ip_address",
            "severity": "high",
            "description": "URL uses a raw numeric IP address instead of a registered domain name.",
            "evidence": feat["_hostname"],
        })

    if feat["brand_impersonation_flag"]:
        rule_score += 0.35
        indicators.append({
            "indicator_type": "brand_impersonation",
            "severity": "high",
            "description": f"Domain references trusted brand(s) ({', '.join(feat['_matched_brands'])}) outside official domains.",
            "evidence": feat["_hostname"],
        })

    if feat["has_punycode_or_non_ascii"]:
        rule_score += 0.30
        indicators.append({
            "indicator_type": "punycode_homoglyph",
            "severity": "high",
            "description": "Contains Punycode ('xn--') or non-ASCII lookalike characters that can disguise domains.",
            "evidence": feat["_hostname"],
        })

    if feat["is_shortener"]:
        rule_score += 0.22
        indicators.append({
            "indicator_type": "url_shortener",
            "severity": "medium",
            "description": "Uses a URL shortening service which conceals the true destination address.",
            "evidence": feat["_hostname"],
        })

    if not feat["is_https"]:
        rule_score += 0.14
        indicators.append({
            "indicator_type": "no_https",
            "severity": "medium",
            "description": "Connection uses unencrypted HTTP instead of HTTPS.",
            "evidence": "http://",
        })

    if feat["suspicious_keyword_count"] > 0:
        pts = min(0.25, 0.08 * feat["suspicious_keyword_count"])
        rule_score += pts
        indicators.append({
            "indicator_type": "suspicious_keywords",
            "severity": "medium" if feat["suspicious_keyword_count"] < 2 else "high",
            "description": f"Contains phishing-associated terms: {', '.join(feat['_matched_keywords'][:6])}.",
            "evidence": ", ".join(feat["_matched_keywords"][:6]),
        })

    if feat["num_subdomains"] >= 3:
        rule_score += 0.16
        indicators.append({
            "indicator_type": "excessive_subdomains",
            "severity": "medium",
            "description": f"Excessive subdomain nesting ({feat['num_subdomains']} subdomains) often used to mimic trusted URLs.",
            "evidence": feat["_hostname"],
        })

    if feat["url_length"] > 90 or feat["special_char_count"] >= 6 or feat["num_hyphens"] >= 3:
        rule_score += 0.12
        indicators.append({
            "indicator_type": "obfuscated_url_structure",
            "severity": "medium",
            "description": "Unusually long URL, multiple hyphens, or excessive special characters.",
            "evidence": f"length={feat['url_length']}, hyphens={feat['num_hyphens']}",
        })

    if feat["suspicious_tld_flag"]:
        rule_score += 0.14
        indicators.append({
            "indicator_type": "high_risk_tld",
            "severity": "medium",
            "description": f"Uses a domain extension (.{feat['_tld']}) frequently abused in disposable scam campaigns.",
            "evidence": f".{feat['_tld']}",
        })

    if any(pat in raw_url.lower() for pat in KNOWN_SUSPICIOUS_PATTERNS):
        rule_score += 0.35
        indicators.append({
            "indicator_type": "known_scam_pattern",
            "severity": "high",
            "description": "Matches known synthetic/phishing URL campaign pattern.",
            "evidence": feat["_hostname"],
        })

    if feat["has_at_symbol"]:
        rule_score += 0.25
        indicators.append({
            "indicator_type": "at_symbol_redirect",
            "severity": "high",
            "description": "Contains '@' symbol in URL which can obscure the actual target host.",
            "evidence": "@",
        })

    if feat["_is_official"]:
        rule_score = max(0.0, rule_score - 0.30)

    rule_risk_score = round(min(1.0, rule_score), 3)

    # Genuine ML Random Forest prediction if trained model exists
    model = _load_url_model()
    model_confidence: Optional[float] = None
    model_name: Optional[str] = None
    if model is not None:
        vec = features_to_vector(feat)
        try:
            probs = model.predict_proba(vec)[0]
            model_confidence = round(float(probs[1]), 3)
            model_name = "RandomForestPhishingClassifier"
        except Exception:
            model_confidence = None

    reputation_result = None
    if check_reputation and external_consent:
        reputation_result = await _check_optional_reputation(raw_url)
        if reputation_result and reputation_result.get("flagged") is True:
            rule_risk_score = max(rule_risk_score, 0.92)
            indicators.append({
                "indicator_type": "reputation_blocklist_hit",
                "severity": "high",
                "description": f"Flagged by {reputation_result['provider']}.",
                "evidence": raw_url[:100],
            })

    combined_signal = rule_risk_score
    if model_confidence is not None:
        combined_signal = round(0.55 * model_confidence + 0.45 * rule_risk_score, 3)

    # Ensure obvious strong rule hits aren't diluted if ML model sees an unseen pattern
    if rule_risk_score >= 0.65:
        combined_signal = max(combined_signal, rule_risk_score)
    if feat["_is_official"] and rule_risk_score < 0.2:
        combined_signal = min(combined_signal, 0.2)

    if combined_signal >= 0.65:
        risk_level = "High Risk"
        fraud_category = "Phishing / Brand Impersonation" if feat["brand_impersonation_flag"] else "Phishing / Malicious Link"
    elif combined_signal >= 0.30:
        risk_level = "Suspicious"
        fraud_category = "Suspicious / Unverified Link"
    else:
        risk_level = "Low Risk"
        fraud_category = "No Immediate Threat Indicators"

    explanation_parts = []
    if model_name and model_confidence is not None:
        explanation_parts.append(
            f"Evaluated by {model_name} (phishing probability: {model_confidence * 100:.1f}%) and deterministic URL heuristics (rule score: {rule_risk_score * 100:.0f}/100)."
        )
    else:
        explanation_parts.append(
            f"Evaluated in clearly labelled Rule-Based Detection Mode (rule score: {rule_risk_score * 100:.0f}/100) because the serialized ML model is not loaded."
        )
    if indicators:
        explanation_parts.append(f"Detected {len(indicators)} structural warning indicator(s).")
    else:
        explanation_parts.append("No structural phishing indicators were triggered in the URL string. Note that low risk does not guarantee website safety.")

    precautions = [
        "Do not enter passwords, OTPs, card CVVs, or UPI PINs on unverified websites.",
        "Open banking, payment, or government services by typing official bookmarks or using official mobile apps.",
        "Inspect the exact domain name immediately before the first single '/' in the URL.",
    ]
    if feat["is_shortener"]:
        precautions.insert(0, "Avoid clicking shortened URLs from unknown senders without verifying the destination.")

    legal_refs = get_relevant_laws(db, fraud_category) if db is not None else []

    return {
        "modality": "url",
        "input_summary": raw_url[:240],
        "risk_level": risk_level,
        "fraud_category": fraud_category,
        "model_confidence": model_confidence,
        "model_name": model_name or "RuleBasedURLAnalyzer",
        "rule_risk_score": rule_risk_score,
        "media_manipulation_status": "Not Applicable",
        "indicators": indicators,
        "explanation": " ".join(explanation_parts),
        "precautions": precautions,
        "legal_references": legal_refs,
        "recommended_tutorial_slug": get_recommended_tutorial_slug(fraud_category),
        "metadata": {
            "extracted_features": {k: v for k, v in feat.items() if not k.startswith("_")},
            "hostname": feat["_hostname"],
            "reputation_check": reputation_result,
            "detection_mode": "ml_plus_rules" if model_confidence is not None else "rule_based_only",
        },
    }
