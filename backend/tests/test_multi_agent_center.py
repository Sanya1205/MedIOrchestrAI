from tests.test_patient_pipeline import _setup_hospital, _create_patient


def test_message_bus_reflects_real_persisted_decisions(client):
    headers = _setup_hospital(client)
    patient = _create_patient(
        client, headers, spo2=85, heart_rate=135, symptoms=["chest pain"], emergency_status=True,
    )
    client.post(f"/api/patients/{patient['id']}/assess", headers=headers)

    resp = client.get("/api/agents/message-bus", headers=headers)
    assert resp.status_code == 200
    messages = resp.json()["messages"]

    assert len(messages) == 5
    senders = {m["sender"] for m in messages}
    assert senders == {"TRIAGE_AGENT", "BED_ALLOCATION", "DOCTOR_SCHEDULING", "RESOURCE_AGENT", "COORDINATOR"}

    coordinator_msg = next(m for m in messages if m["sender"] == "COORDINATOR")
    assert coordinator_msg["receiver"] == "ALL_AGENTS"
    assert coordinator_msg["patient_code"] == patient["public_patient_code"]
    assert coordinator_msg["priority"] == "P1"

    specialist_msg = next(m for m in messages if m["sender"] == "TRIAGE_AGENT")
    assert specialist_msg["receiver"] == "COORDINATOR"


def test_message_bus_is_tenant_scoped(client):
    headers_a = _setup_hospital(client)
    patient_a = _create_patient(client, headers_a, spo2=85, emergency_status=True)
    client.post(f"/api/patients/{patient_a['id']}/assess", headers=headers_a)

    reg_b = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. B", "admin_email": "adminb@otherhosp.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Other Hospital", "city": "Elsewhere",
    }).json()
    headers_b = {"Authorization": f"Bearer {reg_b['access_token']}"}

    resp = client.get("/api/agents/message-bus", headers=headers_b)
    assert resp.status_code == 200
    assert resp.json()["messages"] == []


def test_network_status_reflects_real_capacity(client):
    headers = _setup_hospital(client)

    resp = client.get("/api/agents/network-status", headers=headers)
    assert resp.status_code == 200
    body = resp.json()

    assert "trust_score" in body["coordinator"]
    assert "resolved_pct" in body["coordinator"]

    agent_types = {a["agent_type"] for a in body["agents"]}
    assert agent_types == {"TRIAGE", "BED", "DOCTOR", "RESOURCE"}

    bed_agent = next(a for a in body["agents"] if a["agent_type"] == "BED")
    assert bed_agent["load_pct"] == 0.0

    patient = _create_patient(client, headers, spo2=85, emergency_status=True)
    client.post(f"/api/patients/{patient['id']}/assess", headers=headers)

    resp2 = client.get("/api/agents/network-status", headers=headers).json()
    bed_agent_after = next(a for a in resp2["agents"] if a["agent_type"] == "BED")
    assert bed_agent_after["load_pct"] == 100.0
