def _setup_hospital(client):
    reg = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. Admin", "admin_email": "admin@pipeline.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Pipeline Hospital", "city": "Testville",
    }).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    client.post("/api/beds", json={"department": "ICU"}, headers=headers)
    client.post("/api/doctors", json={"display_name": "Dr. Critical Care", "specialty": "Critical Care"}, headers=headers)
    client.post("/api/resources", json={"resource_type": "OXYGEN", "total_quantity": 10, "critical_threshold": 2}, headers=headers)
    client.post("/api/resources", json={"resource_type": "VENTILATOR", "total_quantity": 3, "critical_threshold": 1}, headers=headers)
    client.post("/api/resources", json={"resource_type": "MONITOR", "total_quantity": 10, "critical_threshold": 2}, headers=headers)
    return headers


def _create_patient(client, headers, **overrides):
    payload = {
        "age": 60, "gender": "Male", "department": "ICU",
        "heart_rate": 100, "spo2": 96, "systolic_bp": 120, "diastolic_bp": 80, "temperature": 37.0,
        "symptoms": [], "emergency_status": False,
    }
    payload.update(overrides)
    return client.post("/api/patients", json=payload, headers=headers).json()


def test_full_pipeline_admits_critical_patient(client):
    headers = _setup_hospital(client)
    patient = _create_patient(client, headers, spo2=85, heart_rate=135, symptoms=["chest pain"], emergency_status=True)

    result = client.post(f"/api/patients/{patient['id']}/assess", headers=headers).json()

    assert result["patient"]["priority"] == "P1"
    assert result["patient"]["status"] == "ADMITTED"
    assert result["patient"]["assigned_bed_id"] is not None
    assert result["patient"]["assigned_doctor_id"] is not None

    agent_types = {d["agent_type"] for d in result["decisions"]}
    assert agent_types == {"TRIAGE", "BED", "DOCTOR", "RESOURCE", "COORDINATOR"}


def test_sr009_forces_p1_when_spo2_critical_but_other_vitals_mild(client):
    headers = _setup_hospital(client)
    # Mild vitals except a critically low SpO2 - deterministic scoring alone
    # would not reach P1 from SpO2's own contribution path at this exact
    # boundary, so SR-009 should step in and force P1.
    patient = _create_patient(client, headers, spo2=85, heart_rate=80, systolic_bp=120, temperature=37.0, symptoms=[])

    result = client.post(f"/api/patients/{patient['id']}/assess", headers=headers).json()

    assert result["patient"]["priority"] == "P1"
    override_events = [e for e in result["safety_events"] if e["event_type"] == "OVERRIDDEN"]
    assert any("SpO2" in e["reason"] for e in override_events)


def test_second_p1_patient_without_bed_creates_escalated_conflict(client):
    headers = _setup_hospital(client)  # only 1 ICU bed seeded
    p1 = _create_patient(client, headers, spo2=85, heart_rate=135, emergency_status=True)
    p2 = _create_patient(client, headers, spo2=84, heart_rate=140, emergency_status=True)

    r1 = client.post(f"/api/patients/{p1['id']}/assess", headers=headers).json()
    r2 = client.post(f"/api/patients/{p2['id']}/assess", headers=headers).json()

    assert r1["patient"]["assigned_bed_id"] is not None
    assert r2["patient"]["assigned_bed_id"] is None
    assert len(r2["conflicts"]) == 1
    assert r2["conflicts"][0]["conflict_type"] == "BED_CONTENTION"
    assert r2["conflicts"][0]["status"] == "ESCALATED"

    conflicts_list = client.get("/api/conflicts", headers=headers).json()
    assert any(c["status"] == "ESCALATED" for c in conflicts_list)


def test_resource_inventory_actually_decrements_on_admission(client):
    headers = _setup_hospital(client)
    before = {r["resource_type"]: r["available_quantity"] for r in client.get("/api/resources", headers=headers).json()}

    patient = _create_patient(client, headers, spo2=85, heart_rate=135, emergency_status=True)
    client.post(f"/api/patients/{patient['id']}/assess", headers=headers)

    after = {r["resource_type"]: r["available_quantity"] for r in client.get("/api/resources", headers=headers).json()}
    assert after["OXYGEN"] < before["OXYGEN"]
    assert after["VENTILATOR"] < before["VENTILATOR"]
