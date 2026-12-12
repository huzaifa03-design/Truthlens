# SafeNet Machine Learning Datasets & Licensing Guide

## Public Baseline Datasets (Verify Licensing & Terms Before Use)
1. **UCI SMS Spam Collection**
   - Source: UCI Machine Learning Repository (`https://archive.ics.uci.edu/dataset/228/sms+spam+collection`)
   - Direct Archive: `https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip`
   - License: CC BY 4.0
   - Usage: Baseline SMS spam vs ham classification.

2. **UCI Phishing Websites Dataset**
   - Source: UCI Machine Learning Repository (`https://archive.ics.uci.edu/dataset/327/phishing+websites`)
   - License: CC BY 4.0
   - Usage: Structural phishing webpage features benchmark.

3. **PhishTank Verified Phishing URLs**
   - Source: `https://phishtank.org/developer_info.php`
   - Note: Subject to PhishTank terms of service and API/feed registration. Never open or fetch live phishing URLs in the browser or backend.

4. **Deepfake Evaluation Datasets (Access-Restricted / Academic Request)**
   - **FaceForensics++**: `https://github.com/ondyari/FaceForensics` (requires signed academic access form).
   - **Celeb-DF (v2)**: `https://github.com/yuezunli/celeb-deepfakeforensics` (research license request).
   - **FakeAVCeleb**: `https://github.com/DASH-Lab/FakeAVCeleb` (audio-visual deepfake research license).

## Local SafeNet Educational Datasets
- `indian_digital_fraud_dataset.csv`: Structured labelled schema for Indian fraud categories (OTP scams, UPI scams, Fake KYC, Digital Arrest, Investment, Fake Job, Lottery, Loan scams, and legitimate messages).
- `url_phishing_benchmark.csv`: Safe `.example` / synthetic-pattern phishing URLs paired with legitimate official domains for reproducible offline URL Random Forest training without shipping active malicious links.
