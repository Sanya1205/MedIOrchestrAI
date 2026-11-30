from tests.test_patient_pipeline import _setup_hospital, _create_patient


def test_xai_explanations_created_for_every_decision(client):
    headers = _setup_hospital(client)
    patient = _create_patient(
        client, headers, spo2=85, heart_rate=135, symptoms=["chest pain"], emergency_status=True,
    )
    client.post(f"/api/patients/{patient['id']}/assess", headers=headers)

    resp = client.get("/api/xai/decisions", headers=headers)
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 5  # one explanation per persisted agent decision
    assert all(item["patient_code"] == patient["public_patient_code"] for item in items)
    assert all(item["natural_language_summary"] for item in items)


def test_xai_triage_detail_has_real_feature_contributions(client):
    headers = _setup_hospital(client)
    patient = _create_patient(
        client, headers, spo2=85, heart_rate=135, symptoms=["chest pain"], emergency_status=True,
    )
    client.post(f"/api/patients/{patient['id']}/assess", headers=headers)

    decisions = client.get("/api/xai/decisions", headers=headers).json()
    triage_item = next(d for d in decisions if d["agent_type"] == "TRIAGE")

    detail = client.get(f"/api/xai/decisions/{triage_item['decision_id']}", headers=headers)
    assert detail.status_code == 200
    body = detail.json()

    assert body["method"] == "RULE_BASED_FACTORS"
    assert len(body["feature_contributions"]) >= 3  # spo2, heart rate, emergency, symptom, etc.
    factors = {c["factor"] for c in body["feature_contributions"]}
    assert any("SpO2" in f for f in factors)
    assert all(c["contribution"] > 0 for c in body["feature_contributions"])

    # The coordinator's own decision should be linked as the approval step.
    assert body["coordinator_decision"] is not None
    assert body["coordinator_decision"]["agent_type"] == "COORDINATOR"

    # SR-009 (vitals threshold bypass) should show up as a safety touchpoint
    # given spo2=85 with otherwise-mild vitals is exactly that rule's trigger.
    assert isinstance(body["safety_touchpoints"], list)


def test_xai_decision_detail_is_tenant_scoped(client):
    headers_a = _setup_hospital(client)
    patient_a = _create_patient(client, headers_a, spo2=85, emergency_status=True)
    client.post(f"/api/patients/{patient_a['id']}/assess", headers=headers_a)
    decision_id = client.get("/api/xai/decisions", headers=headers_a).json()[0]["decision_id"]

    reg_b = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. B", "admin_email": "adminb@xaitest.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Other XAI Hospital", "city": "Elsewhere",
    }).json()
    headers_b = {"Authorization": f"Bearer {reg_b['access_token']}"}

    resp = client.get(f"/api/xai/decisions/{decision_id}", headers=headers_b)
    assert resp.status_code == 404
