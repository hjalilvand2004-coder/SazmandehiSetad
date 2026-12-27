from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import create_session, get_current_user, user_payload, verify_password
from ..database import get_db
from ..models import User
from ..schemas import LoginIn

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username.strip()).first()
    if user is None or not verify_password(body.password, user.salt, user.password_hash):
        raise HTTPException(401, "نام کاربری یا رمز عبور اشتباه است")
    if not user.is_active:
        raise HTTPException(401, "حساب کاربری غیرفعال است")
    token = create_session(db, user)
    return {"token": token, "user": user_payload(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user_payload(user)}
