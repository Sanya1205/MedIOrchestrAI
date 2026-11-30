import os
import io
import time
import django
import pandas as pd
import numpy as np

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import Client
from apps.authentication.models import User, Hospital, HospitalMembership
from apps.authentication.auth_backend import create_access_token
from apps.datasets.models import Dataset, DatasetProblemStatistic


def test_large_dataset_upload():
    print("Generating 50,000-row clinical dataset (~3.5 MB)...")
    np.random.seed(42)
    n_rows = 50000

    diagnoses = ["Diabetes Type 2", "Hypertension", "Asthma", "COPD", "Heart Failure", "Pneumonia", "Arthritis", "Migraine", "COVID-19", "CKD"]
    # 25,000 unique patients across 50,000 visits
    patient_ids = [f"PAT-{i:05d}" for i in np.random.randint(1, 25001, size=n_rows)]
    patient_diagnoses = np.random.choice(diagnoses, size=n_rows, p=[0.25, 0.20, 0.12, 0.10, 0.08, 0.07, 0.06, 0.05, 0.04, 0.03])
    ages = np.random.randint(18, 90, size=n_rows)
    genders = np.random.choice(["Male", "Female", "Other"], size=n_rows)

    df = pd.DataFrame({
        "patient_id": patient_ids,
        "diagnosis": patient_diagnoses,
        "age": ages,
        "gender": genders,
        "heart_rate": np.random.randint(60, 120, size=n_rows),
        "spo2": np.random.randint(90, 100, size=n_rows),
    })

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    csv_bytes = csv_buf.getvalue().encode("utf-8")
    print(f"Generated CSV size: {len(csv_bytes) / (1024 * 1024):.2f} MB ({len(df)} rows)")

    hosp = Hospital.objects.filter(hospital_code="HOSP-8472").first()
    user = User.objects.filter(email="admin@citycare.com").first()
    mem = HospitalMembership.objects.filter(hospital=hosp, user=user).first()
    token = create_access_token(str(user.id), str(hosp.id), mem.role)

    client = Client()
    auth_headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    upload_file = io.BytesIO(csv_bytes)
    upload_file.name = "patient_history_large.csv"

    t0 = time.time()
    response = client.post(
        "/api/datasets/upload/",
        {
            "file": upload_file,
            "source_type": "RESEARCH",
            "name": "Patient History Large 50k",
            "description": "High-volume stress test dataset"
        },
        **auth_headers
    )
    duration = time.time() - t0

    assert response.status_code == 201, f"Failed: {response.status_code}, {response.content}"
    data = response.json()

    print(f"[PASS] 50,000-row CSV uploaded, validated, analyzed and saved in {duration:.2f} seconds!")
    print(f"[PASS] Total Records: {data['analysis']['total_records']:,}")
    print(f"[PASS] Unique Patients: {data['analysis']['unique_patients']:,}")
    print(f"[PASS] Unique Problems: {data['analysis']['unique_problems']}")
    print(f"[PASS] Top 3 Problems: {[p['problem'] + ' (' + str(p['unique_patient_count']) + ' patients)' for p in data['analysis']['problem_distribution'][:3]]}")

    # Verify PostgreSQL records
    db_dataset = Dataset.objects.get(id=data["dataset_id"])
    assert db_dataset.total_records == 50000
    assert db_dataset.problem_statistics.count() == 10
    print("[PASS] PostgreSQL Database persistence verified!")


if __name__ == "__main__":
    test_large_dataset_upload()
