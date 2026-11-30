def test_viewer_role_cannot_create_beds(client):
    reg = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. Admin", "admin_email": "admin@roles.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Roles Hospital", "city": "Testville",
    }).json()

    joined = client.post("/api/auth/join-hospital", json={
        "full_name": "Viewer User", "email": "viewer@roles.com", "password": "ViewerPass123!",
        "hospital_code": reg["hospital_code"], "requested_role": "VIEWER",
    }).json()
    assert joined["role"] == "VIEWER"

    viewer_headers = {"Authorization": f"Bearer {joined['access_token']}"}
    resp = client.post("/api/beds", json={"department": "ICU"}, headers=viewer_headers)
    assert resp.status_code == 403

    admin_headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp2 = client.post("/api/beds", json={"department": "ICU"}, headers=admin_headers)
    assert resp2.status_code == 201


def test_self_signup_cannot_grant_hospital_admin(client):
    reg = client.post("/api/auth/register-hospital", json={
        "admin_full_name": "Dr. Admin2", "admin_email": "admin2@roles.com",
        "admin_password": "SuperSecret123!", "hospital_name": "Roles Hospital 2", "city": "Testville",
    }).json()

    joined = client.post("/api/auth/join-hospital", json={
        "full_name": "Sneaky User", "email": "sneaky@roles.com", "password": "SneakyPass123!",
        "hospital_code": reg["hospital_code"], "requested_role": "HOSPITAL_ADMIN",
    }).json()
    assert joined["role"] == "VIEWER"
