def _register_payload(email="admin@testhospital.com"):
    return {
        "admin_full_name": "Dr. Test Admin",
        "admin_email": email,
        "admin_password": "SuperSecret123!",
        "hospital_name": "Test Hospital",
        "hospital_type": "Multi-Speciality",
        "registration_number": "REG-0001",
        "city": "Testville",
        "timezone": "UTC",
        "total_beds": 50,
        "icu_beds": 5,
        "emergency_beds": 8,
    }


def test_register_hospital_issues_token(client):
    resp = client.post("/api/auth/register-hospital", json=_register_payload())
    assert resp.status_code == 200
    body = resp.json()
    assert body["role"] == "HOSPITAL_ADMIN"
    assert body["hospital_code"].startswith("HOSP-")
    assert body["access_token"]


def test_duplicate_email_registration_rejected(client):
    client.post("/api/auth/register-hospital", json=_register_payload())
    resp = client.post("/api/auth/register-hospital", json=_register_payload())
    assert resp.status_code == 400


def test_login_success(client):
    reg = client.post("/api/auth/register-hospital", json=_register_payload()).json()
    resp = client.post("/api/auth/login", json={
        "email": "admin@testhospital.com", "password": "SuperSecret123!", "hospital_code": reg["hospital_code"],
    })
    assert resp.status_code == 200
    assert resp.json()["hospital_code"] == reg["hospital_code"]


def test_login_wrong_password_rejected(client):
    reg = client.post("/api/auth/register-hospital", json=_register_payload()).json()
    resp = client.post("/api/auth/login", json={
        "email": "admin@testhospital.com", "password": "WrongPassword", "hospital_code": reg["hospital_code"],
    })
    assert resp.status_code == 401


def test_login_wrong_hospital_code_rejected(client):
    client.post("/api/auth/register-hospital", json=_register_payload())
    resp = client.post("/api/auth/login", json={
        "email": "admin@testhospital.com", "password": "SuperSecret123!", "hospital_code": "HOSP-0000",
    })
    assert resp.status_code == 401


def test_me_requires_auth(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_returns_current_user(client):
    reg = client.post("/api/auth/register-hospital", json=_register_payload()).json()
    resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {reg['access_token']}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@testhospital.com"


def test_forgot_password_dev_mode_returns_reset_token_and_reset_works(client):
    reg = client.post("/api/auth/register-hospital", json=_register_payload("resetme@testhospital.com")).json()
    hospital_code = reg["hospital_code"]

    resp = client.post("/api/auth/forgot-password", json={
        "email": "resetme@testhospital.com", "hospital_code": hospital_code,
    })
    assert resp.status_code == 200
    body = resp.json()
    assert "dev_reset_token" in body  # ENVIRONMENT defaults to "development" in tests

    reset_resp = client.post("/api/auth/reset-password", json={
        "reset_token": body["dev_reset_token"], "new_password": "BrandNewPassword456!",
    })
    assert reset_resp.status_code == 200

    old_login = client.post("/api/auth/login", json={
        "email": "resetme@testhospital.com", "password": "SuperSecret123!", "hospital_code": hospital_code,
    })
    assert old_login.status_code == 401

    new_login = client.post("/api/auth/login", json={
        "email": "resetme@testhospital.com", "password": "BrandNewPassword456!", "hospital_code": hospital_code,
    })
    assert new_login.status_code == 200


def test_forgot_password_unknown_email_returns_generic_response(client):
    resp = client.post("/api/auth/forgot-password", json={
        "email": "nobody@nowhere.com", "hospital_code": "HOSP-0000",
    })
    assert resp.status_code == 200
    assert "dev_reset_token" not in resp.json()


def test_reset_password_rejects_reused_token(client):
    reg = client.post("/api/auth/register-hospital", json=_register_payload("reuse@testhospital.com")).json()
    forgot = client.post("/api/auth/forgot-password", json={
        "email": "reuse@testhospital.com", "hospital_code": reg["hospital_code"],
    }).json()
    token = forgot["dev_reset_token"]

    first = client.post("/api/auth/reset-password", json={"reset_token": token, "new_password": "FirstNewPass789!"})
    assert first.status_code == 200

    second = client.post("/api/auth/reset-password", json={"reset_token": token, "new_password": "SecondNewPass789!"})
    assert second.status_code == 400
