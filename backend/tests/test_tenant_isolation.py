def _register(client, suffix):
    payload = {
        "admin_full_name": f"Admin {suffix}",
        "admin_email": f"admin{suffix}@hospital.com",
        "admin_password": "SuperSecret123!",
        "hospital_name": f"Hospital {suffix}",
        "city": "Testville",
    }
    return client.post("/api/auth/register-hospital", json=payload).json()


def test_hospital_a_cannot_read_hospital_b_patient(client):
    hosp_a = _register(client, "A")
    hosp_b = _register(client, "B")

    headers_b = {"Authorization": f"Bearer {hosp_b['access_token']}"}
    create_resp = client.post("/api/patients", json={
        "age": 40, "gender": "Male", "department": "EMERGENCY",
        "heart_rate": 90, "spo2": 97, "systolic_bp": 120, "diastolic_bp": 80, "temperature": 37.0,
    }, headers=headers_b)
    assert create_resp.status_code == 201
    patient_b_id = create_resp.json()["id"]

    headers_a = {"Authorization": f"Bearer {hosp_a['access_token']}"}
    leak_attempt = client.get(f"/api/patients/{patient_b_id}", headers=headers_a)
    assert leak_attempt.status_code == 404  # not 403 - never confirms the ID exists elsewhere

    own_view = client.get(f"/api/patients/{patient_b_id}", headers=headers_b)
    assert own_view.status_code == 200


def test_hospital_a_patient_list_never_contains_hospital_b_patients(client):
    hosp_a = _register(client, "A2")
    hosp_b = _register(client, "B2")
    headers_b = {"Authorization": f"Bearer {hosp_b['access_token']}"}
    client.post("/api/patients", json={
        "age": 30, "gender": "Female", "department": "EMERGENCY",
        "heart_rate": 88, "spo2": 98, "systolic_bp": 115, "diastolic_bp": 75, "temperature": 36.8,
    }, headers=headers_b)

    headers_a = {"Authorization": f"Bearer {hosp_a['access_token']}"}
    listing = client.get("/api/patients", headers=headers_a).json()
    assert listing == []


def test_token_cannot_be_used_after_membership_revoked(client, db_session):
    from app.models import HospitalMembership, MembershipStatus

    hosp = _register(client, "C")
    headers = {"Authorization": f"Bearer {hosp['access_token']}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    membership = db_session.query(HospitalMembership).first()
    membership.membership_status = MembershipStatus.REVOKED
    db_session.commit()

    resp = client.get("/api/auth/me", headers=headers)
    assert resp.status_code == 403
