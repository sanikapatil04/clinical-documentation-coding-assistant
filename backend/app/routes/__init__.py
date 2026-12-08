from .health import health_bp
from .auth import auth_bp
from .patients import patients_bp
from .notes import notes_bp
from .ai import ai_bp
from .coding import coding_bp
from .feedback import feedback_bp
from .analytics import analytics_bp
from .audit import audit_bp
from .users import users_bp

__all__ = [
    "health_bp",
    "auth_bp",
    "patients_bp",
    "notes_bp",
    "ai_bp",
    "coding_bp",
    "feedback_bp",
    "analytics_bp",
    "audit_bp",
    "users_bp"
]
