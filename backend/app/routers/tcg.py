"""TCG endpoints (gam 4-5 of the circular): contract, call, applicants, scores, results."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import Applicant, PositionItem, RecruitmentRequest, TcgProcess, User
from ..serialize import add_log, applicant_dict, compute_total, request_detail
from ..schemas import ApplicantIn, ApplicantUpdateIn, CallIn, TcgStartIn
from ..workflow import (
    ApplicantStatus,
    CALL_TYPES,
    ReqStatus,
    Role,
    WORKER_MULTIPLIER_FOR_PERSONALITY_TEST,
)

router = APIRouter(prefix="/requests", tags=["tcg"])
applicants_router = APIRouter(prefix="/applicants", tags=["tcg"])


def _get_request(db: Session, request_id: int) -> RecruitmentRequest:
    r = db.get(RecruitmentRequest, request_id)
    if r is None:
        raise HTTPException(404, "درخواست یافت نشد")
    return r


@router.post("/{request_id}/tcg/start")
def start_tcg(
    request_id: int,
    body: TcgStartIn,
    user: User = Depends(require_roles(Role.COMPANY)),
    db: Session = Depends(get_db),
):
    """گام ۴: ارایه اطلاعات متقاضیان به TCG و انعقاد قرارداد — فقط با مجوز جذب."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.PERMITTED:
        raise HTTPException(400, "ارسال به TCG فقط پس از صدور مجوز جذب امکان‌پذیر است")
    if r.permit is None:
        raise HTTPException(400, "مجوز جذب منابع انسانی ستاد موجود نیست (فراخوان بدون مجوز ممنوع است)")
    if r.tcg is not None:
        raise HTTPException(400, "قرارداد TCG قبلاً ثبت شده است")
    if not body.contract_no.strip():
        raise HTTPException(400, "شماره قرارداد الزامی است")
    r.tcg = TcgProcess(request_id=r.id, contract_no=body.contract_no.strip())
    r.status = ReqStatus.TCG_IN_PROGRESS
    add_log(
        db, r, "گام ۴: انعقاد قرارداد با TCG و ارایه مجوز جذب جهت انجام گام‌های کارمندیابی",
        ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, user,
        f"شماره قرارداد: {body.contract_no} | شماره مجوز: {r.permit.permit_no}",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/tcg/call")
def register_call(
    request_id: int,
    body: CallIn,
    user: User = Depends(require_roles(Role.TCG)),
    db: Session = Depends(get_db),
):
    """گام ۵-۲: اجرای فراخوان محدود یا نامحدود — بدون وجود مجوز جذب ممنوع است."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.TCG_IN_PROGRESS:
        raise HTTPException(400, "فراخوان در این مرحله مجاز نیست")
    if r.permit is None:
        raise HTTPException(400, "اجرای فراخوان بدون وجود مجوز جذب ممنوع است (الزام بخشنامه)")
    if r.tcg is None:
        raise HTTPException(400, "قرارداد TCG ثبت نشده است")
    if body.call_type not in CALL_TYPES:
        raise HTTPException(400, "نوع فراخوان باید LIMITED یا UNLIMITED باشد")
    r.tcg.call_type = body.call_type
    r.tcg.call_date = body.call_date
    r.tcg.call_channels = body.call_channels
    add_log(
        db, r, "گام ۵: اجرای فراخوان (محدود/نامحدود) جهت جذب متقاضیان جدید",
        ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_IN_PROGRESS, user,
        f"{CALL_TYPES[body.call_type]} | تاریخ: {body.call_date} | کانال‌ها: {body.call_channels}",
    )
    db.commit()
    return request_detail(db, r, user)


@router.post("/{request_id}/applicants")
def add_applicants(
    request_id: int,
    items: list[ApplicantIn],
    user: User = Depends(require_roles(Role.TCG)),
    db: Session = Depends(get_db),
):
    """گام ۵-۱: شناسایی و استخراج لیست متقاضیان بر اساس شرایط احراز."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.TCG_IN_PROGRESS:
        raise HTTPException(400, "ثبت متقاضی فقط در مرحله کارمندیابی مجاز است")
    if r.permit is None or r.tcg is None:
        raise HTTPException(400, "ثبت متقاضی بدون مجوز جذب و قرارداد TCG ممنوع است")
    position_ids = {p.id for p in r.positions}
    created = []
    for item in items:
        if item.position_item_id not in position_ids:
            raise HTTPException(400, f"شغل با شناسه {item.position_item_id} متعلق به این درخواست نیست")
        a = Applicant(
            request_id=r.id,
            position_item_id=item.position_item_id,
            full_name=item.full_name.strip(),
            national_id=item.national_id.strip(),
            phone=item.phone,
            education=item.education,
            field=item.field,
            experience_years=item.experience_years,
            notes=item.notes,
            status=ApplicantStatus.REGISTERED,
        )
        db.add(a)
        created.append(a)
    add_log(
        db, r, "گام ۵: شناسایی و استخراج لیست متقاضیان بر اساس شرایط احراز",
        ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_IN_PROGRESS, user,
        f"ثبت {len(items)} متقاضی جدید",
    )
    db.commit()
    return [applicant_dict(a) for a in created]


@applicants_router.put("/{applicant_id}")
def update_applicant(
    applicant_id: int,
    body: ApplicantUpdateIn,
    user: User = Depends(require_roles(Role.TCG)),
    db: Session = Depends(get_db),
):
    """ثبت/ویرایش نمرات آزمون‌ها (کتبی، هوش، شخصیت، مصاحبه) و انتخاب نفرات برتر."""
    a = db.get(Applicant, applicant_id)
    if a is None:
        raise HTTPException(404, "متقاضی یافت نشد")
    r = _get_request(db, a.request_id)
    if user.role != Role.ADMIN and r.status not in (ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS):
        raise HTTPException(400, "ویرایش متقاضی در این مرحله مجاز نیست")

    for name in ("written", "iq", "personality", "interview"):
        val = getattr(body, name)
        if val is not None:
            if not (0 <= val <= 20):
                raise HTTPException(400, f"نمره {name} باید بین ۰ تا ۲۰ باشد")
            setattr(a, name, val)
    if body.selected is not None:
        if r.status != ReqStatus.TCG_IN_PROGRESS and body.selected:
            raise HTTPException(400, "انتخاب نفرات برتر فقط قبل از اعلام نتایج مجاز است")
        a.selected = body.selected
    if body.notes is not None:
        a.notes = body.notes
    a.total_score = compute_total(a)
    db.commit()
    return applicant_dict(a)


@router.post("/{request_id}/tcg/submit-results")
def submit_results(
    request_id: int,
    user: User = Depends(require_roles(Role.TCG)),
    db: Session = Depends(get_db),
):
    """گام ۵-۴: اعلام نتایج و انتخاب نفرات برتر به شرکت — با اعتبارسنجی قواعد آزمون."""
    r = _get_request(db, request_id)
    if r.status != ReqStatus.TCG_IN_PROGRESS:
        raise HTTPException(400, "نتایج قبلاً اعلام شده یا مرحله کارمندیابی خاتمه یافته است")
    if r.permit is None:
        raise HTTPException(400, "انجام فرآیند فراخوان و آزمون بدون وجود مجوز جذب ممنوع است")
    if r.tcg is None or not r.tcg.call_type:
        raise HTTPException(400, "ابتدا فراخوان باید ثبت شود")
    selected = [a for a in r.applicants if a.selected]
    if not selected:
        raise HTTPException(400, "حداقل یک نفر برتر باید انتخاب شود")

    for a in selected:
        if a.written is None or a.iq is None or a.interview is None:
            raise HTTPException(
                400,
                f"برای «{a.full_name}» ثبت نمرات آزمون کتبی، هوش و مصاحبه الزامی است",
            )

    # قاعده بخشنامه: مشاغل کارگری — معرفی حداقل ۳ برابر ظرفیت ⇒ اخذ تست شخصیت برای همه متقاضیان معرفی‌شده
    permit_counts = {it.position_item_id: it.approved_count for it in r.permit.items}
    introduced_by_position: dict[int, list[Applicant]] = {}
    for a in r.applicants:
        introduced_by_position.setdefault(a.position_item_id, []).append(a)
    for pos in r.positions:
        introduced = introduced_by_position.get(pos.id, [])
        allowed = permit_counts.get(pos.id, 0)
        if (
            pos.position_type == "WORKER"
            and allowed > 0
            and len(introduced) >= WORKER_MULTIPLIER_FOR_PERSONALITY_TEST * allowed
        ):
            missing = [a.full_name for a in introduced if a.personality is None]
            if missing:
                raise HTTPException(
                    400,
                    "برای شغل کارگری «"
                    + pos.job_title
                    + f"» چون حداقل {WORKER_MULTIPLIER_FOR_PERSONALITY_TEST} برابر ظرفیت مجوز متقاضی معرفی شده، اخذ تست شخصیت برای همه معرفی‌شدگان الزامی است؛ ناقص: "
                    + "، ".join(missing),
                )

    for a in selected:
        a.status = ApplicantStatus.SELECTED
    r.tcg.results_submitted_at = datetime.utcnow()
    prev = r.status
    r.status = ReqStatus.TCG_RESULTS
    add_log(
        db, r, "گام ۵: برگزاری آزمون‌های کتبی/هوش/شخصیت/مصاحبه تخصصی و انعکاس نتایج نفرات برتر به شرکت",
        prev, ReqStatus.TCG_RESULTS, user,
        f"تعداد انتخاب‌شدگان: {len(selected)} از {len(r.applicants)} متقاضی",
    )
    db.commit()
    return request_detail(db, r, user)
