"""Authentication: PBKDF2 password hashing + DB-backed bearer-token sessions."""
import hashlib
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import AuthSession, User
from .workflow import ROLE_LABELS, Role

_PBKDF2_ITERATIONS = 120_000
bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _PBKDF2_ITERATIONS)
    return salt, digest.hex()


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    _, digest = hash_password(password, salt)
    return secrets.compare_digest(digest, password_hash)


def create_session(db: Session, user: User) -> str:
    token = secrets.token_hex(32)
    db.add(AuthSession(token=token, user_id=user.id))
    db.commit()
    return token


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "احراز هویت لازم است")
    session = db.get(AuthSession, creds.credentials)
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "نشست نامعتبر است؛ دوباره وارد شوید")
    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "کاربر غیرفعال است")
    return user


def require_roles(*roles: str):
    """Dependency factory: allow listed roles (ADMIN always allowed)."""

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles and user.role != Role.ADMIN:
            allowed = " / ".join(ROLE_LABELS.get(r, r) for r in roles)
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"این اقدام فقط برای نقش‌های «{allowed}» مجاز است",
            )
        return user

    return dependency


def user_payload(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "role_label": ROLE_LABELS.get(user.role, user.role),
        "org_name": user.org_name,
    }
