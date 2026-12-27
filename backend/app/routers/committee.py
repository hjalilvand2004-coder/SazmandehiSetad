"""Group / holding committee endpoints (gams 2 and 6 of the circular)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import Applicant, CommitteeSession, RecruitmentRequest, User
from ..serialize import add_log, request_detail
from ..schemas import CommitteeReviewIn, FinalCommitteeIn
from ..workflow import (
    ApplicantStatus,
    ReqStatus,
    Role,
    cap_max,
    decision_deadline,
    is_overdue,
)

router = APIRouter(prefix="/requests", tags=["committee"])


def _get_request(db: Session, request_id: int) -> RecruitmentRequest:
    r = db.get(RecruitmentRequest, request_id)
    if r is None:
        raise HTTPException(404, "درخواست یافت نشد")
    return r


@router.post("/{request_id}/committee-review")
def committee_review(
    request_id: int,
    body: CommitteeReviewIn,
    user: User = Depends(require_roles(Role.GROUP)),
    db: Session = Depends(get_db),
):
    """گام ۲: برگزاری کمیته جذب با حضور نماینده ستاد، تطبیق تعداد و سقف ۷۰٪."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.SUBMITTED:
        raise HTTPException(400, "این درخواست در مرحله بررسی کمیته جذب نیست")

    # قاعده: برگزاری کمیته بدون حضور نماینده ستاد ممنوع است
    if not body.hq_representative_present:
        raise HTTPException(
            400, "برگزاری کمیته جذب بدون حضور نماینده ستاد مجاز نیست (الزام بخشنامه)"
        )
    if body.decision not in ("APPROVED", "REJECTED"):
        raise HTTPException(400, "تصمیم باید APPROVED یا REJECTED باشد")

    # قاعده: مهلت حداکثر یک‌هفته‌ای تعیین تکلیف هلدینگ
    delay_reason = body.delay_reason.strip()
    if is_overdue(r.submitted_at, datetime.utcnow()) and not delay_reason:
        raise HTTPException(
            400,
            "مهلت یک‌هفته‌ای تعیین تکلیف هلدینگ گذشته است؛ ثبت دلیل تأخیر الزامی است",
        )

    # قاعده: سقف جایگزینی حداکثر ۷۰٪ ساختار مصوب حوزه‌های ستادی
    cap = cap_max(r.structure_size)
    if body.decision == "APPROVED":
        if r.requested_sum > cap:
            raise HTTPException(
                400,
                f"سقف جایگزینی رعایت نشده است: درخواست {r.requested_sum} نفر، حداکثر مجاز {cap} نفر (۷۰٪ ساختار مصوب {r.structure_size} نفر)",
            )
        if not body.counts_match_confirmed and not body.mismatch_justification.strip():
            raise HTTPException(
                400,
                "تطبیق تعداد درخواست جذب با نفرات قطع همکاری تأیید نشده؛ در صورت عدم تطابق، ثبت justification الزامی است",
            )

    session = CommitteeSession(
        request_id=r.id,
        stage=1,
        meeting_date=body.meeting_date,
        hq_representative_name=body.hq_representative_name,
        hq_representative_present=body.hq_representative_present,
        counts_match_confirmed=body.counts_match_confirmed,
        mismatch_justification=body.mismatch_justification,
        structure_size=r.structure_size,
        requested_sum=r.requested_sum,
        cap_max=cap,
        decision=body.decision,
        comment=body.comment,
        delay_reason=delay_reason,
        decided_by=user.id,
    )
    db.add(session)

    prev = r.status
    r.decided_at = datetime.utcnow()
    if body.decision == "APPROVED":
        r.status = ReqStatus.HQ_REVIEW
        add_log(
            db, r, "گام ۲: برگزاری کمیته جذب (با حضور نماینده ستاد)، تطبیق تعداد و تایید درخواست",
            prev, ReqStatus.HQ_REVIEW, user,
            f"جلسه: {body.meeting_date} | سقف مجاز: {cap} نفر | جمع درخواست: {r.requested_sum} نفر",
        )
    else:
        r.status = ReqStatus.REJECTED_BY_GROUP
        add_log(
            db, r, "گام ۲: رد درخواست در کمیته جذب گروه",
            prev, ReqStatus.REJECTED_BY_GROUP, user, body.comment,
        )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/final-committee")
def final_committee(
    request_id: int,
    body: FinalCommitteeIn,
    user: User = Depends(require_roles(Role.GROUP)),
    db: Session = Depends(get_db),
):
    """گام ۶: کمیته جذب بررسی صلاحیت حرفه‌ای و تایید نفرات برتر برای گزینش/حراست."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.TCG_RESULTS:
        raise HTTPException(400, "نتایج TCG هنوز اعلام نشده است")
    if not body.hq_representative_present:
        raise HTTPException(
            400, "برگزاری کمیته جذب بدون حضور نماینده ستاد مجاز نیست (الزام بخشنامه)"
        )
    if not r.tcg or not r.tcg.results_submitted_at:
        raise HTTPException(400, "فرآیند کارمندیابی TCG کامل نشده است")

    selected = [a for a in r.applicants if a.selected]
    if not selected:
        raise HTTPException(400, "هیچ متقاضی انتخاب‌شده‌ای توسط TCG وجود ندارد")
    valid_ids = {a.id for a in selected}
    invalid = [i for i in body.approved_ids if i not in valid_ids]
    if invalid:
        raise HTTPException(400, "فقط متقاضیان انتخاب‌شده توسط TCG قابل تایید هستند")
    if not body.approved_ids:
        raise HTTPException(400, "حداقل یک نفر باید تایید شود")

    seq = len(r.committee_sessions) + 1
    minutes_no = body.minutes_no.strip() or f"MJ-{r.request_no}-{seq:02d}"
    session = CommitteeSession(
        request_id=r.id,
        stage=2,
        meeting_date=body.meeting_date,
        hq_representative_name=body.hq_representative_name,
        hq_representative_present=True,
        decision="APPROVED",
        comment=body.comment,
        minutes_no=minutes_no,
        minutes_date=body.meeting_date,
        decided_by=user.id,
    )
    db.add(session)

    approved_set = set(body.approved_ids)
    for a in r.applicants:
        if a.id in approved_set:
            a.status = ApplicantStatus.COMMITTEE_APPROVED
        elif a.selected:
            a.status = ApplicantStatus.COMMITTEE_REJECTED

    prev = r.status
    r.status = ReqStatus.COMMITTEE_FINAL
    add_log(
        db, r, "گام ۶: برگزاری کمیته جذب بررسی صلاحیت حرفه‌ای، تطبیق نهایی شرایط احراز و تایید نفرات برتر",
        prev, ReqStatus.COMMITTEE_FINAL, user,
        f"تعداد تاییدشده: {len(approved_set)} | شماره صورتجلسه: {minutes_no}",
    )
    db.commit()
    return request_detail(db, r, user)
