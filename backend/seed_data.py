import os
import django
import random

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.authentication.models import Hospital, User, HospitalMembership, Role, MembershipStatus
from apps.authentication.auth_backend import hash_password
from apps.hospital.models import Patient, Doctor, Bed, Resource
from apps.safety.engine import ensure_core_safety_rules
from apps.simulation.scenarios import SCENARIOS
from apps.experiments.models import Scenario


def seed():
    print("Seeding MediOrchestrAI Django Database...")
    ensure_core_safety_rules()

    for code, sc_data in SCENARIOS.items():
        Scenario.objects.get_or_create(
            code=code,
            defaults={
                "name": sc_data["name"],
                "description": sc_data["description"],
                "configuration": sc_data,
            }
        )

    # Hospital A
    hosp_a, _ = Hospital.objects.get_or_create(
        hospital_code="HOSP-8472",
        defaults={"name": "CityCare Research Hospital"}
    )
    user_a, _ = User.objects.get_or_create(
        email="admin@citycare.com",
        defaults={"full_name": "Dr. Alice Morgan", "hashed_password": hash_password("DemoPass123!")}
    )
    HospitalMembership.objects.get_or_create(
        hospital=hosp_a, user=user_a,
        defaults={"role": Role.HOSPITAL_ADMIN, "status": MembershipStatus.ACTIVE}
    )

    # Hospital B
    hosp_b, _ = Hospital.objects.get_or_create(
        hospital_code="HOSP-3391",
        defaults={"name": "Metro General Simulation Center"}
    )
    user_b, _ = User.objects.get_or_create(
        email="admin@metrogeneral.com",
        defaults={"full_name": "Dr. Marcus Vance", "hashed_password": hash_password("DemoPass123!")}
    )
    HospitalMembership.objects.get_or_create(
        hospital=hosp_b, user=user_b,
        defaults={"role": Role.HOSPITAL_ADMIN, "status": MembershipStatus.ACTIVE}
    )

    # Add Doctors for Hospital A
    docs_data = [
        ("Dr. Sarah Jenkins", "Emergency Medicine", "EMERGENCY"),
        ("Dr. Robert Chen", "Critical Care", "ICU"),
        ("Dr. Maria Garcia", "General Medicine", "GENERAL_WARD"),
        ("Dr. James Wilson", "Pulmonology", "ICU"),
    ]
    for name, spec, dept in docs_data:
        Doctor.objects.get_or_create(
            hospital=hosp_a, display_name=name,
            defaults={"specialty": spec, "department": dept, "max_workload": 6, "workload": 2, "availability": "AVAILABLE"}
        )

    # Add Beds for Hospital A
    for i in range(1, 6):
        Bed.objects.get_or_create(
            hospital=hosp_a, public_bed_code=f"BED-ICU-0{i}",
            defaults={"department": "ICU", "bed_type": "ICU", "status": "AVAILABLE"}
        )
    for i in range(1, 10):
        Bed.objects.get_or_create(
            hospital=hosp_a, public_bed_code=f"BED-GEN-0{i}",
            defaults={"department": "GENERAL_WARD", "bed_type": "STANDARD", "status": "AVAILABLE"}
        )

    # Add Resources for Hospital A
    res_data = [
        ("OXYGEN", 50, 35, 10),
        ("VENTILATOR", 15, 4, 3),
        ("MONITOR", 30, 20, 5),
    ]
    for rtype, total, avail, crit in res_data:
        Resource.objects.get_or_create(
            hospital=hosp_a, resource_type=rtype,
            defaults={"total_quantity": total, "available_quantity": avail, "critical_threshold": crit, "status": "NOMINAL"}
        )

    # Add Demo Patients for Hospital A
    patients_data = [
        ("PAT-1001", 68, "M", "ICU", 125, 89, 150, 95, 38.5, True, ["chest pain", "shortness of breath"]),
        ("PAT-1002", 34, "F", "GENERAL_WARD", 82, 98, 120, 80, 36.8, False, ["fever"]),
        ("PAT-1003", 81, "M", "EMERGENCY", 140, 88, 85, 55, 39.1, True, ["unconscious"]),
    ]
    for code, age, gender, dept, hr, spo2, sbp, dbp, temp, emg, syms in patients_data:
        Patient.objects.get_or_create(
            hospital=hosp_a, public_patient_code=code,
            defaults={
                "age": age, "gender": gender, "department": dept, "heart_rate": hr,
                "spo2": spo2, "systolic_bp": sbp, "diastolic_bp": dbp, "temperature": temp,
                "emergency_status": emg, "symptoms": syms, "status": "WAITING"
            }
        )

    print("Database seeding completed successfully!")
    print("Demo Admin Logins:")
    print("  Hospital A (CityCare): admin@citycare.com / DemoPass123!")
    print("  Hospital B (Metro General): admin@metrogeneral.com / DemoPass123!")


if __name__ == "__main__":
    seed()
