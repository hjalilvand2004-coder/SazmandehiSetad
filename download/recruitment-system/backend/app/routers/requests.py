"""Company-side endpoints: create/submit request, introduce to security, send docs, close."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_roles
from ..database import get_db
from ..jalali import jalali_year
from ..models import PositionItem, RecruitmentRequest, User
from ..serialize import add_log, request_detail, request_summary
from ..schemas import PositionIn, RequestIn
from ..workflow import (
    ApplicantStatus,
    POSITION_TYPES,
    ReqStatus,
    Role,
)

router = APIRouter(prefix="/requests", tags=["requests"])

# گام ۱ بخشنامه: شرکت / تهیه مکاتبه
# گام ۷ بخشنامه: معرفی نفرات تایید شده به حراست و گزینش
# گام ۱۰ بخشنامه: ارسال مستندات تایید شده به منابع انسانی ستاد


def _get_request(db: Session, request_id: int) -> RecruitmentRequest:
    r = db.get(RecruitmentRequest, request_id)
    if r is None:
        raise HTTPException(404, "درخواست یافت نشد")
    return r


def _validate_positions(positions: list[PositionIn]):
    for p in positions:
        if p.position_type not in POSITION_TYPES:
            raise HTTPException(400, f"نوع شغل «{p.position_type}» معتبر نیست")


@router.get("")
def list_requests(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.utcnow()
    query = db.query(RecruitmentRequest).order_by(RecruitmentRequest.id.desc())
    if user.role == Role.COMPANY:
        query = query.filter(RecruitmentRequest.company_org == user.org_name)
    return [request_summary(r, now) for r in query.all()]


@router.post("")
def create_request(
    body: RequestIn,
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    _validate_positions(body.positions)
    seq = db.query(RecruitmentRequest).count() + 1
    r = RecruitmentRequest(
        request_no=f"RQ-{jalali_year()}-{seq:04d}",
        company_org=user.org_name or "شرکت",
        subject=body.subject.strip(),
        description=body.description,
        structure_size=body.structure_size,
        separations_count=body.separations_count,
        separations_detail=body.separations_detail,
        org_unit_id=body.org_unit_id,
        org_unit_name=body.org_unit_name,
        status=ReqStatus.DRAFT,
        created_by=user.id,
    )
    for p in body.positions:
        r.positions.append(
            PositionItem(
                org_title=p.org_title,
                job_title=p.job_title,
                position_type=p.position_type,
                count=p.count,
                education=p.education,
                field=p.field,
                min_experience=p.min_experience,
                age_range=p.age_range,
                classification_code=p.classification_code,
                notes=p.notes,
            )
        )
    db.add(r)
    db.commit()
    add_log(
        db, r, "گام ۱: ثبت مکاتبه درخواست جذب و مشخصات نفرات قطع همکاری / مجوز جذب",
        "", ReqStatus.DRAFT, user,
        f"تعداد پست‌های سازمانی: {len(r.positions)} | جمع ظرفیت درخواستی: {r.requested_sum}",
    )
    db.commit()
    return request_detail(db, r, user)


@router.get("/{request_id}")
def get_request(
    request_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return request_detail(db, _get_request(db, request_id), user)


@router.post("/{request_id}/submit")
def submit_request(
    request_id: int,
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    """گام ۱ → ۲: ارسال مکاتبه به گروه (کمیته جذب) و شروع مهلت یک‌هفته‌ای هلدینگ."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.DRAFT:
        raise HTTPException(400, "این درخواست قبلاً ارسال شده است")
    if not r.positions:
        raise HTTPException(400, "حداقل یک پست سازمانی باید تعریف شود")
    if r.structure_size <= 0:
        raise HTTPException(400, "ساختار مصوب حوزه ستادی باید بزرگ‌تر از صفر باشد")
    r.status = ReqStatus.SUBMITTED
    r.submitted_at = datetime.utcnow()
    add_log(
        db, r, "گام ۱→۲: ارسال مکاتبه به گروه و ثبت در دستور کار کمیته جذب",
        ReqStatus.DRAFT, ReqStatus.SUBMITTED, user,
        "مهلت تعیین تکلیف هلدینگ: حداکثر یک هفته",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/introduce-security")
def introduce_to_security(
    request_id: int,
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    """گام ۷: دریافت صورتجلسه کمیته و ارسال مکاتبه به حراست و گزینش."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.COMMITTEE_FINAL:
        raise HTTPException(400, "تا تایید کمیته جذب مرحله دوم، معرفی به حراست مجاز نیست")
    approved = [a for a in r.applicants if a.status == ApplicantStatus.COMMITTEE_APPROVED]
    if not approved:
        raise HTTPException(400, "هیچ نفر تایید شده‌ای برای معرفی وجود ندارد")
    session2 = next((s for s in r.committee_sessions if s.stage == 2), None)
    minutes_no = session2.minutes_no if session2 else "-"
    r.status = ReqStatus.SECURITY_IN_PROGRESS
    add_log(
        db, r, "گام ۷: معرفی نفرات تایید شده به حراست و گزینش (ارسال مکاتبه اخذ تاییدیه)",
        ReqStatus.COMMITTEE_FINAL, ReqStatus.SECURITY_IN_PROGRESS, user,
        f"تعداد نفرات معرفی‌شده: {len(approved)} | شماره صورتجلسه کمیته: {minutes_no}",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/send-docs")
def send_docs(
    request_id: int,
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    """گام ۱۰: تجمیع مجوز جذب + صورتجلسه کمیته + تاییدیه حراست و ارسال به منابع انسانی ستاد."""
    r = _get_request(db, request_id)
    if r.status not in (ReqStatus.SELECTION_IN_PROGRESS, ReqStatus.SECURITY_IN_PROGRESS):
        raise HTTPException(400, "ارسال مستندات در این مرحله مجاز نیست")

    pending_expert = [
        a for a in r.applicants
        if a.position.position_type == "EXPERT"
        and a.status in (ApplicantStatus.SECURITY_CLEARED,)
    ]
    if pending_expert:
        names = "، ".join(a.full_name for a in pending_expert)
        raise HTTPException(
            400,
            "برای مشاغل کارشناسی و بالاتر، تاییدیه گزینش همه متقاضیان الزامی است: " + names,
        )
    ready = [
        a for a in r.applicants
        if (a.position.position_type == "EXPERT" and a.status == ApplicantStatus.SELECTION_CLEARED)
        or (a.position.position_type == "WORKER" and a.status == ApplicantStatus.SECURITY_CLEARED)
    ]
    if not ready:
        raise HTTPException(400, "هیچ متقاضی واجد شرایطی برای ارسال مستندات وجود ندارد")

    prev_status = r.status
    r.status = ReqStatus.DOCS_SUBMITTED
    add_log(
        db, r, "گام ۱۰: تجمیع مجوز جذب، صورتجلسه کمیته و تاییدیه حراست و ارسال مکاتبه به منابع انسانی ستاد",
        prev_status, ReqStatus.DOCS_SUBMITTED, user,
        f"تعداد مستندات قابل ثبت: {len(ready)}",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/close")
def close_request(
    request_id: int,
    comment: str = "",
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    """بستن درخواست بدون نتیجه (مثلاً وقتی همه متقاضیان در حراست رد شده‌اند)."""
    r = _get_request(db, request_id)
    if r.status in (ReqStatus.FINALIZED, ReqStatus.CLOSED, ReqStatus.REJECTED_BY_GROUP, ReqStatus.REJECTED_BY_HQ):
        raise HTTPException(400, "این درخواست قبلاً بسته شده است")
    cleared = [
        a for a in r.applicants
        if a.status in (ApplicantStatus.SECURITY_CLEARED, ApplicantStatus.SELECTION_CLEARED)
    ]
    if cleared:
        raise HTTPException(400, "متقاضیان واجد شرایط موجود است؛ بستن درخواست مجاز نیست")
    prev = r.status
    r.status = ReqStatus.CLOSED
    add_log(db, r, "بستن درخواست بدون نتیجه", prev, ReqStatus.CLOSED, user, comment)
    db.commit()
    return request_detail(db, r, user)
