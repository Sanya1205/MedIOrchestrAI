from tests.test_patient_pipeline import _setup_hospital, _create_patient


def test_optimize_resources_admits_waiting_patient_once_capacity_exists(client):
    headers = _setup_hospital(client)
    # _setup_hospital only provisions one ICU bed/doctor. The first critical
    # patient consumes it; the second has nowhere to go and stays WAITING.
    first_patient = _create_patient(
        client, headers, department="ICU", spo2=85, heart_rate=135,
        symptoms=["chest pain"], emergency_status=True,
    )
    client.post(f"/api/patients/{first_patient['id']}/assess", headers=headers)

    second_patient = _create_patient(
        client, headers, department="ICU", spo2=84, heart_rate=138,
        symptoms=["chest pain"], emergency_status=True,
    )
    second_first_try = client.post(f"/api/patients/{second_patient['id']}/assess", headers=headers).json()
    assert second_first_try["patient"]["status"] == "TRIAGED"

    # Now add a second ICU bed/doctor and re-optimize instead of re-assessing manually.
    client.post("/api/beds", json={"department": "ICU"}, headers=headers)
    client.post(
        "/api/doctors", json={"display_name": "Dr. Second Shift", "specialty": "Critical Care"}, headers=headers,
    )

    resp = client.post("/api/agents/optimize", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["patients_reassessed"] == 1  # only the still-WAITING patient is re-run
    assert body["newly_admitted"] == 1

    refreshed = client.get(f"/api/patients/{second_patient['id']}", headers=headers).json()
    assert refreshed["status"] == "ADMITTED"


def test_optimize_resources_forbidden_for_viewer_role(client):
    headers = _setup_hospital(client)
    reg_hospital_code = client.get("/api/auth/me", headers=headers).json()["hospital_code"]
    join = client.post("/api/auth/join-hospital", json={
        "full_name": "Nurse Viewer", "email": "viewer@pipeline.com", "password": "SuperSecret123!",
        "hospital_code": reg_hospital_code, "requested_role": "VIEWER",
    }).json()
    viewer_headers = {"Authorization": f"Bearer {join['access_token']}"}

    resp = client.post("/api/agents/optimize", headers=viewer_headers)
    assert resp.status_code == 403


def test_create_custom_safety_rule_and_toggle(client):
    headers = _setup_hospital(client)

    created = client.post(
        "/api/safety/rules", json={"name": "No Weekend Elective Overload", "category": "RESOURCE"}, headers=headers,
    )
    assert created.status_code == 201
    rule = created.json()
    assert rule["protected"] is False
    assert rule["active"] is True

    toggled = client.patch(f"/api/safety/rules/{rule['id']}", json={"active": False}, headers=headers)
    assert toggled.status_code == 200
    assert toggled.json()["active"] is False

    rules = client.get("/api/safety/rules", headers=headers).json()
    assert any(r["id"] == rule["id"] and r["active"] is False for r in rules)


def test_cannot_modify_protected_core_rule(client):
    headers = _setup_hospital(client)
    rules = client.get("/api/safety/rules", headers=headers).json()
    protected_rule = next(r for r in rules if r["protected"])

    resp = client.patch(f"/api/safety/rules/{protected_rule['id']}", json={"active": False}, headers=headers)
    assert resp.status_code == 403


def test_create_safety_rule_rejects_invalid_category(client):
    headers = _setup_hospital(client)
    resp = client.post("/api/safety/rules", json={"name": "Bad Category Rule", "category": "NOT_REAL"}, headers=headers)
    assert resp.status_code == 422
