"""مدیریت کاربران سامانه — فقط مدیر سامانه (ADMIN).

تعریف کاربر در نقش‌های موجود + سطح دسترسی سازمانی (org_name) + فعال/غیرفعال + تعیین رمز.
محافظت‌ها: عدم امکان غیرفعال‌سازی خود، عدم امکان تغییر نقش خود از ADMIN، رمز حداقل ۶ کاراکتر.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import get_current_user, hash_password, require_roles
from ..database import get_db
from ..models import User
from ..workflow import ROLE_LABELS, Role

router = APIRouter(prefix="/admin/users", tags=["admin-users"])

VALID_ROLES = [Role.COMPANY, Role.GROUP, Role.HQ_HR, Role.TCG, Role.SECURITY, Role.SELECTION, Role.ADMIN]


def _user_row(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "full_name": u.full_name,
        "role": u.role,
        "role_label": ROLE_LABELS.get(u.role, u.role),
        "org_name": u.org_name,
        "is_active": bool(u.is_active),
    }


class UserIn(BaseModel):
    username: str
    password: str = Field(..., min_length=6, description="رمز عبور — حداقل ۶ کاراکتر")
    full_name: str
    role: str
    org_name: str = ""
    is_active: bool = True


class UserPatchIn(BaseModel):
    full_name: str | None = None
    role: str | None = None
    org_name: str | None = None
    is_active: bool | None = None
    password: str | None = Field(None, min_length=6)


@router.get("")
def list_users(
    user: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    return [_user_row(u) for u in db.query(User).order_by(User.id).all()]


@router.get("/roles")
def roles(user: User = Depends(require_roles(Role.ADMIN))):
    return [{"value": r, "label": ROLE_LABELS.get(r, r)} for r in VALID_ROLES]


@router.post("")
def create_user(
    body: UserIn,
    user: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    if body.role not in VALID_ROLES:
        raise HTTPException(400, "نقش انتخاب‌شده معتبر نیست")
    username = body.username.strip().lower()
    if len(username) < 3:
        raise HTTPException(400, "نام کاربری باید حداقل ۳ کاراکتر باشد")
    if db.query(User).filter(User.username == username).count():
        raise HTTPException(400, "این نام کاربری قبلاً ثبت شده است")
    if not body.full_name.strip():
        raise HTTPException(400, "نام و نام خانوادگی الزامی است")
    salt, password_hash = hash_password(body.password)
    u = User(
        username=username,
        password_hash=password_hash,
        salt=salt,
        full_name=body.full_name.strip(),
        role=body.role,
        org_name=body.org_name.strip(),
        is_active=body.is_active,
    )
    db.add(u)
    db.commit()
    return _user_row(u)


@router.patch("/{user_id}")
def patch_user(
    user_id: int,
    body: UserPatchIn,
    user: User = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(404, "کاربر یافت نشد")
    if u.id == user.id:
        if body.is_active is False:
            raise HTTPException(400, "غیرفعال‌سازی حساب خودتان مجاز نیست")
        if body.role and body.role != Role.ADMIN:
            raise HTTPException(400, "تغییر نقش حساب خودتان از مدیر سامانه مجاز نیست")
    if body.role is not None:
        if body.role not in VALID_ROLES:
            raise HTTPException(400, "نقش انتخاب‌شده معتبر نیست")
        u.role = body.role
    if body.full_name is not None:
        if not body.full_name.strip():
            raise HTTPException(400, "نام و نام خانوادگی نمی‌تواند خالی باشد")
        u.full_name = body.full_name.strip()
    if body.org_name is not None:
        u.org_name = body.org_name.strip()
    if body.is_active is not None:
        u.is_active = body.is_active
    if body.password:
        salt, password_hash = hash_password(body.password)
        u.salt = salt
        u.password_hash = password_hash
    db.commit()
    return _user_row(u)
