def test_url_phishing_official_dual_risk_and_ssrf(client):
    phish = client.post(
        "/api/detect/url",
        json={"url": "http://sbi-kyc-verify-login.example.xyz/update/pan"},
    )
    assert phish.status_code == 200
    p_data = phish.json()
    assert p_data["analysis_uid"].startswith("TL-")
    assert p_data["fraud_risk_level"] == "High Risk"
    assert p_data["manipulation_risk_level"] == "Not Applicable"
    assert p_data["rule_risk_score"] is not None
    assert len(p_data["indicators"]) >= 2

    safe = client.post(
        "/api/detect/url",
        json={"url": "https://cybercrime.gov.in/"},
    )
    assert safe.status_code == 200
    assert safe.json()["fraud_risk_level"] == "Low Risk"

    # SSRF guards
    ssrf = client.post("/api/detect/url", json={"url": "http://127.0.0.1:8000/admin"})
    assert ssrf.status_code == 200
    assert ssrf.json()["metadata"]["ssrf_blocked"] is True
    assert ssrf.json()["fraud_risk_level"] == "High Risk"

    ssrf_priv = client.post("/api/detect/url", json={"url": "http://192.168.1.1/login"})
    assert ssrf_priv.status_code == 200
    assert ssrf_priv.json()["metadata"]["ssrf_blocked"] is True


def test_text_scam_detection_highlighting_and_promo_distinction(client):
    da = client.post(
        "/api/detect/text",
        json={
            "text": "CBI Cyber Cell notice: Your Aadhaar is linked to a seized customs parcel. Join Skype Digital Arrest call and transfer Rs 50000 to RBI custody account.",
            "channel": "whatsapp",
        },
    )
    assert da.status_code == 200
    da_json = da.json()
    assert da_json["fraud_risk_level"] == "High Risk"
    assert da_json["manipulation_risk_level"] == "Not Applicable"
    assert "Digital Arrest" in da_json["fraud_category"]
    assert len(da_json["highlighted_phrases"]) >= 1

    kyc = client.post(
        "/api/detect/text",
        json={
            "text": "URGENT: Your bank KYC is expired and account will be blocked today! Click link http://sbi-kyc-verify.example.xyz and share your OTP immediately.",
            "channel": "sms",
        },
    )
    assert kyc.status_code == 200
    assert kyc.json()["fraud_risk_level"] == "High Risk"
    assert len(kyc.json()["highlighted_phrases"]) >= 2

    promo = client.post(
        "/api/detect/text",
        json={
            "text": "Weekend Sale: Flat 20% off winter jackets at our store. Reply STOP to unsubscribe from promotional newsletter.",
            "channel": "sms",
        },
    )
    assert promo.status_code == 200
    assert promo.json()["fraud_risk_level"] == "Low Risk"

    bad = client.post("/api/detect/text", json={"text": "hi"})
    assert bad.status_code == 422
