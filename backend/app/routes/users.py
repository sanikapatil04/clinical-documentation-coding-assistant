"""
User Management API Endpoints (Admin Restricted)
Clinical Documentation & Medical Coding Assistant
"""

from flask import Blueprint, request, jsonify, g
from backend.app.models.database import db
from backend.app.services.auth_service import require_role, hash_password, log_audit_event

users_bp = Blueprint("users", __name__)


@users_bp.route("/users", methods=["GET"])
@require_role("admin")
def list_users():
    """Lists all users (Admin only)."""
    users = db.execute_query(
        "SELECT id, email, name, role, department, is_active, registration_status, professional_designation, medical_reg_number, created_at, last_login FROM users ORDER BY id ASC",
        fetch_all=True
    ) or []
    return jsonify({"users": users, "total": len(users)}), 200


@users_bp.route("/users", methods=["POST"])
@require_role("admin")
def create_user():
    """Creates a new user account with role assignment (Admin only)."""
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    name = data.get("name", "").strip()
    password = data.get("password", "")
    role = data.get("role", "clinician").strip().lower()
    department = data.get("department", "").strip()

    if not email or not name or not password:
        return jsonify({"error": "Email, name, and password are required."}), 400

    if role not in ("admin", "clinician"):
        return jsonify({"error": "Role must be 'admin' or 'clinician'."}), 400

    existing = db.execute_query("SELECT id FROM users WHERE email = %s", (email,), fetch_one=True)
    if existing:
        return jsonify({"error": "User with this email already exists."}), 409

    pwd_hash, salt = hash_password(password)
    user_id = db.execute_query(
        """
        INSERT INTO users (email, name, role, department, password_hash, salt, is_active, registration_status, professional_designation, medical_reg_number)
        VALUES (%s, %s, %s, %s, %s, %s, TRUE, 'approved', %s, %s)
        """,
        (email, name, role, department, pwd_hash, salt, data.get("designation", "").strip() or None, data.get("medical_reg_number", "").strip() or None),
        commit=True
    )

    log_audit_event(
        g.current_user["id"],
        g.current_user["email"],
        "CREATE_USER",
        "users",
        str(user_id),
        f"Admin created user {email} (Role: {role})."
    )

    return jsonify({"message": "User created successfully.", "user_id": user_id}), 201


@users_bp.route("/users/<int:user_id>/registration", methods=["PATCH"])
@require_role("admin")
def review_registration(user_id):
    """Approves or rejects a pending public registration (Admin only)."""
    data = request.get_json() or {}
    action = data.get("action")
    role = (data.get("role") or "clinician").strip().lower()

    if action not in ("approve", "reject"):
        return jsonify({"error": "Action must be 'approve' or 'reject'."}), 400
    if role not in ("admin", "clinician"):
        return jsonify({"error": "Role must be 'admin' or 'clinician'."}), 400

    user = db.execute_query(
        "SELECT id, email, name, registration_status FROM users WHERE id = %s",
        (user_id,), fetch_one=True
    )
    if not user:
        return jsonify({"error": "User not found."}), 404

    if action == "approve":
        db.execute_query(
            "UPDATE users SET registration_status = 'approved', is_active = TRUE, role = %s WHERE id = %s",
            (role, user_id), commit=True
        )
        label = f"approved registration for {user['email']} (role: {role})"
    else:
        db.execute_query(
            "UPDATE users SET registration_status = 'rejected', is_active = FALSE WHERE id = %s",
            (user_id,), commit=True
        )
        label = f"rejected registration for {user['email']}"

    log_audit_event(
        g.current_user["id"], g.current_user["email"],
        f"REGISTRATION_{action.upper()}", "users", str(user_id), label
    )
    return jsonify({"message": f"Registration {action}d successfully.", "registration_status": "approved" if action == "approve" else "rejected"}), 200


@users_bp.route("/users/<int:user_id>/status", methods=["PATCH"])
@require_role("admin")
def toggle_user_status(user_id):
    """Activates or deactivates a user account (Admin only)."""
    user = db.execute_query("SELECT id, email, is_active FROM users WHERE id = %s", (user_id,), fetch_one=True)
    if not user:
        return jsonify({"error": "User not found."}), 404

    # Prevent deactivating oneself
    if user_id == g.current_user["id"]:
        return jsonify({"error": "Cannot deactivate your own admin account."}), 400

    new_status = not bool(user["is_active"])
    db.execute_query(
        "UPDATE users SET is_active = %s WHERE id = %s",
        (new_status, user_id),
        commit=True
    )

    action_label = "ACTIVATED" if new_status else "DEACTIVATED"
    log_audit_event(
        g.current_user["id"],
        g.current_user["email"],
        f"USER_{action_label}",
        "users",
        str(user_id),
        f"Admin {action_label.lower()} user {user['email']}."
    )

    return jsonify({"message": f"User successfully {action_label.lower()}.", "is_active": new_status}), 200
