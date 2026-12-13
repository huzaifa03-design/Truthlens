def test_scam_reporting_moderation_and_campaign_correlation(client):
    # Submit two cross-modal scam reports sharing domain + masked phone identifier with consent
    r1 = client.post(
        "/api/threat-intelligence/report",
        json={
            "modality": "text",
            "scam_category": "Fake Job Offer",
            "description": "SMS promised Rs 5000 daily and linked fake job portal.",
            "evidence_text": "Apply on http://fake-hire-demo.example/job or WhatsApp +91 9811122233",
            "consent_for_intel": True,
        },
    )
    assert r1.status_code == 201 or r1.status_code == 200
    assert r1.json()["moderation_status"] == "pending_verification"

    r2 = client.post(
        "/api/threat-intelligence/report",
        json={
            "modality": "image",
            "scam_category": "Fake Job Offer",
            "description": "Job recruitment poster using identical contact number and URL.",
            "evidence_text": "Part-time task registration at http://fake-hire-demo.example/pay call +91 9811122233",
            "consent_for_intel": True,
        },
    )
    assert r2.status_code == 200

    # Admin verifies both consented reports -> should correlate into real DB campaign graph
    admin_login = client.post(
        "/api/auth/login",
        json={"email": "admin@safenet.example.com", "password": "Admin@SafeNet2026!"},
    )
    a_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    admin_reports = client.get("/api/admin/reports", headers=a_headers)
    assert admin_reports.status_code == 200
    uids = {r1.json()["report_uid"], r2.json()["report_uid"]}
    for item in admin_reports.json():
        if item["report_uid"] in uids:
            mod_res = client.put(
                f"/api/admin/reports/{item['id']}/moderate",
                headers=a_headers,
                json={"moderation_status": "verified"},
            )
            assert mod_res.status_code == 200
            assert mod_res.json()["moderation_status"] == "verified"

    campaigns = client.get("/api/threat-intelligence/campaigns", params={"include_demo": False})
    assert campaigns.status_code == 200
    c_data = campaigns.json()
    assert c_data["total_reports"] >= 2
    assert c_data["total_clusters"] >= 1
    assert len(c_data["graph"]["nodes"]) >= 3
    assert len(c_data["graph"]["edges"]) >= 2


def test_model_registry_status_and_metrics(client):
    status = client.get("/api/models/status")
    assert status.status_code == 200
    models = status.json()["models"]
    assert len(models) >= 5
    modalities = [m["modality"] for m in models]
    names = [m["model_name"] for m in models]
    assert "url" in modalities
    assert "text" in modalities
    assert any("Phishing" in n or "RandomForest" in n for n in names)
    assert any("Scam" in n or "TFIDF" in n for n in names)

    metrics = client.get("/api/models/metrics")
    assert metrics.status_code == 200
    assert "reports" in metrics.json()
