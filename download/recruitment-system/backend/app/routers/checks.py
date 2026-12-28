"""Security (حراست) and Selection (گزینش) check endpoints — gams 8-9 of the circular."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import Applicant, RecruitmentRequest, SecurityCheck, SelectionCheck, User
from ..serialize import add_log, applicant_dict
from ..schemas import CheckIn
from ..workflow import (
    ApplicantStatus,
    CHECK_RESULTS,
    ReqStatus,
    Role,
)

router = APIRouter(tags=["checks"])


def _get_request(db: Session, request_id: int) -> RecruitmentRequest:
    r = db.get(RecruitmentRequest, request_id)
    if r is None:
        raise HTTPException(404, "درخواست یافت نشد")
    return r


def _get_applicant(db: Session, applicant_id: int) -> Applicant:
    a = db.get(Applicant, applicant_id)
    if a is None:
        raise HTTPException(404, "متقاضی یافت نشد")
    return a


@router.post("/applicants/{applicant_id}/security-check")
def security_check(
    applicant_id: int,
    body: CheckIn,
    user: User = Depends(require_roles(Role.SECURITY)),
    db: Session = Depends(get_db),
):
    """گام ۸: سنجش صلاحیت حراستی — بدون وجود لیست تایید شده ممنوع است."""
    a = _get_applicant(db, applicant_id)
    r = _get_request(db, a.request_id)
    if a.status != ApplicantStatus.COMMITTEE_APPROVED:
        raise HTTPException(
            400,
            "انجام فرآیند سنجش صلاحیت بدون وجود لیست تایید شده کمیته جذب ممنوع است (الزام بخشنامه)",
        )
    if r.status != ReqStatus.SECURITY_IN_PROGRESS:
        raise HTTPException(400, "درخواست در مرحله بررسی حراستی نیست")
    if body.result not in CHECK_RESULTS:
        raise HTTPException(400, "نتیجه باید CLEARED یا REJECTED باشد")

    db.add(
        SecurityCheck(
            applicant_id=a.id,
            result=body.result,
            comment=body.comment,
            checked_by=user.id,
        )
    )
    a.status = (
        ApplicantStatus.SECURITY_CLEARED
        if body.result == "CLEARED"
        else ApplicantStatus.SECURITY_REJECTED
    )
    add_log(
        db, r, "گام ۸: بررسی و ارزیابی صلاحیت حراستی متقاضی",
        ReqStatus.SECURITY_IN_PROGRESS, ReqStatus.SECURITY_IN_PROGRESS, user,
        f"{a.full_name}: {CHECK_RESULTS[body.result]}" + (f" | {body.comment}" if body.comment else ""),
    )

    # وقتی همه متقاضیان کمیته‌ای درباره‌شان تصمیم حراستی گرفته شد، به مرحله گزینش برویم
    committee_set = [
        x for x in r.applicants
        if x.status in (
            ApplicantStatus.COMMITTEE_APPROVED,
            ApplicantStatus.SECURITY_CLEARED,
            ApplicantStatus.SECURITY_REJECTED,
            ApplicantStatus.SELECTION_CLEARED,
            ApplicantStatus.SELECTION_REJECTED,
            ApplicantStatus.HIRED,
        )
    ]
    all_security_decided = all(
        x.status in (
            ApplicantStatus.SECURITY_CLEARED,
            ApplicantStatus.SECURITY_REJECTED,
            ApplicantStatus.SELECTION_CLEARED,
            ApplicantStatus.SELECTION_REJECTED,
            ApplicantStatus.HIRED,
        )
        for x in committee_set
    )
    any_cleared = any(
        x.status in (ApplicantStatus.SECURITY_CLEARED, ApplicantStatus.SELECTION_CLEARED, ApplicantStatus.HIRED)
        for x in committee_set
    )
    if all_security_decided and any_cleared and r.status == ReqStatus.SECURITY_IN_PROGRESS:
        r.status = ReqStatus.SELECTION_IN_PROGRESS
        add_log(
            db, r, "تکمیل مرحله حراست و ارجاع به واحد گزینش",
            ReqStatus.SECURITY_IN_PROGRESS, ReqStatus.SELECTION_IN_PROGRESS, user,
            "همه متقاضیان تایید کمیته درباره‌شان تصمیم حراستی گرفته شد",
        )
    db.commit()
    return applicant_dict(a)


@router.post("/applicants/{applicant_id}/selection-check")
def selection_check(
    applicant_id: int,
    body: CheckIn,
    user: User = Depends(require_roles(Role.SELECTION)),
    db: Session = Depends(get_db),
):
    """گام ۹: سنجش صلاحیت گزینشی — بدون وجود لیست تایید شده ممنوع است."""
    a = _get_applicant(db, applicant_id)
    r = _get_request(db, a.request_id)
    if a.status != ApplicantStatus.SECURITY_CLEARED:
        raise HTTPException(
            400,
            "انجام فرآیند سنجش صلاحیت گزینشی بدون وجود لیست تایید شده حراستی ممنوع است (الزام بخشنامه)",
        )
    if r.status != ReqStatus.SELECTION_IN_PROGRESS:
        raise HTTPException(400, "درخواست در مرحله بررسی گزینشی نیست")
    if body.result not in CHECK_RESULTS:
        raise HTTPException(400, "نتیجه باید CLEARED یا REJECTED باشد")

    db.add(
        SelectionCheck(
            applicant_id=a.id,
            result=body.result,
            comment=body.comment,
            checked_by=user.id,
        )
    )
    a.status = (
        ApplicantStatus.SELECTION_CLEARED
        if body.result == "CLEARED"
        else ApplicantStatus.SELECTION_REJECTED
    )
    add_log(
        db, r, "گام ۹: بررسی و ارزیابی صلاحیت گزینشی متقاضی",
        ReqStatus.SELECTION_IN_PROGRESS, ReqStatus.SELECTION_IN_PROGRESS, user,
        f"{a.full_name}: {CHECK_RESULTS[body.result]}" + (f" | {body.comment}" if body.comment else ""),
    )
    db.commit()
    return applicant_dict(a)
