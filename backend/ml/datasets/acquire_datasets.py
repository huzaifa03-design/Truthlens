"""
Dataset acquisition & preparation script for SafeNet.
1. Attempts to download the public UCI SMS Spam Collection (CC BY 4.0) if not already cached.
2. Generates/refreshes the structured Indian Digital Fraud labelled dataset (safe educational samples)
   and safe synthetic URL phishing benchmark CSV using `.example` / non-live test domains.
"""
import csv
import io
import zipfile
from pathlib import Path
import httpx

DATASETS_DIR = Path(__file__).resolve().parent
UCI_SMS_URL = "https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"


def download_uci_sms_spam() -> Path | None:
    target_tsv = DATASETS_DIR / "SMSSpamCollection"
    if target_tsv.exists():
        print(f"[OK] UCI SMS Spam Collection already present at {target_tsv}")
        return target_tsv

    print(f"Downloading UCI SMS Spam Collection from {UCI_SMS_URL}...")
    try:
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            resp = client.get(UCI_SMS_URL)
            resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            for name in zf.namelist():
                if name.endswith("SMSSpamCollection"):
                    target_tsv.write_bytes(zf.read(name))
                    print(f"[OK] Extracted {target_tsv}")
                    return target_tsv
    except Exception as exc:
        print(f"[WARN] Could not download UCI SMS Spam Collection ({exc}). Training will use local Indian fraud dataset.")
    return None


def write_indian_fraud_dataset() -> Path:
    """Create structured labelled Indian digital fraud dataset (label: 1=scam/fraud, 0=legitimate/benign)."""
    out_path = DATASETS_DIR / "indian_digital_fraud_dataset.csv"
    rows = [
        # Scam / Fraud (1)
        ("Your SBI YONO account KYC is expired and will be blocked in 2 hours. Update PAN at http://sbi-kyc-verify.example/login", 1, "Fake KYC Request"),
        ("Dear customer, your electricity meter will be disconnected tonight at 9 PM. Call 9876500001 and share OTP.", 1, "OTP Scam"),
        ("TRAI Notice: Your mobile number will be deactivated due to illegal parcel. Join Skype CBI Digital Arrest verification now.", 1, "Digital Arrest Scam"),
        ("Congratulations! You won Rs 25,00,000 in KBC lucky draw. Pay Rs 12,500 processing GST via UPI to claim.", 1, "Fake Cashback / Lottery"),
        ("Work from home part-time job: Earn Rs 5000 daily liking YouTube videos. Deposit Rs 2000 for VIP prepaid task.", 1, "Fake Job Offer"),
        ("Guaranteed 35% weekly return on VIP institutional IPO block trade. Join Telegram group and install trading.apk.", 1, "Investment Scam"),
        ("I sent Rs 4500 advance on OLX. Scan this QR code and enter your UPI PIN to receive money in your account.", 1, "UPI Scam"),
        ("Instant personal loan Rs 2,00,000 approved with zero documents and no CIBIL check. Pay Rs 1999 file charge.", 1, "Loan Scam"),
        ("Your HDFC credit card reward points worth Rs 8900 expire today. Confirm CVV and OTP at http://hdfc-points.example/claim", 1, "Banking Fraud"),
        ("Traffic e-Challan pending Rs 2000. Download Challan_Pay.apk immediately to avoid court warrant.", 1, "Malicious APK / Malware"),
        ("CBI Cyber Cell warrant issued against your Aadhaar. Transfer Rs 50,000 to RBI Safe Custody Account to clear charges.", 1, "Digital Arrest Scam"),
        ("By mistake I entered your number for WhatsApp code. Forward the 6-digit SMS OTP you just received urgently.", 1, "OTP Scam"),
        ("Paytm KYC suspended! Install AnyDesk or QuickSupport app and call our helpline to reactivate wallet.", 1, "Banking Fraud"),
        ("Selected without interview for MNC data entry! Pay Rs 2850 refundable laptop security deposit via UPI.", 1, "Fake Job Offer"),
        ("You received Rs 1999 cashback! Approve the UPI collect request and enter UPI PIN to credit amount.", 1, "UPI Scam"),
        ("Income Tax refund of Rs 18,450 approved. Verify bank account and ATM PIN at http://it-refund-verify.example/pay", 1, "Phishing"),
        ("Customs seized your FedEx parcel containing illegal passports. Stay on video call for Narcotics Department interrogation.", 1, "Digital Arrest Scam"),
        ("Double your crypto investment in 48 hours guaranteed profit! Message admin on WhatsApp now.", 1, "Investment Scam"),
        ("Your Aadhaar biometric is locked due to suspicious login. Click http://uidai-kyc-fix.example/update immediately.", 1, "Fake KYC Request"),
        ("Amazon Lucky Spin winner! Pay Rs 499 shipping fee to claim free iPhone 16 Pro.", 1, "Fake Cashback / Lottery"),
        ("Your ICICI NetBanking password expires in 1 hour. Re-verify credentials at http://icici-secure-auth.example/login", 1, "Phishing"),
        ("Urgent medical emergency, phone broken! Send Rs 15,000 to friendupi@okaxis right now, will return tonight.", 1, "UPI Scam"),
        ("Dial *401*9988776655# to confirm courier redelivery slot for your parcel today.", 1, "OTP Scam"),
        ("Open wedding_invitation_family.apk attached below to view venue location and timings.", 1, "Malicious APK / Malware"),
        # Legitimate / Benign (0)
        ("Your OTP for logging into SBI NetBanking is 482910. Never share this OTP with anyone, including bank staff.", 0, "Legitimate Bank Alert"),
        ("Rs 450.00 debited from A/C XX1234 via UPI on 05-12-26. If not done by you, call 1930 or official bank helpline.", 0, "Legitimate Bank Alert"),
        ("Reminder: Your electricity bill for November is due on 18-12-2026. Pay securely through your official utility app.", 0, "Legitimate Utility Notice"),
        ("Hey, are we still meeting at the college library at 4 PM for the cybersecurity project presentation?", 0, "Personal Message"),
        ("Your parcel from BlueDart is out for delivery today. Share nothing except your name at the doorstep.", 0, "Legitimate Delivery"),
        ("Weekend Sale: Flat 20% off on winter jackets at our store. Reply STOP to unsubscribe from promotional alerts.", 0, "Promotional Marketing"),
        ("Meeting rescheduled to 10:30 AM tomorrow in Conference Room B. Please bring the quarterly report.", 0, "Workplace Message"),
        ("Happy Birthday! Wishing you a wonderful year ahead filled with health and happiness.", 0, "Personal Message"),
        ("Your train ticket PNR 4521890341 is confirmed for Coach B3 Seat 24 departing at 06:15.", 0, "Legitimate Travel"),
        ("RBI Kehta Hai: Never share your UPI PIN, OTP, or CVV with anyone. Entering UPI PIN only debits money.", 0, "Public Awareness"),
        ("Thank you for visiting City Dental Clinic. Your follow-up checkup is scheduled for next Tuesday.", 0, "Appointment Reminder"),
        ("Your college exam timetable has been published on the official university student portal.", 0, "Academic Notice"),
        ("Monthly grocery newsletter: Fresh seasonal fruits available this Friday. Unsubscribe anytime in settings.", 0, "Promotional Marketing"),
        ("Can you review the pull request for the FastAPI auth router before 5 PM today?", 0, "Workplace Message"),
        ("Your mutual fund SIP installment of Rs 2,000 was processed successfully. View statement in your official AMC app.", 0, "Legitimate Finance"),
        ("Dinner is ready at 8 PM, please pick up milk on your way home.", 0, "Personal Message"),
        ("Your passport application status has been updated. Check the official Passport Seva portal directly.", 0, "Legitimate Gov Notice"),
        ("Library book 'Introduction to Cryptography' is due for return in 3 days.", 0, "Academic Notice"),
        ("Flat 15% discount coupon SAVE15 on bookstore orders above Rs 500 this weekend. Unsubscribe here.", 0, "Promotional Marketing"),
        ("Team standup starts in 10 minutes on the usual internal meeting link.", 0, "Workplace Message"),
        ("Your broadband invoice for December has been generated. Log in to your ISP portal to view details.", 0, "Legitimate Utility Notice"),
        ("Good morning! Let's revise the SQLAlchemy schema diagram before class.", 0, "Personal Message"),
        ("Flight AI-504 boarding starts at Gate 12 at 14:20. Have a pleasant journey.", 0, "Legitimate Travel"),
        ("Your fixed deposit receipt is ready inside your official mobile banking dashboard.", 0, "Legitimate Finance"),
    ]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["text", "label", "category"])
        writer.writerows(rows)
    print(f"[OK] Wrote Indian Digital Fraud dataset ({len(rows)} rows) to {out_path}")
    return out_path


def write_url_benchmark_dataset() -> Path:
    """Create safe synthetic URL benchmark dataset using .example / official domains (no live malicious URLs)."""
    out_path = DATASETS_DIR / "url_phishing_benchmark.csv"
    phishing_samples = [
        "http://sbi-kyc-verify-login.example.xyz/update/pan",
        "http://192.0.2.45/onlinesbi/login/verify.php",
        "https://hdfc-reward-points-claim.example.top/redeem",
        "http://paytm-cashback-bonus-winner.example.icu/claim?id=9981",
        "https://secure-login.account-update.icici.example.club/auth",
        "http://bit.ly/urgent-kyc-block-2hrs",
        "http://xn--sbi-onlne-verify-99a.example.site/otp",
        "http://npci-upi-refund-claim.example.click/verify?upi=1",
        "https://aadhaar-uidai-biometric-unlock.example.online/update",
        "http://challan-pay-parivahan-fine.example.vip/download.apk",
        "http://amazon-iphone16-lottery-prize.example.buzz/claim",
        "http://198.51.100.23:8080/axis/banking/confirm-cvv",
        "https://login.verify.kotak-netbanking.example.work/signin",
        "http://tinyurl.com/claim-kbc-lottery-25lakh",
        "http://flipkart-85off-clearance.example.tk/checkout-upi",
        "https://incometax-refund-verify-pan.example.ga/submit",
        "http://epfo-pf-withdrawal-urgent.example.ml/kyc",
        "http://phonepe-wallet-suspended-unlock.example.cf/pin",
        "https://gpay-scratchcard-claim-now.example.gq/reward",
        "http://indiapost-customs-parcel-fee.example.info/pay",
        "http://canara-bank-kyc-expired-24h.example.xyz/login",
        "https://pnb-secure-verify.example.top/account/otp",
        "http://microsoft-support-alert-lock.example.icu/anydesk",
        "http://whatsapp-pink-update-apk.example.site/install",
        "https://yono-sbi-reward-redeem.example.club/verify?step=2",
        "http://203.0.113.77/banking/login/confirm-password",
        "http://rebrand.ly/instant-loan-no-cibil-apk",
        "https://verify-account-paypal-security.example.link/webscr",
        "http://uidai-aadhaar-update-urgent.example.loan/portal",
        "http://cbi-digital-arrest-notice.example.xyz/verify-rbi",
    ]
    benign_samples = [
        "https://www.rbi.org.in/",
        "https://cybercrime.gov.in/",
        "https://www.cert-in.org.in/",
        "https://staysafeonline.in/",
        "https://www.indiacode.nic.in/handle/123456789/1999",
        "https://www.meity.gov.in/digital-personal-data-protection-act-2023",
        "https://www.npci.org.in/what-we-do/upi/product-overview",
        "https://uidai.gov.in/en/",
        "https://www.incometax.gov.in/iec/foportal/",
        "https://parivahan.gov.in/parivahan/",
        "https://www.sbi.co.in/",
        "https://www.hdfcbank.com/",
        "https://www.icicibank.com/",
        "https://www.axisbank.com/",
        "https://www.kotak.com/en/home.html",
        "https://www.amazon.in/",
        "https://www.flipkart.com/",
        "https://docs.python.org/3/library/urllib.parse.html",
        "https://fastapi.tiangolo.com/tutorial/",
        "https://react.dev/learn",
        "https://scikit-learn.org/stable/modules/ensemble.html",
        "https://archive.ics.uci.edu/dataset/228/sms+spam+collection",
        "https://github.com/tiangolo/fastapi",
        "https://en.wikipedia.org/wiki/Phishing",
        "https://developer.mozilla.org/en-US/docs/Web/Security",
        "https://www.nist.gov/cyberframework",
        "https://www.ncsc.gov.uk/guidance/phishing",
        "https://www.python.org/downloads/",
        "https://nodejs.org/en",
        "https://tailwindcss.com/docs",
    ]

    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        for u in phishing_samples:
            writer.writerow([u, 1])
        for u in benign_samples:
            writer.writerow([u, 0])
    print(f"[OK] Wrote safe URL benchmark dataset ({len(phishing_samples) + len(benign_samples)} rows) to {out_path}")
    return out_path


if __name__ == "__main__":
    download_uci_sms_spam()
    write_indian_fraud_dataset()
    write_url_benchmark_dataset()
