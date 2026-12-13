"""
TruthLens Dataset Preparation Script.
Prepares public/synthetic datasets into structured ml/datasets/ subdirectories:
- text/SMSSpamCollection (UCI SMS Spam Collection, CC BY 4.0)
- text/indian_digital_fraud_dataset.csv (explicitly labelled synthetic Indian fraud examples)
- urls/url_phishing_benchmark.csv (safe synthetic + official URLs)
- qr/ synthetic QR evaluation manifest
- campaigns/demo_campaign_incidents.json
"""
import csv
import json
import shutil
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND_DIR))

from ml.datasets.acquire_datasets import (
    download_uci_sms_spam,
    write_indian_fraud_dataset,
    write_url_benchmark_dataset,
)

DATASETS_DIR = Path(__file__).resolve().parent


def prepare_all():
    uci_path = download_uci_sms_spam()
    ind_path = write_indian_fraud_dataset()
    url_path = write_url_benchmark_dataset()

    # Sync into structured subfolders
    text_dir = DATASETS_DIR / "text"
    urls_dir = DATASETS_DIR / "urls"
    qr_dir = DATASETS_DIR / "qr"
    campaigns_dir = DATASETS_DIR / "campaigns"
    for d in (text_dir, urls_dir, qr_dir, campaigns_dir):
        d.mkdir(parents=True, exist_ok=True)

    if uci_path and uci_path.exists():
        shutil.copy2(uci_path, text_dir / "SMSSpamCollection")
    if ind_path.exists():
        shutil.copy2(ind_path, text_dir / "indian_digital_fraud_dataset.csv")
    if url_path.exists():
        shutil.copy2(url_path, urls_dir / "url_phishing_benchmark.csv")

    # Synthetic QR test suite manifest
    qr_cases = [
        {"id": "qr_benign_url", "payload": "https://cybercrime.gov.in/", "expected_risk": "Low Risk", "category": "benign_url"},
        {"id": "qr_suspicious_url", "payload": "http://sbi-kyc-verify-login.example.xyz/update", "expected_risk": "High Risk", "category": "suspicious_url"},
        {"id": "qr_upi_scam", "payload": "upi://pay?pa=refunddesk@okicici&pn=Cashback%20Claim&am=4999&tn=Receive%20Refund", "expected_risk": "High Risk", "category": "upi_payment"},
        {"id": "qr_plain_text", "payload": "TruthLens Synthetic QR Test Token", "expected_risk": "Low Risk", "category": "plain_text"},
    ]
    (qr_dir / "synthetic_qr_suite.json").write_text(json.dumps(qr_cases, indent=2), encoding="utf-8")

    # Synthetic campaign correlation manifest
    demo_campaigns = {
        "is_demo_synthetic": True,
        "note": "Synthetic hackathon demonstration incidents only — never presented as real-world telemetry.",
        "incidents": [
            {"modality": "text", "category": "Fake Job Offer", "domain": "careers-vip-task.example.xyz", "upi": "taskdesk@okicici", "phone": "+919876543210"},
            {"modality": "image", "category": "Fake Job Offer", "domain": "careers-vip-task.example.xyz", "upi": "taskdesk@okicici", "phone": None},
            {"modality": "video", "category": "Fake Job Offer", "domain": "careers-vip-task.example.xyz", "upi": None, "phone": "+919876543210"},
        ],
    }
    (campaigns_dir / "demo_campaign_incidents.json").write_text(json.dumps(demo_campaigns, indent=2), encoding="utf-8")
    print("[OK] Prepared structured TruthLens datasets under ml/datasets/")


if __name__ == "__main__":
    prepare_all()
