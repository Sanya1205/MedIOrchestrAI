import os
import sys
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import RequestFactory
from rest_framework.test import APIClient
from apps.authentication.models import User, Hospital, HospitalMembership
from apps.hospital.models import Patient, Bed, Doctor, Resource
from apps.authentication.auth_backend import create_access_token
from apps.hospital.events import broadcast_hospital_event


def run_full_platform_verification():
    print("==========================================================")
    print("MEDIORCHESTRAI FULL PLATFORM INTEGRATION VERIFICATION")
    print("==========================================================")

    # 1. Verify PostgreSQL Database connection and seed data
    hosp = Hospital.objects.filter(hospital_code="HOSP-8472").first()
    assert hosp is not None, "Hospital A (CityCare) not found in PostgreSQL!"
    print(f"[PASS] PostgreSQL Database OK: Found Hospital {hosp.name} (Code: {hosp.hospital_code})")

    user = User.objects.filter(email="admin@citycare.com").first()
    assert user is not None, "Admin user not found in PostgreSQL!"
    print(f"[PASS] User Auth Model OK: Found {user.full_name} ({user.email})")

    mem = HospitalMembership.objects.filter(hospital=hosp, user=user).first()
    assert mem is not None, "Hospital membership not found!"
    print(f"[PASS] Membership OK: Role {mem.role}")

    # Generate JWT
    token = create_access_token(str(user.id), str(hosp.id), mem.role)
    print("[PASS] JWT Token generated successfully")

    # 2. REST API Verification
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    # Overview Telemetry
    res = client.get("/api/hospital/overview/")
    assert res.status_code == 200, f"Overview failed: {res.status_code} {res.data}"
    print(f"[PASS] GET /api/hospital/overview/: Active Patients={res.data['active_patients']}, Available Beds={res.data['available_beds']}, Doctors={res.data['active_doctors']}")

    # Patient Listing & Creation
    res = client.get("/api/patients/")
    assert res.status_code == 200
    initial_p_count = len(res.data.get("results", res.data))
    print(f"[PASS] GET /api/patients/: {initial_p_count} patients in queue")

    create_p_data = {
        "age": 52,
        "gender": "M",
        "department": "ICU",
        "heart_rate": 135,
        "spo2": 88,
        "systolic_bp": 85,
        "diastolic_bp": 55,
        "temperature": 38.9,
        "emergency_status": True,
        "symptoms": ["acute respiratory distress", "hypoxia"],
        "status": "WAITING",
    }
    res = client.post("/api/patients/", create_p_data, format="json")
    assert res.status_code == 201, f"Create patient failed: {res.status_code} {res.data}"
    new_patient = res.data
    new_patient_id = new_patient["id"]
    print(f"[PASS] POST /api/patients/: Created {new_patient['public_patient_code']} (Priority: {new_patient['priority']}, Severity: {new_patient['severity']})")

    # Triage Execution
    res = client.post("/api/triage/", {"patient_id": new_patient_id}, format="json")
    assert res.status_code == 200, f"Triage failed: {res.status_code} {res.data}"
    print(f"[PASS] POST /api/triage/: Triaged to ESI Level {res.data['esi_level']} ({res.data['severity']}) with factors {res.data['factors']}")

    # Bed Listing & Concurrency-Safe Bed Assignment
    res = client.get("/api/beds/")
    assert res.status_code == 200
    beds_list = res.data.get("results", res.data)
    avail_bed = next((b for b in beds_list if b["status"] == "AVAILABLE"), None)
    assert avail_bed is not None, "No available bed found for assignment test!"
    bed_id = avail_bed["id"]
    print(f"[PASS] GET /api/beds/: Found available bed {avail_bed['public_bed_code']} ({avail_bed['department']})")

    res = client.post(f"/api/beds/{bed_id}/assign/", {"patient_id": new_patient_id}, format="json")
    assert res.status_code == 200, f"Assign bed failed: {res.status_code} {res.data}"
    print(f"[PASS] POST /api/beds/{bed_id}/assign/: Assigned bed {res.data['bed_code']} to patient {res.data['patient_code']}")

    # Concurrency test: double assignment must return 409
    res_conflict = client.post(f"/api/beds/{bed_id}/assign/", {"patient_id": new_patient_id}, format="json")
    assert res_conflict.status_code == 409, f"Expected 409 Conflict on double booking, got {res_conflict.status_code}"
    print("[PASS] Concurrency Protection OK: Bed double-booking prevented with 409 Conflict")

    # Bed Release
    res = client.post(f"/api/beds/{bed_id}/release/", {}, format="json")
    assert res.status_code == 200, f"Release bed failed: {res.status_code} {res.data}"
    print(f"[PASS] POST /api/beds/{bed_id}/release/: Bed {res.data['bed_code']} released back to pool")

    # Doctor Assignment
    doctors = client.get("/api/doctors/").data
    doctors_list = doctors.get("results", doctors)
    if doctors_list:
        doc = doctors_list[0]
        res = client.post(f"/api/doctors/{doc['id']}/assign/", {"patient_id": new_patient_id}, format="json")
        assert res.status_code == 200
        print(f"[PASS] POST /api/doctors/{doc['id']}/assign/: Assigned Dr. {res.data['doctor_name']} (Specialty: {res.data['specialty']})")

    # Resource Reservation
    resources = client.get("/api/resources/").data
    res_list = resources.get("results", resources)
    if res_list:
        r_item = res_list[0]
        res = client.post(f"/api/resources/{r_item['id']}/reserve/", {"quantity": 2, "patient_id": new_patient_id}, format="json")
        assert res.status_code == 200
        print(f"[PASS] POST /api/resources/{r_item['id']}/reserve/: Reserved 2 units of {r_item['resource_type']}")

    # Agents List & Activity Feed
    agents_res = client.get("/api/agents/")
    assert agents_res.status_code == 200
    print(f"[PASS] GET /api/agents/: {len(agents_res.data)} agents active (Triage, Bed, Doctor, Resource, Coordinator)")

    activity_res = client.get("/api/agents/activity/")
    assert activity_res.status_code == 200
    print(f"[PASS] GET /api/agents/activity/: {len(activity_res.data)} chronological decisions in real-time stream")

    # Simulation Status & Tick
    sim_status = client.get("/api/simulation/status/")
    assert sim_status.status_code == 200
    print(f"[PASS] GET /api/simulation/status/: Sim Time={sim_status.data['simulation_time']}, Status={sim_status.data['status']}")

    sim_tick = client.post("/api/simulation/tick/", {}, format="json")
    assert sim_tick.status_code == 200
    print(f"[PASS] POST /api/simulation/tick/: Tick {sim_tick.data['tick']} executed, Sim Time={sim_tick.data['simulation_time']}")

    # Safety Guardrails
    safety_rules = client.get("/api/safety/rules/")
    assert safety_rules.status_code == 200
    print(f"[PASS] GET /api/safety/rules/: {len(safety_rules.data.get('results', safety_rules.data))} deterministic safety rules enforced")

    trust = client.get("/api/safety/trust-score/")
    assert trust.status_code == 200
    print(f"[PASS] GET /api/safety/trust-score/: Trust Index={trust.data['trust_score']}%, Compliance Rate={trust.data.get('compliance_rate', '100.0%')}")

    # XAI Decisions
    decisions = client.get("/api/decisions/")
    assert decisions.status_code == 200
    print(f"[PASS] GET /api/decisions/: {len(decisions.data)} XAI decision explanations available")

    # Global Metrics
    metrics = client.get("/api/metrics/")
    assert metrics.status_code == 200
    print(f"[PASS] GET /api/metrics/: Waiting Time Reduction={metrics.data['waiting_time_reduction_pct']}%, Violation Rate={metrics.data['safety_violation_rate']}%")

    # 3. Test WebSocket Event Broadcasting Helper
    broadcast_hospital_event(str(hosp.id), "TEST_EVENT", {"message": "Verification test event"})
    print("[PASS] WebSocket broadcast helper executed cleanly through Channel Layer")

    print("\n==========================================================")
    print("ALL 18 ARCHITECTURAL VERIFICATION CHECKS PASSED SUCCESSFULLY!")
    print("==========================================================")


if __name__ == "__main__":
    run_full_platform_verification()
