"""
Authentication and Role-Based Access Control (RBAC) Service
Clinical Documentation & Medical Coding Assistant

Implements cryptographic password verification, secure token issuance,
session validation, and audit logging.
"""

import os
import hmac
import hashlib
import json
import base64
import time
import secrets
from functools import wraps
from flask import request, jsonify, g, current_app
from backend.app.config.config import Config
from backend.app.models.database import db

_FALLBACK_SECRET = secrets.token_hex(32)
SECRET_KEY = os.getenv("SECRET_KEY") or Config.SECRET_KEY or _FALLBACK_SECRET
TOKEN_EXPIRY_SECONDS = int(os.getenv("TOKEN_EXPIRY_SECONDS", str(86400 * 7)))  # default 7 days


def _get_secret_key() -> str:
    try:
        if current_app and current_app.config.get("SECRET_KEY"):
            return current_app.config["SECRET_KEY"]
    except RuntimeError:
        pass
    return os.getenv("SECRET_KEY") or SECRET_KEY


def hash_password(password: str, salt: str = None) -> tuple[str, str]:
    """Cryptographically secure PBKDF2-HMAC-SHA256 password hashing."""
    if not salt:
        salt = hashlib.sha256(os.urandom(32)).hexdigest()[:16]
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return dk.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Verifies a password against the stored PBKDF2 hash."""
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return hmac.compare_digest(dk.hex(), password_hash)


def create_token(user_id: int, email: str, role: str) -> str:
    """Generates an HMAC-SHA256 signed bearer token."""
    payload = {
        "uid": user_id,
        "email": email,
        "role": role,
        "exp": int(time.time()) + TOKEN_EXPIRY_SECONDS
    }
    payload_bytes = json.dumps(payload).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode("utf-8")
    signature = hmac.new(_get_secret_key().encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload_b64}.{signature}"


def verify_token(token: str) -> dict | None:
    """Verifies HMAC signature and token expiration."""
    if not token or "." not in token:
        return None
    try:
        payload_b64, signature = token.split(".", 1)
        expected_sig = hmac.new(_get_secret_key().encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_sig, signature):
            return None

        payload_bytes = base64.urlsafe_b64decode(payload_b64.encode("utf-8"))
        payload = json.loads(payload_bytes.decode("utf-8"))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None


def get_current_user():
    """Extracts authenticated user from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        payload = verify_token(token)
        if payload:
            user = db.execute_query(
                "SELECT id, email, name, role, department, is_active FROM users WHERE id = %s",
                (payload["uid"],),
                fetch_one=True
            )
            if user and user.get("is_active"):
                return user
    return None


def require_auth(f):
    """Decorator requiring valid authentication."""
    @wraps(f)
    def decorated(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Unauthorized. Please provide a valid Bearer token."}), 401
        g.current_user = user
        return f(*args, **kwargs)
    return decorated


def require_role(*roles):
    """Decorator requiring specific role(s) (e.g. 'admin')."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            user = get_current_user()
            if not user:
                return jsonify({"error": "Unauthorized"}), 401
            if user.get("role") not in roles:
                return jsonify({"error": "Forbidden. Insufficient permissions."}), 403
            g.current_user = user
            return f(*args, **kwargs)
        return decorated
    return decorator


def log_audit_event(user_id: int | None, user_email: str | None, action: str, entity_type: str = None, entity_id: str = None, details: str = None):
    """Writes an immutable record to audit_logs."""
    ip_addr = request.remote_addr if request else "127.0.0.1"
    db.execute_query(
        """
        INSERT INTO audit_logs (user_id, user_email, action, entity_type, entity_id, details, ip_address)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (user_id, user_email, action, entity_type, str(entity_id) if entity_id else None, details, ip_addr),
        commit=True
    )
