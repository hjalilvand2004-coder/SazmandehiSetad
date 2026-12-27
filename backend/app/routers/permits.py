"""HQ HR endpoints (gams 3 and 11 of the circular): recruitment permit + final registration."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import (
    HiringRecord,
    PermitItem,
    RecruitmentPermit,
    RecruitmentRequest,
    User,
)
from ..serialize import add_log, request_detail
from ..schemas import FinalizeIn, PermitIn, RejectIn
from ..workflow import (
    ApplicantStatus,
    ReqStatus,
    Role,
)

router = APIRouter(prefix="/requests", tags=["permits"])


def _get_request(db: Session, request_id: int) -> RecruitmentRequest:
    r = db.get(RecruitmentRequest, request_id)
    if r is None:
        raise HTTPException(404, "درخواست یافت نشد")
    return r


@router.post("/{request_id}/permit")
def issue_permit(
    request_id: int,
    body: PermitIn,
    user: User = Depends(require_roles(Role.HQ_HR)),
    db: Session = Depends(get_db),
):
    """گام ۳: بررسی درخواست هلدینگ و صدور مجوز جذب (با تطبیق ورود/خروج نیروها)."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.HQ_REVIEW:
        raise HTTPException(400, "این درخواست در مرحله صدور مجوز جذب نیست")

    positions = {p.id: p for p in r.positions}
    for item in body.items:
        p = positions.get(item.position_item_id)
        if p is None:
            raise HTTPException(400, "پست سازمانی نامعتبر در اقلام مجوز")
        if item.approved_count > p.count:
            raise HTTPException(
                400,
                f"تعداد مجاز برای شغل «{p.job_title}» نمی‌تواند بیش از {p.count} نفر (تعداد درخواستی) باشد",
            )

    permit = RecruitmentPermit(
        request_id=r.id,
        permit_no=body.permit_no.strip(),
        issue_date=body.issue_date,
        comment=body.comment,
        issued_by=user.id,
    )
    for item in body.items:
        permit.items.append(PermitItem(position_item_id=item.position_item_id, approved_count=item.approved_count))
    db.add(permit)

    prev = r.status
    r.status = ReqStatus.PERMITTED
    total_approved = sum(i.approved_count for i in body.items)
    add_log(
        db, r, "گام ۳: بررسی صحت جایگزینی با سامانه‌های منابع انسانی و صدور مجوز جذب",
        prev, ReqStatus.PERMITTED, user,
        f"شماره مجوز: {body.permit_no} | جمع ظرفیت مجاز: {total_approved} نفر",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/hq-reject")
def hq_reject(
    request_id: int,
    body: RejectIn,
    user: User = Depends(require_roles(Role.HQ_HR)),
    db: Session = Depends(get_db),
):
    r = _get_request(db, request_id)
    if r.status != ReqStatus.HQ_REVIEW:
        raise HTTPException(400, "این درخواست در مرحله بررسی منابع انسانی ستاد نیست")
    prev = r.status
    r.status = ReqStatus.REJECTED_BY_HQ
    add_log(db, r, "گام ۳: عدم صدور مجوز جذب (رد توسط منابع انسانی ستاد)", prev, ReqStatus.REJECTED_BY_HQ, user, body.comment)
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/finalize")
def finalize(
    request_id: int,
    body: FinalizeIn,
    user: User = Depends(require_roles(Role.HQ_HR)),
    db: Session = Depends(get_db),
):
    """گام ۱۱: بررسی نهایی مستندات، ثبت در سامانه و صدور قرار رسمی (آغاز به کار)."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.DOCS_SUBMITTED:
        raise HTTPException(400, "مستندات شرکت هنوز ارسال نشده است")
    if r.permit is None:
        raise HTTPException(400, "مجوز جذب برای این درخواست وجود ندارد")
    session2 = next((s for s in r.committee_sessions if s.stage == 2), None)
    if session2 is None:
        raise HTTPException(400, "صورتجلسه کمیته جذب هلدینگ موجود نیست")

    applicants = {a.id: a for a in r.applicants}
    hired_any = False
    hired_workers_without_selection = 0
    for h in body.hires:
        a = applicants.get(h.applicant_id)
        if a is None:
            raise HTTPException(400, f"متقاضی با شناسه {h.applicant_id} در این درخواست وجود ندارد")
        # بدون تاییدیه حراست، ثبت نهایی ممنوع است
        if a.status != ApplicantStatus.SECURITY_CLEARED and a.status != ApplicantStatus.SELECTION_CLEARED:
            raise HTTPException(
                400,
                f"ثبت «{a.full_name}» بدون تاییدیه حراست مجاز نیست",
            )
        if a.position.position_type == "EXPERT" and a.status != ApplicantStatus.SELECTION_CLEARED:
            raise HTTPException(
                400,
                f"برای شغل کارشناسی «{a.position.job_title}»، ثبت «{a.full_name}» بدون تاییدیه گزینش مجاز نیست",
            )
        if a.status == ApplicantStatus.SECURITY_CLEARED and a.position.position_type == "WORKER":
            # استثنای بخشنامه: بکارگیری نیروی کارگری همزمان با فرآیند گزینش
            hired_workers_without_selection += 1

    for h in body.hires:
        a = applicants[h.applicant_id]
        note = h.note
        if a.position.position_type == "WORKER" and a.status == ApplicantStatus.SECURITY_CLEARED:
            exception_note = "استثنای بخشنامه: بکارگیری همزمان با فرآیند گزینش (مشاغل کارگری)"
            note = f"{note} | {exception_note}" if note else exception_note
        db.add(
            HiringRecord(
                request_id=r.id,
                applicant_id=a.id,
                order_no=h.order_no.strip(),
                start_date=h.start_date,
                note=note,
                issued_by=user.id,
            )
        )
        a.status = ApplicantStatus.HIRED
        hired_any = True

    prev = r.status
    r.status = ReqStatus.FINALIZED
    extra = ""
    if hired_workers_without_selection:
        extra = f" | {hired_workers_without_selection} نفر کارگری طبق استثنای بخشنامه همزمان با گزینش بکار گرفته شدند"
    add_log(
        db, r, "گام ۱۱: بررسی نهایی مستندات، ثبت مشخصات در سامانه و صدور قرار رسمی آغاز به کار",
        prev, ReqStatus.FINALIZED, user,
        f"تعداد قرارهای صادرشده: {len(body.hires)}{extra}",
    )
    db.commit()
    return request_detail(db, r, user)
