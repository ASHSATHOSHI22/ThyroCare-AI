"""
Security utilities: Argon2id password hashing, opaque server-side sessions,
CSRF verification, login rate limiting, input validation, and RBAC decorators.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Callable, Deque, Dict, Optional, Tuple

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from flask import current_app, g, jsonify, request

from app.extensions import db
from app.models import AuditLog, Doctor, User, UserSession

# Argon2id password hasher (Type.ID is default in argon2-cffi, specified explicitly for clarity)
from argon2 import Type

_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^\+?[0-9\-\s()]{7,20}$")

# Sliding window login attempts tracker: key -> deque[timestamps]
_login_attempts: Dict[str, Deque[float]] = defaultdict(deque)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def sanitize_text(value: Optional[str], max_len: int = 500) -> str:
    if value is None:
        return ""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", str(value)).strip()
    return cleaned[:max_len]


def validate_email(email: str) -> bool:
    return bool(email and len(email) <= 255 and EMAIL_REGEX.match(email))


def validate_phone(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone))


def validate_password_strength(password: str) -> Optional[str]:
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must not exceed 128 characters."
    if not re.search(r"[A-Z]", password):
        return "Password must include at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must include at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return "Password must include at least one number."
    if not re.search(r"[^A-Za-z0-9]", password):
        return "Password must include at least one special character."
    return None


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token(num_bytes: int = 48) -> str:
    return secrets.token_urlsafe(num_bytes)


def check_login_rate_limit(identifier: str) -> Tuple[bool, int]:
    """
    Check if identifier (e.g. 'ip:email') exceeded login attempts.
    Returns (allowed, retry_after_seconds).
    """
    max_attempts = current_app.config.get("LOGIN_RATE_LIMIT_MAX_ATTEMPTS", 5)
    window_sec = current_app.config.get("LOGIN_RATE_LIMIT_WINDOW_SECONDS", 300)
    now = time.monotonic()
    q = _login_attempts[identifier]
    while q and (now - q[0]) > window_sec:
        q.popleft()
    if len(q) >= max_attempts:
        retry_after = max(1, int(window_sec - (now - q[0])))
        return False, retry_after
    return True, 0


def record_failed_login(identifier: str) -> None:
    _login_attempts[identifier].append(time.monotonic())


def clear_login_attempts(identifier: str) -> None:
    _login_attempts.pop(identifier, None)


def reset_rate_limiter() -> None:
    _login_attempts.clear()


def create_server_session(user: User, remember_me: bool = False) -> Tuple[str, UserSession]:
    """Create a new server-side session with fresh opaque token and CSRF token."""
    raw_token = generate_opaque_token(48)
    csrf_token = generate_opaque_token(32)
    ttl = (
        current_app.config["REMEMBER_ME_EXPIRATION"]
        if remember_me
        else current_app.config["SESSION_EXPIRATION"]
    )
    now = utcnow()
    session_obj = UserSession(
        session_token_hash=hash_token(raw_token),
        csrf_token=csrf_token,
        user_id=user.id,
        remember_me=remember_me,
        created_at=now,
        expires_at=now + timedelta(seconds=ttl),
    )
    db.session.add(session_obj)
    return raw_token, session_obj


def set_auth_cookie(response, raw_token: str, remember_me: bool) -> None:
    cookie_name = current_app.config["SESSION_COOKIE_NAME"]
    max_age = (
        current_app.config["REMEMBER_ME_EXPIRATION"]
        if remember_me
        else None  # Browser session cookie for standard non-remember-me login, or short max_age
    )
    response.set_cookie(
        cookie_name,
        raw_token,
        max_age=max_age,
        httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
        path="/",
    )


def clear_auth_cookie(response) -> None:
    cookie_name = current_app.config["SESSION_COOKIE_NAME"]
    response.delete_cookie(
        cookie_name,
        path="/",
        httponly=True,
        secure=current_app.config["SESSION_COOKIE_SECURE"],
        samesite=current_app.config["SESSION_COOKIE_SAMESITE"],
    )


def revoke_all_user_sessions(user_id: int) -> None:
    now = utcnow()
    UserSession.query.filter(
        UserSession.user_id == user_id,
        UserSession.revoked_at.is_(None),
    ).update({"revoked_at": now}, synchronize_session=False)


def load_authenticated_session() -> Tuple[Optional[User], Optional[UserSession]]:
    cookie_name = current_app.config["SESSION_COOKIE_NAME"]
    raw_token = request.cookies.get(cookie_name)
    if not raw_token:
        return None, None
    token_digest = hash_token(raw_token)
    session_obj = UserSession.query.filter_by(session_token_hash=token_digest).first()
    if not session_obj or session_obj.revoked_at is not None:
        return None, None
    expires_at = ensure_aware(session_obj.expires_at)
    if expires_at is None or expires_at <= utcnow():
        return None, None
    user = db.session.get(User, session_obj.user_id)
    if not user or not user.is_active:
        return None, None
    return user, session_obj


def verify_csrf_for_session(session_obj: Optional[UserSession]) -> bool:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return True
    if session_obj is None:
        return True
    header_token = request.headers.get("X-CSRF-Token", "")
    if not header_token:
        return False
    return hmac.compare_digest(header_token, session_obj.csrf_token)


def record_audit_log(
    user_id: Optional[int],
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    details: Optional[str] = None,
) -> None:
    entry = AuditLog(
        user_id=user_id,
        action=action[:100],
        resource_type=resource_type[:60],
        resource_id=str(resource_id)[:64] if resource_id is not None else None,
        details=sanitize_text(details, 500) if details else None,
        timestamp=utcnow(),
    )
    db.session.add(entry)


def require_auth(fn: Callable) -> Callable:
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user, session_obj = load_authenticated_session()
        if not user or not session_obj:
            return jsonify({"error": "Authentication required."}), 401
        if not verify_csrf_for_session(session_obj):
            return jsonify({"error": "Invalid or missing CSRF token."}), 403
        g.current_user = user
        g.current_session = session_obj
        return fn(*args, **kwargs)

    return wrapper


def require_role(*roles: str) -> Callable:
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            if g.current_user.role not in roles:
                return jsonify({"error": "Forbidden: insufficient role permissions."}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def require_verified_doctor(fn: Callable) -> Callable:
    @wraps(fn)
    @require_role("doctor")
    def wrapper(*args, **kwargs):
        doctor = Doctor.query.filter_by(user_id=g.current_user.id).first()
        if not doctor:
            return jsonify({"error": "Doctor profile not found."}), 404
        if doctor.verification_status != "verified":
            return (
                jsonify(
                    {
                        "error": (
                            "Access denied: doctor account verification status is "
                            f"'{doctor.verification_status}'. Verified status is required to access clinical records."
                        ),
                        "verification_status": doctor.verification_status,
                    }
                ),
                403,
            )
        g.current_doctor = doctor
        return fn(*args, **kwargs)

    return wrapper
