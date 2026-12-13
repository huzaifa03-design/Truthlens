def test_register_login_profile_and_delete(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Tester",
            "email": "priya.test@truthlens.example.com",
            "password": "StrongPassword@123",
            "language": "en",
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["access_token"]
    headers = {"Authorization": f"Bearer {data['access_token']}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Dup",
            "email": "priya.test@truthlens.example.com",
            "password": "StrongPassword@123",
            "language": "en",
        },
    )
    assert dup.status_code == 400

    # Login
    login = client.post(
        "/api/auth/login",
        json={"email": "priya.test@truthlens.example.com", "password": "StrongPassword@123"},
    )
    assert login.status_code == 200

    # /auth/me & preferences
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "priya.test@truthlens.example.com"

    pref = client.put(
        "/api/auth/preferences",
        headers=headers,
        json={
            "language": "hi",
            "senior_mode": True,
            "dark_mode": True,
            "high_contrast": True,
            "voice_enabled": True,
            "notifications_enabled": False,
            "external_ai_consent": False,
        },
    )
    assert pref.status_code == 200
    assert pref.json()["preferences"]["senior_mode"] is True

    # TruthLens dashboard returns actual_stats without removed quiz-based awareness_score
    dash = client.get("/api/dashboard", headers=headers)
    assert dash.status_code == 200
    d_json = dash.json()
    assert d_json["authenticated"] is True
    assert "actual_stats" in d_json
    assert "awareness_score" not in d_json

    # Account deletion
    deleted = client.delete("/api/auth/account", headers=headers)
    assert deleted.status_code == 200
    me_after = client.get("/api/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_guest_dashboard(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    assert resp.json()["authenticated"] is False
    assert "actual_stats" in resp.json()
