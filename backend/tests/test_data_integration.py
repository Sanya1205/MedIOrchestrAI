import io
from tests.test_patient_pipeline import _setup_hospital


DOCTORS_CSV = b"""doctor_name,speciality,capacity
Dr. Alice Wong,Cardiology,8
Dr. Bob Singh,Neurology,5
,Oncology,4
"""

BEDS_CSV = b"""ward,room_type
ICU,STANDARD
EMERGENCY,ISOLATION
"""

RESOURCES_CSV = b"""item,stock,reorder_level
OXYGEN,50,10
VENTILATOR,12,3
"""


def test_upload_detects_columns_and_suggests_mapping(client):
    headers = _setup_hospital(client)
    resp = client.post(
        "/api/integrations/upload",
        headers=headers,
        data={"entity_type": "doctors"},
        files={"file": ("doctors.csv", io.BytesIO(DOCTORS_CSV), "text/csv")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["row_count"] == 3
    assert set(body["columns"]) == {"doctor_name", "speciality", "capacity"}
    # Fuzzy synonym matching should find these without exact field names.
    assert body["suggested_mapping"]["doctor_name"] == "display_name"
    assert body["suggested_mapping"]["speciality"] == "specialty"
    assert body["suggested_mapping"]["capacity"] == "max_workload"


def test_validate_flags_missing_required_field_and_import_creates_only_valid_rows(client):
    headers = _setup_hospital(client)
    uploaded = client.post(
        "/api/integrations/upload",
        headers=headers,
        data={"entity_type": "doctors"},
        files={"file": ("doctors.csv", io.BytesIO(DOCTORS_CSV), "text/csv")},
    ).json()

    validated = client.post(
        "/api/integrations/validate",
        headers=headers,
        json={
            "entity_type": "doctors",
            "rows": uploaded["rows"],
            "mapping": uploaded["suggested_mapping"],
        },
    ).json()

    assert validated["valid_count"] == 2  # third row has no doctor_name
    assert validated["invalid_count"] == 1
    assert "display_name" in validated["invalid_rows"][0]["errors"][0]

    imported = client.post(
        "/api/integrations/import",
        headers=headers,
        json={"entity_type": "doctors", "rows": validated["valid_rows"]},
    )
    assert imported.status_code == 200
    assert imported.json()["created"] == 2

    doctors = client.get("/api/doctors", headers=headers).json()
    # 1 seeded by _setup_hospital + 2 imported.
    assert len(doctors) == 3
    names = {d["display_name"] for d in doctors}
    assert "Dr. Alice Wong" in names
    assert "Dr. Bob Singh" in names


def test_import_beds_and_resources(client):
    headers = _setup_hospital(client)

    beds_uploaded = client.post(
        "/api/integrations/upload", headers=headers, data={"entity_type": "beds"},
        files={"file": ("beds.csv", io.BytesIO(BEDS_CSV), "text/csv")},
    ).json()
    beds_validated = client.post(
        "/api/integrations/validate", headers=headers,
        json={"entity_type": "beds", "rows": beds_uploaded["rows"], "mapping": beds_uploaded["suggested_mapping"]},
    ).json()
    assert beds_validated["valid_count"] == 2
    beds_imported = client.post(
        "/api/integrations/import", headers=headers,
        json={"entity_type": "beds", "rows": beds_validated["valid_rows"]},
    ).json()
    assert beds_imported["created"] == 2

    resources_uploaded = client.post(
        "/api/integrations/upload", headers=headers, data={"entity_type": "resources"},
        files={"file": ("resources.csv", io.BytesIO(RESOURCES_CSV), "text/csv")},
    ).json()
    resources_validated = client.post(
        "/api/integrations/validate", headers=headers,
        json={
            "entity_type": "resources", "rows": resources_uploaded["rows"],
            "mapping": resources_uploaded["suggested_mapping"],
        },
    ).json()
    assert resources_validated["valid_count"] == 2
    resources_imported = client.post(
        "/api/integrations/import", headers=headers,
        json={"entity_type": "resources", "rows": resources_validated["valid_rows"]},
    ).json()
    assert resources_imported["created"] == 2

    resources = client.get("/api/resources", headers=headers).json()
    # _setup_hospital already seeds one OXYGEN resource, so there are two now.
    oxygen_rows = [r for r in resources if r["resource_type"] == "OXYGEN"]
    assert len(oxygen_rows) == 2
    imported_oxygen = next(r for r in oxygen_rows if r["total_quantity"] == 50)
    assert imported_oxygen["available_quantity"] == 50  # newly imported stock starts fully available


def test_viewer_role_cannot_upload(client):
    headers = _setup_hospital(client)
    hospital_code = client.get("/api/auth/me", headers=headers).json()["hospital_code"]
    join = client.post("/api/auth/join-hospital", json={
        "full_name": "Nurse Viewer", "email": "viewer@integrations.com", "password": "SuperSecret123!",
        "hospital_code": hospital_code, "requested_role": "VIEWER",
    }).json()
    viewer_headers = {"Authorization": f"Bearer {join['access_token']}"}

    resp = client.post(
        "/api/integrations/upload", headers=viewer_headers, data={"entity_type": "doctors"},
        files={"file": ("doctors.csv", io.BytesIO(DOCTORS_CSV), "text/csv")},
    )
    assert resp.status_code == 403


def test_import_is_tenant_scoped(client):
    headers_a = _setup_hospital(client)
    uploaded = client.post(
        "/api/integrations/upload", headers=headers_a, data={"entity_type": "doctors"},
        files={"file": ("doctors.csv", io.BytesIO(DOCTORS_CSV), "text/csv")},
    ).json()
    validated = client.post(
        "/api/integrations/validate", headers=headers_a,
        json={"entity_type": "doctors", "rows": uploaded["rows"], "mapping": uploaded["suggested_mapping"]},
    ).json()
    client.post(
        "/api/integrations/import", headers=headers_a,
        json={"entity_type": "doctors", "rows": validated["valid_rows"]},
    )

    reg_b = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. B", "admin_email": "adminb@integrationtest.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Other Integration Hospital", "city": "Elsewhere",
    }).json()
    headers_b = {"Authorization": f"Bearer {reg_b['access_token']}"}

    doctors_b = client.get("/api/doctors", headers=headers_b).json()
    assert doctors_b == []  # none of hospital A's imported doctors leaked in
