"""Run with: python -m app.seed  (inside the backend container/venv)

Creates two clearly separate hospital tenants so multi-hospital isolation is
easy to demonstrate locally. NEVER use these credentials in production.
"""
from app.db.session import SessionLocal, Base, engine
from app.models import (
    Hospital, User, HospitalMembership, MembershipRole, MembershipStatus,
    Doctor, Bed, Resource, SafetyRule, Patient,
)
from app.security.auth import hash_password
from app.db.bootstrap import ensure_core_safety_rules

Base.metadata.create_all(bind=engine)
db = SessionLocal()

DEMO_PASSWORD = "DemoPass123!"


def seed_hospital(code, name, city, admin_email, admin_name, doctors, bed_plan, resources):
    hospital = Hospital(
        public_hospital_code=code, name=name, hospital_type="Multi-Speciality",
        registration_number=f"REG-{code}", official_email=admin_email, city=city,
        timezone="UTC", total_beds=sum(n for _, n in bed_plan), icu_beds=0, emergency_beds=0,
    )
    db.add(hospital)
    db.flush()

    admin = User(email=admin_email, password_hash=hash_password(DEMO_PASSWORD), full_name=admin_name, job_title="Hospital Administrator")
    db.add(admin)
    db.flush()
    db.add(HospitalMembership(hospital_id=hospital.id, user_id=admin.id, role=MembershipRole.HOSPITAL_ADMIN, membership_status=MembershipStatus.ACTIVE))

    for i, (specialty, name_) in enumerate(doctors):
        db.add(Doctor(hospital_id=hospital.id, public_doctor_code=f"DOC-{i+1:03d}", display_name=name_, specialty=specialty, max_workload=6))

    bed_counter = 1
    for department, count in bed_plan:
        for _ in range(count):
            db.add(Bed(hospital_id=hospital.id, public_bed_code=f"BED-{bed_counter:04d}", department=department, status="AVAILABLE"))
            bed_counter += 1

    for resource_type, qty, threshold in resources:
        db.add(Resource(hospital_id=hospital.id, resource_type=resource_type, total_quantity=qty, available_quantity=qty, critical_threshold=threshold, status="NOMINAL"))

    db.commit()
    return hospital


def seed_demo_patients(hospital):
    demo = [
        dict(age=62, gender="Male", department="ICU", heart_rate=118, spo2=89, systolic_bp=95, diastolic_bp=60, temperature=38.9, symptoms=["chest pain"], emergency_status=True),
        dict(age=24, gender="Female", department="EMERGENCY", heart_rate=104, spo2=96, systolic_bp=118, diastolic_bp=76, temperature=37.4, symptoms=["acute trauma"], emergency_status=True),
        dict(age=45, gender="Male", department="GENERAL_WARD", heart_rate=82, spo2=98, systolic_bp=122, diastolic_bp=80, temperature=37.0, symptoms=["post-op monitoring"], emergency_status=False),
    ]
    for i, d in enumerate(demo):
        db.add(Patient(hospital_id=hospital.id, public_patient_code=f"PX-{9000+i}", **d))
    db.commit()


def main():
    ensure_core_safety_rules(db)

    citycare = seed_hospital(
        code="HOSP-8472", name="CityCare Research Hospital", city="Neo-Tech City",
        admin_email="admin@citycare.com", admin_name="Dr. Sarah Chen",
        doctors=[("Emergency Medicine", "Dr. Elena Vos"), ("Critical Care", "Dr. Aris Thorne"), ("General Medicine", "Dr. Kenji Sato")],
        bed_plan=[("ICU", 8), ("EMERGENCY", 10), ("GENERAL_WARD", 20), ("ISOLATION", 4)],
        resources=[("OXYGEN", 40, 8), ("VENTILATOR", 12, 3), ("MONITOR", 30, 6), ("MEDICINE", 200, 20)],
    )
    seed_demo_patients(citycare)

    seed_hospital(
        code="HOSP-3391", name="Metro General Simulation Center", city="Harborview",
        admin_email="admin@metrogeneral.com", admin_name="Dr. Julian Dane",
        doctors=[("Emergency Medicine", "Dr. Priya Nair"), ("General Medicine", "Dr. Tom Reyes")],
        bed_plan=[("ICU", 4), ("EMERGENCY", 6), ("GENERAL_WARD", 12)],
        resources=[("OXYGEN", 20, 5), ("VENTILATOR", 5, 2), ("MONITOR", 15, 4), ("MEDICINE", 100, 15)],
    )

    print("Seed complete.")
    print("Hospital A: HOSP-8472 (CityCare Research Hospital) - admin@citycare.com /", DEMO_PASSWORD)
    print("Hospital B: HOSP-3391 (Metro General Simulation Center) - admin@metrogeneral.com /", DEMO_PASSWORD)


if __name__ == "__main__":
    main()
