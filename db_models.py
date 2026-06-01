"""
db_models.py
============
SQLAlchemy ORM models — the application's database layer.

Tables
------
- users               : registered accounts (role = 'user' | 'admin')
- emotion_detections  : every emotion prediction performed by a user
- audit_logs          : security / activity trail

Using an ORM gives us parameterised queries (SQL-injection safe) and a single
source of truth for the schema. A plain SQL mirror is kept in
`database/schema.sql` for documentation / manual MySQL setup.
"""

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    fullname = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")  # 'user' | 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    detections = db.relationship(
        "EmotionDetection",
        backref="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    logs = db.relationship(
        "AuditLog",
        backref="user",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    # --- Password helpers (hashing, never store plaintext) ---
    def set_password(self, raw_password: str) -> None:
        # pbkdf2:sha256 is portable across Python builds (Werkzeug's newer
        # scrypt default needs OpenSSL scrypt support, which some builds lack).
        self.password_hash = generate_password_hash(
            raw_password, method="pbkdf2:sha256"
        )

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fullname": self.fullname,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat(),
            "total_detections": self.detections.count(),
        }

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class EmotionDetection(db.Model):
    __tablename__ = "emotion_detections"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    emotion = db.Column(db.String(30), nullable=False, index=True)
    confidence = db.Column(db.Float, nullable=False, default=0.0)
    source = db.Column(db.String(20), nullable=False, default="image")  # image | webcam
    image_path = db.Column(db.String(255), nullable=True)
    faces_count = db.Column(db.Integer, default=1)
    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "emotion": self.emotion,
            "confidence": round(self.confidence, 2),
            "source": self.source,
            "image_path": self.image_path,
            "faces_count": self.faces_count,
            "date": self.created_at.strftime("%Y-%m-%d"),
            "time": self.created_at.strftime("%H:%M:%S"),
            "created_at": self.created_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<Detection {self.emotion} {self.confidence:.1f}%>"


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(255), nullable=False)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=True, index=True
    )
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "action": self.action,
            "user_id": self.user_id,
            "ip_address": self.ip_address,
            "timestamp": self.timestamp.isoformat(),
        }

    def __repr__(self) -> str:
        return f"<AuditLog {self.action}>"


def log_action(action: str, user_id=None, ip_address=None) -> None:
    """Convenience helper to append an audit-trail entry."""
    entry = AuditLog(action=action, user_id=user_id, ip_address=ip_address)
    db.session.add(entry)
    db.session.commit()


@login_manager.user_loader
def load_user(user_id: str):
    """Flask-Login callback to reload a user from the session."""
    return db.session.get(User, int(user_id))
