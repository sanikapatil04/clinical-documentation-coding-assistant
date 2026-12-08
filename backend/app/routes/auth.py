"""
Authentication API Endpoints
Clinical Documentation & Medical Coding Assistant
"""

import os
import time
import threading
from collections import defaultdict, deque
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g, current_app
from backend.app.models.database import db
from backend.app.services.auth_service import (
    verify_password,
    hash_password,
    create_token,
    require_auth,
    log_audit_event
)

auth_bp = Blueprint("auth", __name__)

# Simple in-memory sliding-window rate limiter for the login endpoint.
_login_attempts = defaultdict(deque)
_login_lock = threading.Lock()


def _login_rate_limited(ip: str) -> bool:
    if current_app.config.get("TESTING"):
        return False
    limit = int(current_app.config.get("LOGIN_RATE_LIMIT", 10))
    window = int(current_app.config.get("LOGIN_RATE_WINDOW", 300))
    now = time.time()
    with _login_lock:
        attempts = _login_attempts[ip]
        while attempts and now - attempts[0] > window:
            attempts.popleft()
        if len(attempts) >= limit:
            return True
        attempts.append(now)
        return False


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    """Authenticates user and returns JWT-style signed bearer token."""
    client_ip = request.remote_addr or "unknown"
    if _login_rate_limited(client_ip):
        return jsonify({"error": "Too many login attempts. Please try again later."}), 429

    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = db.execute_query(
        "SELECT id, email, name, role, department, password_hash, salt, is_active, registration_status FROM users WHERE email = %s",
        (email,),
        fetch_one=True
    )

    if not user:
        return jsonify({"error": "Invalid credentials."}), 401

    if user.get("registration_status") == "pending":
        return jsonify({"error": "Your account is pending administrator approval.", "account_status": "pending"}), 403

    if user.get("registration_status") == "rejected" or not user["is_active"]:
        return jsonify({"error": "Invalid credentials or inactive account."}), 401

    if not verify_password(password, user["password_hash"], user["salt"]):
        return jsonify({"error": "Invalid credentials."}), 401

    # Record login timestamp
    now = datetime.now(timezone.utc).isoformat()
    db.execute_query("UPDATE users SET last_login = %s WHERE id = %s", (now, user["id"]), commit=True)

    token = create_token(user["id"], user["email"], user["role"])
    log_audit_event(user["id"], user["email"], "LOGIN", "users", str(user["id"]), "User successfully logged in.")

    return jsonify({
        "message": "Authentication successful",
        "token": token,
        "user": {
            "id": user["id"],
            "email": user["email"],
            "name": user["name"],
            "role": user["role"],
            "department": user["department"]
        }
    }), 200


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    """
    Public clinician self-registration.
    Always creates a PENDING clinician account — role selection is not accepted
    from the client and admin accounts can never be created here.
    """
    client_ip = request.remote_addr or "unknown"
    if _login_rate_limited(client_ip):
        return jsonify({"error": "Too many requests. Please try again later."}), 429

    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password") or ""
    designation = (data.get("designation") or "").strip() or None
    reg_number = (data.get("medical_reg_number") or "").strip() or None

    if not name or not email or not password:
        return jsonify({"error": "Full name, email, and password are required."}), 400
    if len(name) > 255 or len(email) > 255:
        return jsonify({"error": "Name or email is too long."}), 400
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "A valid professional email address is required."}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters."}), 400
    if password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400

    existing = db.execute_query("SELECT id, registration_status FROM users WHERE email = %s", (email,), fetch_one=True)
    if existing:
        status = existing.get("registration_status")
        msg = "An account with this email is pending approval." if status == "pending" else "An account with this email already exists."
        return jsonify({"error": msg}), 409

    pwd_hash, salt = hash_password(password)
    user_id = db.execute_query(
        """
        INSERT INTO users (email, name, role, department, password_hash, salt, is_active, registration_status, professional_designation, medical_reg_number)
        VALUES (%s, %s, 'clinician', %s, %s, %s, FALSE, 'pending', %s, %s)
        """,
        (email, name, designation, pwd_hash, salt, designation, reg_number),
        commit=True
    )

    log_audit_event(None, email, "REGISTER", "users", str(user_id), f"Public registration submitted for {name} ({email}); pending approval.")

    return jsonify({
        "message": "Registration submitted. Your account is pending administrator approval before you can sign in.",
        "account_status": "pending"
    }), 201


@auth_bp.route("/auth/me", methods=["GET"])
@require_auth
def get_current_user_profile():
    """Returns the authenticated user profile."""
    return jsonify({"user": g.current_user}), 200


@auth_bp.route("/auth/password", methods=["PUT"])
@require_auth
def change_password():
    """Changes the authenticated user's password after verifying the current one."""
    data = request.get_json() or {}
    current_password = data.get("current_password", "")
    new_password = data.get("new_password", "")

    if not current_password or not new_password:
        return jsonify({"error": "Current password and new password are required."}), 400

    if len(new_password) < 8:
        return jsonify({"error": "New password must be at least 8 characters."}), 400

    user = db.execute_query(
        "SELECT password_hash, salt FROM users WHERE id = %s",
        (g.current_user["id"],),
        fetch_one=True
    )
    if not user or not verify_password(current_password, user["password_hash"], user["salt"]):
        return jsonify({"error": "Current password is incorrect."}), 400

    pwd_hash, salt = hash_password(new_password)
    db.execute_query(
        "UPDATE users SET password_hash = %s, salt = %s WHERE id = %s",
        (pwd_hash, salt, g.current_user["id"]),
        commit=True
    )
    log_audit_event(g.current_user["id"], g.current_user["email"], "CHANGE_PASSWORD", "users", str(g.current_user["id"]), "User changed account password.")
    return jsonify({"message": "Password updated successfully."}), 200


@auth_bp.route("/auth/logout", methods=["POST"])
@require_auth
def logout():
    """Logs the user logout action for audit compliance."""
    log_audit_event(g.current_user["id"], g.current_user["email"], "LOGOUT", "users", str(g.current_user["id"]), "User logged out.")
    return jsonify({"message": "Successfully logged out."}), 200
