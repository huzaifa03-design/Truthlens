def test_url_phishing_and_official_and_ssrf(client):
    # Synthetic phishing URL
    phish = client.post(
        "/api/detect/url",
        json={"url": "http://sbi-kyc-verify-login.example.xyz/update/pan"},
    )
    assert phish.status_code == 200
    p_data = phish.json()
    assert p_data["risk_level"] == "High Risk"
    assert p_data["rule_risk_score"] is not None
    assert len(p_data["indicators"]) >= 2

    # Official site URL
    safe = client.post(
        "/api/detect/url",
        json={"url": "https://cybercrime.gov.in/"},
    )
    assert safe.status_code == 200
    assert safe.json()["risk_level"] == "Low Risk"

    # SSRF private IP / localhost guard
    ssrf = client.post(
        "/api/detect/url",
        json={"url": "http://127.0.0.1:8000/admin"},
    )
    assert ssrf.status_code == 200
    assert ssrf.json()["metadata"]["ssrf_blocked"] is True
    assert ssrf.json()["risk_level"] == "High Risk"

    ssrf_priv = client.post(
        "/api/detect/url",
        json={"url": "http://192.168.1.1/login"},
    )
    assert ssrf_priv.status_code == 200
    assert ssrf_priv.json()["metadata"]["ssrf_blocked"] is True


def test_text_scam_detection_and_promo_distinction(client):
    # Digital arrest scam
    da = client.post(
        "/api/detect/text",
        json={
            "text": "CBI Cyber Cell notice: Your Aadhaar is linked to a seized customs parcel. Join Skype Digital Arrest call and transfer Rs 50000 to RBI custody account.",
            "channel": "whatsapp",
        },
    )
    assert da.status_code == 200
    assert da.json()["risk_level"] == "High Risk"
    assert "Digital Arrest" in da.json()["fraud_category"]

    # Fake KYC SMS
    kyc = client.post(
        "/api/detect/text",
        json={
            "text": "URGENT: Your bank KYC is expired and account will be blocked in 2 hours! Update PAN at http://sbi-kyc-verify.example.xyz/update",
            "channel": "sms",
        },
    )
    assert kyc.status_code == 200
    assert kyc.json()["risk_level"] == "High Risk"

    # Promotional non-fraud message should NOT be flagged as High Risk financial fraud
    promo = client.post(
        "/api/detect/text",
        json={
            "text": "Weekend Sale: Flat 20% off winter jackets at our store. Reply STOP to unsubscribe from promotional newsletter.",
            "channel": "sms",
        },
    )
    assert promo.status_code == 200
    assert promo.json()["risk_level"] == "Low Risk"

    # Invalid too-short input
    bad = client.post("/api/detect/text", json={"text": "hi"})
    assert bad.status_code == 422
