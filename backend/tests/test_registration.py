import pytest
import uuid


def _email():
    return f"regtest.{uuid.uuid4().hex[:8]}@hospital.org"


def _payload(email=None, **kw):
    p = {
        "name": "Test Clinician",
        "email": email or _email(),
        "password": "StrongPass123",
        "confirm_password": "StrongPass123",
        "designation": "Physician (MD/DO)",
        "medical_reg_number": "TEST-REG-1",
    }
    p.update(kw)
    return p


def test_register_success_pending(client):
    res = client.post("/api/auth/register", json=_payload())
    assert res.status_code == 201
    assert res.get_json()["account_status"] == "pending"


def test_register_duplicate_email(client):
    email = _email()
    assert client.post("/api/auth/register", json=_payload(email=email)).status_code == 201
    res = client.post("/api/auth/register", json=_payload(email=email))
    assert res.status_code == 409


def test_register_invalid_input(client):
    assert client.post("/api/auth/register", json=_payload(email="not-an-email")).status_code == 400
    assert client.post("/api/auth/register", json=_payload(name="")).status_code == 400
    assert client.post("/api/auth/register", json=_payload(password="short", confirm_password="short")).status_code == 400
    assert client.post("/api/auth/register", json=_payload(confirm_password="Different123")).status_code == 400


def test_register_weak_password_rejected(client):
    res = client.post("/api/auth/register", json=_payload(password="123", confirm_password="123"))
    assert res.status_code == 400


def test_register_never_admin_and_pending_login_denied(client):
    email = _email()
    # Attempt to smuggle a role — must be ignored
    res = client.post("/api/auth/register", json=_payload(email=email, role="admin"))
    assert res.status_code == 201
    # Pending account cannot log in
    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 403
    assert login.get_json()["account_status"] == "pending"
    # Password is hashed, not plaintext — verify via DB row
    from app.models.database import db
    row = db.execute_query("SELECT password_hash, salt, role, is_active, registration_status FROM users WHERE email = %s", (email,), fetch_one=True)
    assert row["password_hash"] != "StrongPass123"
    assert len(row["salt"]) > 0
    assert row["role"] == "clinician"
    assert row["is_active"] in (0, False)
    assert row["registration_status"] == "pending"


def _admin_headers(client):
    import os
    tok = client.post("/api/auth/login", json={"email": "admin@hospital.org", "password": os.environ["SEED_ADMIN_PASSWORD"]}).get_json()["token"]
    return {"Authorization": f"Bearer {tok}"}


def _pending_user(client):
    email = _email()
    client.post("/api/auth/register", json=_payload(email=email))
    return email


def test_admin_approve_then_login(client):
    email = _pending_user(client)
    admins = _admin_headers(client)
    users = client.get("/api/users", headers=admins).get_json()["users"]
    uid = next(u["id"] for u in users if u["email"] == email)
    res = client.patch(f"/api/users/{uid}/registration", headers=admins, json={"action": "approve", "role": "clinician"})
    assert res.status_code == 200
    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 200
    assert login.get_json()["user"]["role"] == "clinician"
    # Cleanup: deactivate to avoid polluting shared dev DB across runs
    client.patch(f"/api/users/{uid}/status", headers=admins)


def test_admin_reject_then_login_denied(client):
    email = _pending_user(client)
    admins = _admin_headers(client)
    users = client.get("/api/users", headers=admins).get_json()["users"]
    uid = next(u["id"] for u in users if u["email"] == email)
    assert client.patch(f"/api/users/{uid}/registration", headers=admins, json={"action": "reject"}).status_code == 200
    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 401


def test_unauthorized_approval_denied(client):
    import os
    email = _pending_user(client)
    tok = client.post("/api/auth/login", json={"email": "dr.chen@hospital.org", "password": os.environ["SEED_CLINICIAN_PASSWORD"]}).get_json()["token"]
    headers = {"Authorization": f"Bearer {tok}"}
    users = client.get("/api/users", headers=_admin_headers(client)).get_json()["users"]
    uid = next(u["id"] for u in users if u["email"] == email)
    res = client.patch(f"/api/users/{uid}/registration", headers=headers, json={"action": "approve"})
    assert res.status_code == 403


def test_disabled_account_login_denied(client):
    email = _email()
    admins = _admin_headers(client)
    # Admin-created user starts approved+active
    res = client.post("/api/users", headers=admins, json={
        "name": "Temp User", "email": email, "password": "StrongPass123",
        "role": "clinician", "department": "General"
    })
    assert res.status_code == 201
    uid = res.get_json()["user_id"]
    client.patch(f"/api/users/{uid}/status", headers=admins)  # deactivate
    login = client.post("/api/auth/login", json={"email": email, "password": "StrongPass123"})
    assert login.status_code == 401
