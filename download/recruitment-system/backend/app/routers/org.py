"""ساختار و تشکیلات + منابع انسانی: درخت سازمانی، پست‌های سازمانی، نیروها و تحلیل کمبود نیرو.

کنترل دسترسی:
- COMPANY: فقط تشکیلات شرکت خود + ویرایش تشکیلات/نیروی شرکت خود
- GROUP / HQ_HR / ADMIN: مشاهده کل تشکیلات زیرمجموعه‌ها + نیروها؛ ویرایش برای HQ_HR/ADMIN
- TCG / SECURITY / SELECTION: نمای ساختاری (نام واحدها، ظرفیت، تعداد شاغل/خلص) بدون اطلاعات شخصی نیروها
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import (
    EMPLOYEE_STATUSES,
    EMPLOYMENT_TYPES,
    ORG_UNIT_TYPES,
    Employee,
    OrgCompany,
    OrgPosition,
    OrgUnit,
    RecruitmentRequest,
    User,
)
from ..workflow import Role

router = APIRouter(prefix="/org", tags=["org-structure"])

EDIT_ROLES = (Role.COMPANY, Role.HQ_HR, Role.ADMIN)
FULL_DATA_ROLES = (Role.COMPANY, Role.GROUP, Role.HQ_HR, Role.ADMIN)


class UnitIn(BaseModel):
    parent_id: int | None = None
    name: str
    code: str = ""
    unit_type: str = "UNIT"
    authorized_headcount: int = Field(0, ge=0)


class UnitPatchIn(BaseModel):
    name: str | None = None
    code: str | None = None
    unit_type: str | None = None
    authorized_headcount: int | None = Field(None, ge=0)
    sort_order: int | None = None


class PositionIn(BaseModel):
    title: str
    job_class: str = ""
    position_type: str = "EXPERT"
    count: int = Field(1, ge=1)
    notes: str = ""


class EmployeeIn(BaseModel):
    full_name: str
    national_id: str = ""
    personnel_code: str = ""
    org_unit_id: int | None = None
    org_position_id: int | None = None
    employment_type: str = "OFFICIAL"
    status: str = "ACTIVE"
    job_title: str = ""
    education: str = ""
    hire_date: str = ""


def _is_editable(user: User, unit: OrgUnit | None = None) -> bool:
    if user.role in (Role.HQ_HR, Role.ADMIN):
        return True
    if user.role == Role.COMPANY and (unit is None or unit.org_name == user.org_name):
        return True
    return False


def _employees_visible(user: User) -> bool:
    return user.role in FULL_DATA_ROLES


def _scope_orgs(db: Session, user: User) -> list[str]:
    if user.role in (Role.COMPANY,):
        return [user.org_name]
    rows = db.query(OrgUnit.org_name).distinct().all()
    orgs = sorted({r[0] for r in rows})
    if user.org_name and user.org_name not in orgs:
        orgs.append(user.org_name)
    return orgs


def _unit_stats(unit: OrgUnit) -> dict:
    active = sum(1 for e in unit.employees if e.status == "ACTIVE")
    total = len(unit.employees)
    posts_total = sum(p.count for p in unit.positions)
    authorized = unit.authorized_headcount or posts_total
    vacancy = max(authorized - active, 0)
    fill_pct = round(active * 100 / authorized) if authorized else 0
    return {
        "authorized": authorized,
        "posts": posts_total,
        "employees_active": active,
        "employees_total": total,
        "vacancy": vacancy,
        "fill_pct": fill_pct,
    }


def _unit_dict(unit: OrgUnit, employees_visible: bool = False) -> dict:
    d = {
        "id": unit.id,
        "org_name": unit.org_name,
        "parent_id": unit.parent_id,
        "name": unit.name,
        "code": unit.code,
        "unit_type": unit.unit_type,
        "unit_type_label": ORG_UNIT_TYPES.get(unit.unit_type, unit.unit_type),
        "authorized_headcount": unit.authorized_headcount,
        "sort_order": unit.sort_order,
        "stats": _unit_stats(unit),
        "positions": [
            {
                "id": p.id,
                "title": p.title,
                "job_class": p.job_class,
                "position_type": p.position_type,
                "count": p.count,
                "notes": p.notes,
            }
            for p in unit.positions
        ],
    }
    if employees_visible:
        d["employees"] = [_employee_dict(e) for e in unit.employees]
    else:
        d["employees_count"] = _unit_stats(unit)["employees_active"]
    return d


def _employee_dict(e: Employee) -> dict:
    return {
        "id": e.id,
        "org_name": e.org_name,
        "org_unit_id": e.org_unit_id,
        "org_unit_name": e.unit.name if e.unit else "",
        "org_position_id": e.org_position_id,
        "position_title": e.position.title if e.position else "",
        "full_name": e.full_name,
        "national_id": e.national_id,
        "personnel_code": e.personnel_code,
        "employment_type": e.employment_type,
        "employment_type_label": EMPLOYMENT_TYPES.get(e.employment_type, e.employment_type),
        "status": e.status,
        "status_label": EMPLOYEE_STATUSES.get(e.status, e.status),
        "job_title": e.job_title,
        "education": e.education,
        "hire_date": e.hire_date,
    }


def _build_tree(db: Session, user: User, org_name: str | None) -> list[dict]:
    """Recursive scoped tree; children computed from parent_id."""
    units = db.query(OrgUnit).order_by(OrgUnit.sort_order, OrgUnit.id).all()
    if user.role == Role.COMPANY:
        units = [u for u in units if u.org_name == user.org_name]
    if org_name:
        units = [u for u in units if u.org_name == org_name]
    visible = employees_visible = _employees_visible(user)
    by_parent: dict[int | None, list[OrgUnit]] = {}
    for u in units:
        by_parent.setdefault(u.parent_id if u.parent_id in {x.id for x in units} else None, []).append(u)

    def node(u: OrgUnit) -> dict:
        d = _unit_dict(u, employees_visible=visible)
        d["children"] = [node(c) for c in by_parent.get(u.id, [])]
        return d

    return [node(root) for root in by_parent.get(None, [])]


@router.get("/companies")
def companies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """فهرست شرکت‌های قابل مشاهده برای فیلترها."""
    return _scope_orgs(db, user)


@router.get("/tree")
def tree(
    org_name: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"roots": _build_tree(db, user, org_name), "can_edit": user.role in EDIT_ROLES,
            "employees_visible": _employees_visible(user)}


@router.get("/units/{unit_id}")
def unit_detail(
    unit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.get(OrgUnit, unit_id)
    if unit is None:
        raise HTTPException(404, "واحد تشکیلاتی یافت نشد")
    if user.role == Role.COMPANY and unit.org_name != user.org_name:
        raise HTTPException(403, "دسترسی به تشکیلات شرکت دیگر مجاز نیست")
    d = _unit_dict(unit, employees_visible=_employees_visible(user))
    kids = db.query(OrgUnit).filter(OrgUnit.parent_id == unit.id).order_by(OrgUnit.sort_order, OrgUnit.id).all()
    d["children"] = [_unit_dict(c, employees_visible=_employees_visible(user)) for c in kids]
    d["can_edit"] = _is_editable(user, unit)
    return d


@router.post("/units")
def create_unit(
    body: UnitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.unit_type not in ORG_UNIT_TYPES:
        raise HTTPException(400, "نوع واحد تشکیلاتی معتبر نیست")
    org_name = user.org_name
    if body.parent_id:
        parent = db.get(OrgUnit, body.parent_id)
        if parent is None:
            raise HTTPException(404, "واحد والد یافت نشد")
        if not _is_editable(user, parent):
            raise HTTPException(403, "اجازه تعریف زیرمجموعه در این بخش را ندارید")
        org_name = parent.org_name
    elif user.role not in (Role.HQ_HR, Role.ADMIN):
        raise HTTPException(403, "تعریف واحد ریشه فقط توسط منابع انسانی ستاد یا مدیر سامانه مجاز است")
    if user.role == Role.COMPANY and org_name != user.org_name:
        raise HTTPException(403, "تعریف واحد برای شرکت دیگر مجاز نیست")
    unit = OrgUnit(
        org_name=org_name,
        parent_id=body.parent_id,
        name=body.name.strip(),
        code=body.code.strip(),
        unit_type=body.unit_type,
        authorized_headcount=body.authorized_headcount,
    )
    db.add(unit)
    db.commit()
    return {"id": unit.id, "message": "واحد تشکیلاتی ایجاد شد"}


@router.patch("/units/{unit_id}")
def patch_unit(
    unit_id: int,
    body: UnitPatchIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.get(OrgUnit, unit_id)
    if unit is None:
        raise HTTPException(404, "واحد تشکیلاتی یافت نشد")
    if not _is_editable(user, unit):
        raise HTTPException(403, "اجازه ویرایش این واحد را ندارید")
    if body.unit_type and body.unit_type not in ORG_UNIT_TYPES:
        raise HTTPException(400, "نوع واحد تشکیلاتی معتبر نیست")
    for field in ("name", "code", "unit_type", "authorized_headcount", "sort_order"):
        value = getattr(body, field)
        if value is not None:
            setattr(unit, field, value)
    db.commit()
    return {"message": "ویرایش ثبت شد"}


@router.delete("/units/{unit_id}")
def delete_unit(
    unit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.get(OrgUnit, unit_id)
    if unit is None:
        raise HTTPException(404, "واحد تشکیلاتی یافت نشد")
    if not _is_editable(user, unit):
        raise HTTPException(403, "اجازه حذف این واحد را ندارید")
    if db.query(OrgUnit).filter(OrgUnit.parent_id == unit_id).count():
        raise HTTPException(400, "ابتدا زیرمجموعه‌های این واحد را حذف یا منتقل کنید")
    if unit.employees:
        raise HTTPException(400, "این واحد دارای نیروی انسانی است؛ ابتدا نیروها را منتقل کنید")
    if unit.positions:
        raise HTTPException(400, "این واحد دارای پست سازمانی مصوب است؛ ابتدا پست‌ها را حذف کنید")
    db.delete(unit)
    db.commit()
    return {"message": "واحد حذف شد"}


@router.post("/units/{unit_id}/positions")
def add_position(
    unit_id: int,
    body: PositionIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    unit = db.get(OrgUnit, unit_id)
    if unit is None:
        raise HTTPException(404, "واحد تشکیلاتی یافت نشد")
    if not _is_editable(user, unit):
        raise HTTPException(403, "اجازه تعریف پست سازمانی در این واحد را ندارید")
    if body.position_type not in ("EXPERT", "WORKER"):
        raise HTTPException(400, "نوع شغل معتبر نیست")
    p = OrgPosition(org_unit_id=unit_id, title=body.title.strip(), job_class=body.job_class,
                    position_type=body.position_type, count=body.count, notes=body.notes)
    db.add(p)
    db.commit()
    return {"id": p.id, "message": "پست سازمانی ثبت شد"}


@router.delete("/positions/{position_id}")
def delete_position(
    position_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.get(OrgPosition, position_id)
    if p is None:
        raise HTTPException(404, "پست سازمانی یافت نشد")
    unit = db.get(OrgUnit, p.org_unit_id)
    if not _is_editable(user, unit):
        raise HTTPException(403, "اجازه حذف این پست را ندارید")
    in_use = db.query(Employee).filter(Employee.org_position_id == position_id).count()
    if in_use:
        raise HTTPException(400, "این پست به نیروی انسانی اختصاص یافته است")
    db.delete(p)
    db.commit()
    return {"message": "پست سازمانی حذف شد"}


@router.get("/employees")
def list_employees(
    org_name: str | None = None,
    unit_id: int | None = None,
    status: str | None = None,
    employment_type: str | None = None,
    q: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not _employees_visible(user):
        raise HTTPException(403, "مشاهده فهرست نیروی انسانی برای نقش شما مجاز نیست")
    query = db.query(Employee)
    if user.role == Role.COMPANY:
        query = query.filter(Employee.org_name == user.org_name)
    elif org_name:
        query = query.filter(Employee.org_name == org_name)
    if unit_id:
        query = query.filter(Employee.org_unit_id == unit_id)
    if status:
        query = query.filter(Employee.status == status)
    if employment_type:
        query = query.filter(Employee.employment_type == employment_type)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((Employee.full_name.ilike(like)) | (Employee.personnel_code.ilike(like)))
    return [_employee_dict(e) for e in query.order_by(Employee.org_name, Employee.id).limit(600).all()]


@router.post("/employees")
def create_employee(
    body: EmployeeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return _upsert_employee(db, user, body)


@router.patch("/employees/{employee_id}")
def patch_employee(
    employee_id: int,
    body: EmployeeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    e = db.get(Employee, employee_id)
    if e is None:
        raise HTTPException(404, "نیروی انسانی یافت نشد")
    if not _is_editable(user, db.get(OrgUnit, e.org_unit_id) if e.org_unit_id else None) and not (
        user.role in (Role.HQ_HR, Role.ADMIN)
    ):
        raise HTTPException(403, "اجازه ویرایش این نیرو را ندارید")
    return _upsert_employee(db, user, body, existing=e)


def _upsert_employee(db: Session, user: User, body: EmployeeIn, existing: Employee | None = None) -> dict:
    if body.employment_type not in EMPLOYMENT_TYPES:
        raise HTTPException(400, "نوع استخدام معتبر نیست")
    if body.status not in EMPLOYEE_STATUSES:
        raise HTTPException(400, "وضعیت نیرو معتبر نیست")
    if not body.full_name.strip():
        raise HTTPException(400, "نام و نام خانوادگی الزامی است")
    unit = db.get(OrgUnit, body.org_unit_id) if body.org_unit_id else None
    if body.org_unit_id and unit is None:
        raise HTTPException(404, "واحد تشکیلاتی یافت نشد")
    if user.role == Role.COMPANY and unit is not None and unit.org_name != user.org_name:
        raise HTTPException(403, "ثبت نیرو برای شرکت دیگر مجاز نیست")
    position = db.get(OrgPosition, body.org_position_id) if body.org_position_id else None
    if position is not None and unit is not None and position.org_unit_id != unit.id:
        raise HTTPException(400, "پست انتخاب‌شده به واحد دیگری تعلق دارد")
    target_org = unit.org_name if unit is not None else (user.org_name if user.role == Role.COMPANY else (existing.org_name if existing else user.org_name))
    e = existing or Employee(org_name=target_org)
    e.org_name = target_org
    e.org_unit_id = body.org_unit_id
    e.org_position_id = body.org_position_id
    e.full_name = body.full_name.strip()
    e.national_id = body.national_id.strip()
    e.personnel_code = body.personnel_code.strip()
    e.employment_type = body.employment_type
    e.status = body.status
    e.job_title = body.job_title.strip() or (position.title if position else "")
    e.education = body.education.strip()
    e.hire_date = body.hire_date.strip()
    if existing is None:
        db.add(e)
    db.commit()
    return {"id": e.id, "message": "اطلاعات نیرو ذخیره شد"}


@router.delete("/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    e = db.get(Employee, employee_id)
    if e is None:
        raise HTTPException(404, "نیروی انسانی یافت نشد")
    unit = db.get(OrgUnit, e.org_unit_id) if e.org_unit_id else None
    if not (user.role in (Role.HQ_HR, Role.ADMIN) or (user.role == Role.COMPANY and unit is not None and unit.org_name == user.org_name)):
        raise HTTPException(403, "اجازه حذف این نیرو را ندارید")
    db.delete(e)
    db.commit()
    return {"message": "نیروی انسانی حذف شد"}


@router.get("/summary")
def org_summary(
    org_name: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """تحلیل منابع انسانی: ظرفیت، شاغل، کمبود نیرو، ترکیب استخدام و پست‌ها."""
    units = db.query(OrgUnit).order_by(OrgUnit.sort_order, OrgUnit.id).all()
    if user.role == Role.COMPANY:
        units = [u for u in units if u.org_name == user.org_name]
    elif org_name:
        units = [u for u in units if u.org_name == org_name]

    orgs: dict[str, dict] = {}
    unit_rows: list[dict] = []
    emp_dist: dict[str, int] = {}
    status_dist: dict[str, int] = {}
    post_type_dist: dict[str, int] = {}
    hire_years: dict[str, int] = {}
    # جلوگیری از شمارش دوبل ظرفیت: سطح شرکت فقط از واحدهای برگ شمرده می‌شود
    leaf_ids = {u.id for u in units} - {u.parent_id for u in units if u.parent_id}
    for u in units:
        s = _unit_stats(u)
        row = orgs.setdefault(
            u.org_name,
            {"org_name": u.org_name, "authorized": 0, "active": 0, "leave": 0, "separated": 0, "vacancy": 0},
        )
        if u.id in leaf_ids:
            row["authorized"] += s["authorized"]
        row["active"] += s["employees_active"]
        row["vacancy"] = max(row["authorized"] - row["active"], 0)
        for e in u.employees:
            if user.role == Role.COMPANY and e.org_name != user.org_name:
                continue
            emp_dist[e.employment_type] = emp_dist.get(e.employment_type, 0) + 1
            status_dist[e.status] = status_dist.get(e.status, 0) + 1
            if e.status == "LEAVE":
                row["leave"] += 1
            elif e.status == "SEPARATED":
                row["separated"] += 1
            year = (e.hire_date or "")[:4]
            if year:
                hire_years[year] = hire_years.get(year, 0) + 1
        for p in u.positions:
            post_type_dist[p.position_type] = post_type_dist.get(p.position_type, 0) + p.count
        unit_rows.append({
            "unit_id": u.id,
            "org_name": u.org_name,
            "unit": u.name,
            "unit_type_label": ORG_UNIT_TYPES.get(u.unit_type, u.unit_type),
            **s,
        })

    for row in orgs.values():
        row["fill_pct"] = round(row["active"] * 100 / row["authorized"]) if row["authorized"] else 0
    # ظرفیت مصوب سطح شرکت: از پست مصوب گره ریشه شرکت (در نبود آن: مجموع واحدهای برگ)
    for u in units:
        if u.unit_type == "COMPANY" and u.org_name in orgs:
            row = orgs[u.org_name]
            if u.authorized_headcount:
                row["authorized"] = u.authorized_headcount
            row["vacancy"] = max(row["authorized"] - row["active"], 0)
            row["fill_pct"] = round(row["active"] * 100 / row["authorized"]) if row["authorized"] else 0
    unit_rows.sort(key=lambda r: -r["vacancy"])
    return {
        "orgs": list(orgs.values()),
        "units": unit_rows,
        "employment_dist": [
            {"label": EMPLOYMENT_TYPES.get(k, k), "value": v} for k, v in emp_dist.items()
        ],
        "status_dist": [
            {"label": EMPLOYEE_STATUSES.get(k, k), "value": v} for k, v in status_dist.items()
        ],
        "post_type_dist": [
            {"label": "کارشناسی و بالاتر" if k == "EXPERT" else "کارگری", "value": v}
            for k, v in post_type_dist.items()
        ],
        "hire_trend": [{"label": y, "value": v} for y, v in sorted(hire_years.items())],
        "top_vacancy_units": unit_rows[:8],
    }


@router.get("/karsanji-sync")
def karsanji_sync(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """واکشی نمادین کمبود نیرو از سامانه کارسنجی مقصد (شبیه‌سازی اتصال زنده).

    در عملکرد واقعی، این endpoint به WebService کارسنجی متصل می‌شود؛ ساختار پاسخ
    همان ساختار نهایی است تا فرانت‌اند بدون تغییر به اتصال واقعی مهاجرت کند.
    """
    if user.role not in (Role.COMPANY, Role.GROUP, Role.HQ_HR, Role.ADMIN):
        raise HTTPException(403, "واکشی از سامانه کارسنجی برای نقش شما مجاز نیست")
    units = db.query(OrgUnit).all()
    if user.role == Role.COMPANY:
        units = [u for u in units if u.org_name == user.org_name]
    leaf_ids = {u.id for u in units} - {u.parent_id for u in units if u.parent_id}
    orgs: dict[str, dict] = {}
    for u in units:
        s = _unit_stats(u)
        row = orgs.setdefault(u.org_name, {"org_name": u.org_name, "authorized": 0, "active": 0, "vacancy": 0, "units": []})
        if u.id in leaf_ids:
            row["authorized"] += s["authorized"]
        row["active"] += s["employees_active"]
        if s["vacancy"] > 0:
            row["units"].append({"unit": u.name, "authorized": s["authorized"],
                                 "active": s["employees_active"], "vacancy": s["vacancy"]})
    for row in orgs.values():
        for u in units:
            if u.unit_type == "COMPANY" and u.org_name == row["org_name"] and u.authorized_headcount:
                row["authorized"] = u.authorized_headcount
        row["vacancy"] = max(row["authorized"] - row["active"], 0)
        row["fill_pct"] = round(row["active"] * 100 / row["authorized"]) if row["authorized"] else 0
        row["units"].sort(key=lambda x: -x["vacancy"])
    return {
        "source": "سامانه کارسنجی (شبیه‌سازی اتصال — در استقرار واقعی: WebService کارسنجی)",
        "synced_at": datetime.utcnow().isoformat(timespec="seconds"),
        "status": "ok",
        "orgs": list(orgs.values()),
    }


# ---------- هلدینگ‌ها و شرکت‌های زیرمجموعه ----------
HOLDING_EDIT_ROLES = (Role.HQ_HR, Role.ADMIN)


class HoldingIn(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    kind: str = "COMPANY"  # HOLDING / COMPANY
    parent_id: int | None = None  # برای شرکت: id هلدینگ مادر


class HoldingPatchIn(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=128)
    parent_id: int | None = None
    active: bool | None = None
    sort_order: int | None = None


def _company_rows(db: Session):
    return db.query(OrgCompany).order_by(OrgCompany.sort_order, OrgCompany.id).all()


@router.get("/holdings")
def holdings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """ساختار هلدینگ‌ها و شرکت‌های زیرمجموعه (برای فیلتر گزارش‌ها و UI)."""
    rows = _company_rows(db)
    by_id = {c.id: c for c in rows}
    out = []
    for h in [c for c in rows if c.kind == "HOLDING"]:
        out.append({
            "id": h.id,
            "name": h.name,
            "kind": h.kind,
            "active": h.active,
            "companies": [
                {"id": c.id, "name": c.name, "active": c.active}
                for c in rows if c.kind == "COMPANY" and c.parent_id == h.id
            ],
        })
    loose = [c for c in rows if c.kind == "COMPANY" and (not c.parent_id or c.parent_id not in by_id)]
    return {
        "holdings": out,
        "unassigned": [{"id": c.id, "name": c.name, "active": c.active} for c in loose],
        "can_edit": user.role in HOLDING_EDIT_ROLES,
    }


@router.get("/holding-map")
def holding_map(db: Session = Depends(get_db)):
    """نگاشت نام شرکت → نام هلدینگ (برای برچسب‌گذاری ردیف‌های گزارش‌ها)."""
    from ..holdings import company_holding_map
    return company_holding_map(db)


@router.post("/holdings")
def add_holding(body: HoldingIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role not in HOLDING_EDIT_ROLES:
        raise HTTPException(403, "اجازه ثبت هلدینگ/شرکت فقط با منابع انسانی ستاد یا مدیر سامانه")
    name = body.name.strip()
    if body.kind not in ("HOLDING", "COMPANY"):
        raise HTTPException(400, "نوع نامعتبر")
    if db.query(OrgCompany).filter(OrgCompany.name == name).first():
        raise HTTPException(400, "این نام قبلا ثبت شده است")
    if body.kind == "COMPANY" and body.parent_id:
        parent = db.query(OrgCompany).filter(OrgCompany.id == body.parent_id, OrgCompany.kind == "HOLDING").first()
        if not parent:
            raise HTTPException(400, "هلدینگ مادر یافت نشد")
    max_order = db.query(OrgCompany).count() * 10
    row = OrgCompany(name=name, kind=body.kind,
                     parent_id=body.parent_id if body.kind == "COMPANY" else None,
                     sort_order=max_order)
    db.add(row)
    db.commit()
    return {"id": row.id, "name": row.name, "kind": row.kind}


@router.put("/holdings/{cid}")
def patch_holding(cid: int, body: HoldingPatchIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role not in HOLDING_EDIT_ROLES:
        raise HTTPException(403, "اجازه ویرایش فقط با منابع انسانی ستاد یا مدیر سامانه")
    row = db.query(OrgCompany).filter(OrgCompany.id == cid).first()
    if not row:
        raise HTTPException(404, "یافت نشد")
    if body.name is not None and body.name.strip() != row.name:
        new_name = body.name.strip()
        if db.query(OrgCompany).filter(OrgCompany.name == new_name, OrgCompany.id != cid).first():
            raise HTTPException(400, "این نام قبلا ثبت شده است")
        # هم‌گامی نام در کاربران/درخواست‌ها/تشکیلات
        old = row.name
        row.name = new_name
        for u in db.query(User).filter(User.org_name == old).all():
            u.org_name = new_name
        for r in db.query(RecruitmentRequest).filter(RecruitmentRequest.company_org == old).all():
            r.company_org = new_name
        for u2 in db.query(OrgUnit).filter(OrgUnit.org_name == old).all():
            u2.org_name = new_name
    if body.parent_id is not None:
        if row.kind == "HOLDING":
            raise HTTPException(400, "هلدینگ مادر ندارد")
        if body.parent_id:
            parent = db.query(OrgCompany).filter(OrgCompany.id == body.parent_id, OrgCompany.kind == "HOLDING").first()
            if not parent or parent.id == row.id:
                raise HTTPException(400, "هلدینگ مادر نامعتبر")
        row.parent_id = body.parent_id or None
    if body.active is not None:
        row.active = body.active
    if body.sort_order is not None:
        row.sort_order = body.sort_order
    db.commit()
    return {"id": row.id, "name": row.name, "kind": row.kind, "parent_id": row.parent_id, "active": row.active}


@router.delete("/holdings/{cid}")
def delete_holding(cid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != Role.ADMIN:
        raise HTTPException(403, "حذف فقط با مدیر سامانه")
    row = db.query(OrgCompany).filter(OrgCompany.id == cid).first()
    if not row:
        raise HTTPException(404, "یافت نشد")
    if row.kind == "HOLDING":
        children = db.query(OrgCompany).filter(OrgCompany.parent_id == cid).count()
        if children:
            raise HTTPException(400, "ابتدا شرکت‌های زیرمجموعه را جابه‌جا کنید")
    db.delete(row)
    db.commit()
    return {"ok": True}
