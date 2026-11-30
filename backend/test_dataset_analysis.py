import os
import io
import django
import pandas as pd

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import Client
from apps.authentication.models import User, Hospital, HospitalMembership
from apps.authentication.auth_backend import create_access_token
from apps.datasets.models import Dataset, DatasetProblemStatistic
from apps.datasets.analysis import (
    normalize_problem, detect_dataset_columns, group_by_problem, analyze_dataset
)


def run_dataset_workflow_tests():
    print("=" * 60)
    print("MEDIORCHESTRAI DATASET UPLOAD & ANALYSIS WORKFLOW TEST")
    print("=" * 60)

    # ──────────────────────────────────────────────────────────────────────────
    # 1. TEST PROBLEM NORMALIZATION
    # ──────────────────────────────────────────────────────────────────────────
    assert normalize_problem("Diabetes") == "Diabetes"
    assert normalize_problem("diabetes") == "Diabetes"
    assert normalize_problem(" DIABETES ") == "Diabetes"
    assert normalize_problem("Diabetes ") == "Diabetes"
    assert normalize_problem("diabetic neuropathy") == "Diabetic Neuropathy"
    assert normalize_problem(None) == "UNKNOWN / NOT PROVIDED"
    assert normalize_problem("") == "UNKNOWN / NOT PROVIDED"
    assert normalize_problem("  ") == "UNKNOWN / NOT PROVIDED"
    assert normalize_problem("nan") == "UNKNOWN / NOT PROVIDED"
    assert normalize_problem("chronic obstructive pulmonary disease (COPD)") == "Chronic Obstructive Pulmonary Disease (COPD)"
    print("[PASS] normalize_problem handles case, whitespaces, nulls, and medical acronyms")

    # ──────────────────────────────────────────────────────────────────────────
    # 2. TEST CSV 1 (Standard: patient_id, diagnosis, age, gender)
    # ──────────────────────────────────────────────────────────────────────────
    csv1_content = (
        "patient_id,diagnosis,age,gender\n"
        "P001,Diabetes,54,Male\n"
        "P001,Diabetes,54,Male\n"  # Same patient, visit 2 -> 1 patient
        "P002,diabetes,62,Female\n"  # Same condition normalized -> Diabetes
        "P003,Hypertension,45,Male\n"
        "P004,Hypertension,70,Female\n"
        "P005,Asthma,28,Male\n"
        "P006,  DIABETES  ,39,Female\n"  # Normalized to Diabetes
        "P007,,50,Male\n"  # Null diagnosis -> UNKNOWN / NOT PROVIDED
    )
    df1 = pd.read_csv(io.StringIO(csv1_content))
    analysis1 = analyze_dataset(df1, csv1_content.encode(), "patients_standard.csv")

    assert analysis1["total_records"] == 8, f"Expected 8 rows, got {analysis1['total_records']}"
    assert analysis1["unique_patients"] == 7, f"Expected 7 unique patients (P001 twice), got {analysis1['unique_patients']}"
    assert analysis1["detected_columns"]["patient_id"] == "patient_id"
    assert analysis1["detected_columns"]["problem"] == "diagnosis"

    # Verify problem distribution
    prob_dist1 = {p["problem"]: p for p in analysis1["problem_distribution"]}
    assert "Diabetes" in prob_dist1
    # P001, P002, P006 -> 3 unique patients, 4 total records
    assert prob_dist1["Diabetes"]["unique_patient_count"] == 3
    assert prob_dist1["Diabetes"]["record_count"] == 4
    # Hypertension -> P003, P004 -> 2 unique patients, 2 records
    assert prob_dist1["Hypertension"]["unique_patient_count"] == 2
    # Asthma -> P005 -> 1 patient
    assert prob_dist1["Asthma"]["unique_patient_count"] == 1
    # Unknown -> P007 -> 1 patient
    assert prob_dist1["UNKNOWN / NOT PROVIDED"]["unique_patient_count"] == 1

    print(f"[PASS] CSV 1 (Standard): Total Records={analysis1['total_records']}, Unique Patients={analysis1['unique_patients']}, Unique Problems={analysis1['unique_problems']}")

    # ──────────────────────────────────────────────────────────────────────────
    # 3. TEST CSV 2 (Alternate Schema: patientId, medical_condition, Age, Sex)
    # ──────────────────────────────────────────────────────────────────────────
    csv2_content = (
        "patientId,medical_condition,Age,Sex\n"
        "PAT-101,Heart Failure,68,M\n"
        "PAT-102,Heart Failure,71,F\n"
        "PAT-103,Pneumonia,55,M\n"
        "PAT-103,Pneumonia,55,M\n"
        "PAT-104,Heart Failure,60,M\n"
    )
    df2 = pd.read_csv(io.StringIO(csv2_content))
    analysis2 = analyze_dataset(df2, csv2_content.encode(), "alternate_schema.csv")

    assert analysis2["total_records"] == 5
    assert analysis2["unique_patients"] == 4
    assert analysis2["detected_columns"]["patient_id"] == "patientId"
    assert analysis2["detected_columns"]["problem"] == "medical_condition"
    assert analysis2["detected_columns"]["age"] == "Age"
    assert analysis2["detected_columns"]["gender"] == "Sex"

    print(f"[PASS] CSV 2 (Alternate schema): Total Records={analysis2['total_records']}, Unique Patients={analysis2['unique_patients']}, Detected Cols={analysis2['detected_columns']}")

    # ──────────────────────────────────────────────────────────────────────────
    # 4. TEST CSV 3 (Custom Schema: patient_number, problem, years, patient_gender)
    # ──────────────────────────────────────────────────────────────────────────
    csv3_content = (
        "patient_number,problem,years,patient_gender\n"
        "10001,Arthritis,65,Female\n"
        "10002,Arthritis,72,Female\n"
        "10003,Migraine,31,Female\n"
        "10004,Migraine,29,Male\n"
        "10005,Arthritis,58,Male\n"
    )
    df3 = pd.read_csv(io.StringIO(csv3_content))
    analysis3 = analyze_dataset(df3, csv3_content.encode(), "custom_schema.csv")

    assert analysis3["total_records"] == 5
    assert analysis3["unique_patients"] == 5
    assert analysis3["detected_columns"]["patient_id"] == "patient_number"
    assert analysis3["detected_columns"]["problem"] == "problem"
    assert analysis3["detected_columns"]["age"] == "years"

    print(f"[PASS] CSV 3 (Custom schema): Total Records={analysis3['total_records']}, Unique Patients={analysis3['unique_patients']}")

    # ──────────────────────────────────────────────────────────────────────────
    # 5. TEST EDGE CASES (Missing patient_id, Missing problem)
    # ──────────────────────────────────────────────────────────────────────────
    # No patient ID column
    csv_no_pid = (
        "diagnosis,age,gender\n"
        "COVID-19,45,Male\n"
        "COVID-19,50,Female\n"
        "Influenza,32,Male\n"
    )
    df_no_pid = pd.read_csv(io.StringIO(csv_no_pid))
    analysis_no_pid = analyze_dataset(df_no_pid, csv_no_pid.encode(), "no_pid.csv")
    assert analysis_no_pid["unique_patients"] is None
    assert analysis_no_pid["total_records"] == 3
    assert len(analysis_no_pid["problem_distribution"]) == 2
    print("[PASS] Edge Case 1 (No Patient ID): Handled gracefully, unique_patients=None, problem_distribution calculated via record count")

    # No diagnosis column
    csv_no_diag = (
        "patient_id,age,gender,heart_rate\n"
        "P1,45,Male,78\n"
        "P2,50,Female,82\n"
    )
    df_no_diag = pd.read_csv(io.StringIO(csv_no_diag))
    analysis_no_diag = analyze_dataset(df_no_diag, csv_no_diag.encode(), "no_diag.csv")
    assert analysis_no_diag["unique_problems"] is None
    assert analysis_no_diag["problem_distribution"] == []
    assert analysis_no_diag["unique_patients"] == 2
    print("[PASS] Edge Case 2 (No Diagnosis Col): Handled gracefully, unique_problems=None, no crash")

    # ──────────────────────────────────────────────────────────────────────────
    # 6. TEST FULL END-TO-END DJANGO REST API UPLOAD & POSTGRESQL PERSISTENCE
    # ──────────────────────────────────────────────────────────────────────────
    hosp = Hospital.objects.filter(hospital_code="HOSP-8472").first()
    user = User.objects.filter(email="admin@citycare.com").first()
    mem = HospitalMembership.objects.filter(hospital=hosp, user=user).first()
    token = create_access_token(str(user.id), str(hosp.id), mem.role)

    client = Client()
    auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    upload_file = io.BytesIO(csv1_content.encode("utf-8"))
    upload_file.name = "citycare_clinical_cohort.csv"

    response = client.post(
        "/api/datasets/upload/",
        {
            "file": upload_file,
            "source_type": "RESEARCH",
            "name": "CityCare Research Cohort 2026",
            "description": "Validation dataset with patient duplicate visits and normalized conditions"
        },
        **auth_headers
    )

    assert response.status_code == 201, f"Expected 201 Created, got {response.status_code}: {response.content}"
    res_data = response.json()
    assert res_data["success"] is True
    assert res_data["analysis"]["total_records"] == 8
    assert res_data["analysis"]["unique_patients"] == 7
    assert res_data["analysis"]["detected_columns"]["patient_id"] == "patient_id"

    # Verify PostgreSQL records
    dataset_db = Dataset.objects.get(id=res_data["dataset_id"])
    assert dataset_db.total_records == 8
    assert dataset_db.unique_patients == 7
    assert dataset_db.unique_problems == 4

    prob_stats_db = DatasetProblemStatistic.objects.filter(dataset=dataset_db)
    assert prob_stats_db.count() == 4
    top_stat = prob_stats_db.first()
    assert top_stat.problem == "Diabetes"
    assert top_stat.unique_patient_count == 3
    assert top_stat.record_count == 4

    print(f"[PASS] PostgreSQL Persistence OK: Saved Dataset '{dataset_db.name}' with {prob_stats_db.count()} DatasetProblemStatistic rows")

    # ──────────────────────────────────────────────────────────────────────────
    # 7. TEST GET /api/datasets/<id>/profile/
    # ──────────────────────────────────────────────────────────────────────────
    profile_res = client.get(f"/api/datasets/{dataset_db.id}/profile/", **auth_headers)
    assert profile_res.status_code == 200
    prof_data = profile_res.json()
    assert prof_data["total_records"] == 8
    assert prof_data["unique_patients"] == 7
    assert len(prof_data["problem_distribution"]) == 4

    print("[PASS] GET /api/datasets/<id>/profile/ returns complete analysis & problem distribution")

    print("\n" + "=" * 60)
    print("ALL DATASET UPLOAD & ANALYSIS TESTS PASSED!")
    print("=" * 60)


if __name__ == "__main__":
    run_dataset_workflow_tests()
