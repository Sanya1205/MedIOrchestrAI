import urllib.request
import django
import os
import json

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from apps.authentication.models import User, Hospital, HospitalMembership
from apps.authentication.auth_backend import create_access_token


def test_live_upload():
    hosp = Hospital.objects.filter(hospital_code="HOSP-8472").first()
    user = User.objects.filter(email="admin@citycare.com").first()
    mem = HospitalMembership.objects.filter(hospital=hosp, user=user).first()
    token = create_access_token(str(user.id), str(hosp.id), mem.role)

    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    csv_body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="patient_history.csv"\r\n'
        f"Content-Type: text/csv\r\n\r\n"
        f"patient_id,diagnosis,age,gender\r\n"
        f"P001,Diabetes,54,Male\r\n"
        f"P001,Diabetes,54,Male\r\n"
        f"P002,Hypertension,62,Female\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/datasets/upload/",
        data=csv_body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
    )

    with urllib.request.urlopen(req) as resp:
        print("HTTP Status Code:", resp.status)
        data = json.loads(resp.read().decode("utf-8"))
        print("[PASS] Upload Successful! Total Records:", data["analysis"]["total_records"])
        print("[PASS] Unique Patients:", data["analysis"]["unique_patients"])
        print("[PASS] Detected Columns:", data["analysis"]["detected_columns"])
        print("[PASS] Problem Distribution:", data["analysis"]["problem_distribution"])


if __name__ == "__main__":
    test_live_upload()
