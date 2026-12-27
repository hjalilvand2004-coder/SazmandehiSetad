"""Role-aware dashboard: task lists, KPIs and deadline monitoring."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import RecruitmentRequest, User
from ..serialize import request_summary
from ..workflow import (
    DECISION_DEADLINE_DAYS,
    REQ_STATUS_LABELS,
    ApplicantStatus,
    ReqStatus,
    Role,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _is_overdue(r: RecruitmentRequest, now: datetime) -> bool:
    return (
        r.status == ReqStatus.SUBMITTED
        and r.submitted_at is not None
        and now > r.submitted_at.replace(microsecond=0) + timedelta(days=DECISION_DEADLINE_DAYS)
    )


def _pending_security(db, request_id: int) -> int:
    from ..models import Applicant

    return (
        db.query(Applicant)
        .filter(
            Applicant.request_id == request_id,
            Applicant.status == ApplicantStatus.COMMITTEE_APPROVED,
        )
        .count()
    )


def _pending_selection(db, request_id: int) -> int:
    from ..models import Applicant

    return (
        db.query(Applicant)
        .filter(
            Applicant.request_id == request_id,
            Applicant.status == ApplicantStatus.SECURITY_CLEARED,
        )
        .count()
    )


@router.get("")
def dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.utcnow()
    query = db.query(RecruitmentRequest).order_by(RecruitmentRequest.id.desc())
    if user.role == Role.COMPANY:
        query = query.filter(RecruitmentRequest.company_org == user.org_name)
    requests = query.all()

    status_counts: dict[str, int] = {}
    for r in requests:
        status_counts[r.status] = status_counts.get(r.status, 0) + 1

    tasks: list[dict] = []
    kpi: dict = {}

    def task(r, action: str):
        d = request_summary(r, now)
        d["action"] = action
        tasks.append(d)

    if user.role == Role.GROUP:
        for r in requests:
            if r.status == ReqStatus.SUBMITTED:
                task(r, "برگزاری کمیته جذب مرحله ۱ (بررسی درخواست)")
            elif r.status == ReqStatus.TCG_RESULTS:
                task(r, "برگزاری کمیته جذب مرحله ۲ (صلاحیت حرفه‌ای)")
        decided = [
            r for r in requests if r.submitted_at is not None and r.decided_at is not None
        ]
        if decided:
            durations = [(r.decided_at - r.submitted_at).total_seconds() / 86400 for r in decided]
            kpi["avg_decision_days"] = round(sum(durations) / len(durations), 1)
        kpi["overdue_count"] = sum(1 for r in requests if _is_overdue(r, now))

    elif user.role == Role.HQ_HR:
        for r in requests:
            if r.status == ReqStatus.HQ_REVIEW:
                task(r, "بررسی درخواست هلدینگ و صدور مجوز جذب")
            elif r.status == ReqStatus.DOCS_SUBMITTED:
                task(r, "بررسی نهایی مستندات و صدور قرار رسمی")

    elif user.role == Role.COMPANY:
        for r in requests:
            if r.status == ReqStatus.DRAFT:
                task(r, "تکمیل مکاتبه و ارسال به گروه")
            elif r.status == ReqStatus.PERMITTED:
                task(r, "ارسال اطلاعات متقاضیان و قرارداد به TCG")
            elif r.status == ReqStatus.COMMITTEE_FINAL:
                task(r, "معرفی نفرات تایید شده به حراست و گزینش")
            elif r.status == ReqStatus.SELECTION_IN_PROGRESS:
                task(r, "پیگیری گزینش و ارسال مستندات به منابع انسانی ستاد")

    elif user.role == Role.TCG:
        for r in requests:
            if r.status == ReqStatus.TCG_IN_PROGRESS:
                task(r, "اجرای فراخوان، آزمون‌ها و اعلام نفرات برتر")

    elif user.role == Role.SECURITY:
        for r in requests:
            if r.status == ReqStatus.SECURITY_IN_PROGRESS:
                pending = _pending_security(db, r.id)
                if pending:
                    task(r, f"سنجش صلاحیت حراستی ({pending} نفر در انتظار)")

    elif user.role == Role.SELECTION:
        for r in requests:
            if r.status == ReqStatus.SELECTION_IN_PROGRESS:
                pending = _pending_selection(db, r.id)
                if pending:
                    task(r, f"سنجش صلاحیت گزینشی ({pending} نفر در انتظار)")

    overdue = [request_summary(r, now) for r in requests if _is_overdue(r, now)]

    kpi["total_requests"] = len(requests)
    kpi["hired_total"] = sum(
        1 for r in requests for a in r.applicants if a.status == ApplicantStatus.HIRED
    )
    return {
        "status_counts": [
            {"status": s, "label": REQ_STATUS_LABELS.get(s, s), "count": c}
            for s, c in status_counts.items()
        ],
        "tasks": tasks,
        "overdue": overdue,
        "kpi": kpi,
    }
