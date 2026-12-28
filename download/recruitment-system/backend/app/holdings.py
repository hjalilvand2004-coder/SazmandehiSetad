"""ساختار هلدینگ و شرکت‌های زیرمجموعه — backfill خودکار + نگاشت شرکت→هلدینگ.

هر شرکت (org_name) که در کاربران/درخواست‌ها/تشکیلات دیده شود به‌صورت خودکار در
org_companies ثبت می‌شود؛ هلدینگ مادر در UI قابل ویرایش است و گزارش‌های مدیریتی
از همین نگاشت برای فیلتر/گروه‌بندی هلدینگ استفاده می‌کنند.
"""
from sqlalchemy.orm import Session

from .models import OrgCompany, OrgUnit, RecruitmentRequest, User


def ensure_company_rows(db: Session) -> None:
    """شرکت‌های موجود در دیتابیس را به جدول هلدینگ/شرکت اضافه می‌کند (idempotent)."""
    names: set[str] = set()
    names.update(n for (n,) in db.query(User.org_name).distinct() if n)
    names.update(n for (n,) in db.query(RecruitmentRequest.company_org).distinct() if n)
    names.update(n for (n,) in db.query(OrgUnit.org_name).distinct() if n)

    known = {c.name for c in db.query(OrgCompany).all()}
    order = 100
    for n in sorted(names - known):
        kind = "HOLDING" if "هلدینگ" in n else "COMPANY"
        db.add(OrgCompany(name=n, kind=kind, parent_id=None, sort_order=order))
        order += 1
    if names - known:
        db.commit()


def seed_default_holdings(db: Session) -> None:
    """دو هلدینگ نمونه (در صورت نبود) + انتساب خودکار شرکت‌های نمونه — idempotent.
    در دیتابیس واقعی، شرکت‌های بدون هلدینگ از UI منابع انسانی انتساب می‌شوند."""
    h1 = db.query(OrgCompany).filter(OrgCompany.name == "هلدینگ صنایع نمونه").first()
    if not h1:
        h1 = OrgCompany(name="هلدینگ صنایع نمونه", kind="HOLDING", sort_order=0)
        db.add(h1)
    h2 = db.query(OrgCompany).filter(OrgCompany.name == "هلدینگ پتروشیمی نمونه").first()
    if not h2:
        h2 = OrgCompany(name="هلدینگ پتروشیمی نمونه", kind="HOLDING", sort_order=1)
        db.add(h2)
    db.commit()
    for c in db.query(OrgCompany).filter(OrgCompany.kind == "COMPANY", OrgCompany.parent_id.is_(None)).all():
        if "پتروشیمی" in c.name:
            c.parent_id = h2.id
        elif "زیرمجموعه نمونه" in c.name:
            c.parent_id = h1.id
    db.commit()


def company_holding_map(db: Session) -> dict[str, str]:
    """نگاشت نام شرکت → نام هلدینگ مادر (شرکت بدون هلدینگ → "")."""
    rows = db.query(OrgCompany).all()
    by_id = {c.id: c for c in rows}
    out: dict[str, str] = {}
    for c in rows:
        if c.kind != "COMPANY":
            continue
        p = by_id.get(c.parent_id) if c.parent_id else None
        out[c.name] = p.name if p else ""
    return out


def holding_name_for(db: Session, company_name: str | None) -> str:
    if not company_name:
        return ""
    return company_holding_map(db).get(company_name, "")
