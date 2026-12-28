"""Domain constants and business rules of the recruitment circular.

Rules implemented here (per the circular):
- Replacement cap: requested headcount <= 70% of the approved structure of the staff unit.
- Holding (group committee) must decide within max 7 days of receiving the request.
- No recruitment call/test without a valid permit issued by HQ HR.
- For worker positions: if the company introduced >= 3x the permitted capacity,
  TCG must run a personality test for every introduced candidate.
- No security/selection assessment without the committee-approved list.
- Worker positions: employment may start concurrently with the selection process.
"""
import math
from datetime import datetime, timedelta


class Role:
    COMPANY = "COMPANY"      # شرکت
    GROUP = "GROUP"          # گروه / هلدینگ (کمیته جذب)
    HQ_HR = "HQ_HR"          # منابع انسانی ستاد
    TCG = "TCG"              # گروه مشاوران تدبیر
    SECURITY = "SECURITY"    # واحد حراست
    SELECTION = "SELECTION"  # واحد گزینش
    ADMIN = "ADMIN"          # مدیر سامانه


ROLE_LABELS = {
    Role.COMPANY: "شرکت",
    Role.GROUP: "گروه (کمیته جذب هلدینگ)",
    Role.HQ_HR: "منابع انسانی ستاد",
    Role.TCG: "مشاوران تدبیر (TCG)",
    Role.SECURITY: "واحد حراست",
    Role.SELECTION: "واحد گزینش",
    Role.ADMIN: "مدیر سامانه",
}


class ReqStatus:
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"                    # در انتظار کمیته جذب گروه (مرحله ۱)
    HQ_REVIEW = "HQ_REVIEW"                    # تایید گروه؛ در انتظار مجوز منابع انسانی ستاد
    PERMITTED = "PERMITTED"                    # مجوز صادر شد؛ در انتظار ارسال به TCG توسط شرکت
    TCG_IN_PROGRESS = "TCG_IN_PROGRESS"        # کارمندیابی در جریان
    TCG_RESULTS = "TCG_RESULTS"                # نتایج اعلام شد؛ در انتظار کمیته مرحله ۲ گروه
    COMMITTEE_FINAL = "COMMITTEE_FINAL"        # کمیته دوم تایید کرد؛ در انتظار معرفی به حراست توسط شرکت
    SECURITY_IN_PROGRESS = "SECURITY_IN_PROGRESS"
    SELECTION_IN_PROGRESS = "SELECTION_IN_PROGRESS"
    DOCS_SUBMITTED = "DOCS_SUBMITTED"          # مستندات به منابع انسانی ستاد ارسال شد
    FINALIZED = "FINALIZED"                    # ثبت نهایی و صدور قرار رسمی
    CLOSED = "CLOSED"                          # بسته بدون نتیجه
    REJECTED_BY_GROUP = "REJECTED_BY_GROUP"
    REJECTED_BY_HQ = "REJECTED_BY_HQ"


REQ_STATUS_LABELS = {
    ReqStatus.DRAFT: "پیش‌نویس (شرکت)",
    ReqStatus.SUBMITTED: "در انتظار کمیته جذب گروه",
    ReqStatus.HQ_REVIEW: "در انتظار مجوز منابع انسانی ستاد",
    ReqStatus.PERMITTED: "مجوز صادر شد (در انتظار ارسال به TCG)",
    ReqStatus.TCG_IN_PROGRESS: "کارمندیابی در جریان (TCG)",
    ReqStatus.TCG_RESULTS: "اعلام نتایج (در انتظار کمیته مرحله ۲)",
    ReqStatus.COMMITTEE_FINAL: "تایید کمیته (در انتظار معرفی به حراست)",
    ReqStatus.SECURITY_IN_PROGRESS: "در جریان بررسی صلاحیت حراستی",
    ReqStatus.SELECTION_IN_PROGRESS: "در جریان بررسی صلاحیت گزینشی",
    ReqStatus.DOCS_SUBMITTED: "مستندات ارسال شد (در انتظار ثبت نهایی)",
    ReqStatus.FINALIZED: "نهایی شد (صدور قرار رسمی)",
    ReqStatus.CLOSED: "بسته شده بدون نتیجه",
    ReqStatus.REJECTED_BY_GROUP: "رد شده در کمیته جذب گروه",
    ReqStatus.REJECTED_BY_HQ: "رد شده توسط منابع انسانی ستاد",
}

TERMINAL_STATUSES = {
    ReqStatus.FINALIZED,
    ReqStatus.CLOSED,
    ReqStatus.REJECTED_BY_GROUP,
    ReqStatus.REJECTED_BY_HQ,
}

# statuses in which TCG may register candidates / edit scores
TCG_ACTIVE_STATUSES = {ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS}


class ApplicantStatus:
    REGISTERED = "REGISTERED"
    SELECTED = "SELECTED"                    # انتخاب نفر برتر توسط TCG
    COMMITTEE_APPROVED = "COMMITTEE_APPROVED"  # تایید کمیته جذب مرحله ۲
    COMMITTEE_REJECTED = "COMMITTEE_REJECTED"
    SECURITY_CLEARED = "SECURITY_CLEARED"
    SECURITY_REJECTED = "SECURITY_REJECTED"
    SELECTION_CLEARED = "SELECTION_CLEARED"
    SELECTION_REJECTED = "SELECTION_REJECTED"
    HIRED = "HIRED"                          # ثبت نهایی و صدور قرار رسمی


APPLICANT_STATUS_LABELS = {
    ApplicantStatus.REGISTERED: "ثبت‌نام شده",
    ApplicantStatus.SELECTED: "انتخاب شده توسط TCG",
    ApplicantStatus.COMMITTEE_APPROVED: "تایید کمیته جذب",
    ApplicantStatus.COMMITTEE_REJECTED: "رد در کمیته جذب",
    ApplicantStatus.SECURITY_CLEARED: "تایید حراست",
    ApplicantStatus.SECURITY_REJECTED: "عدم تایید حراست",
    ApplicantStatus.SELECTION_CLEARED: "تایید گزینش",
    ApplicantStatus.SELECTION_REJECTED: "عدم تایید گزینش",
    ApplicantStatus.HIRED: "استخدام شده (قرار رسمی)",
}

POSITION_TYPES = {"EXPERT": "کارشناسی و بالاتر", "WORKER": "کارگری"}
CALL_TYPES = {"LIMITED": "فراخوان محدود", "UNLIMITED": "فراخوان نامحدود"}
CHECK_RESULTS = {"CLEARED": "تایید", "REJECTED": "عدم تایید"}

# ---- circular parameters ----
REPLACEMENT_CAP_RATIO = 0.70        # سقف جایگزینی ۷۰٪ ساختار مصوب
DECISION_DEADLINE_DAYS = 7          # مهلت یک‌هفته‌ای تعیین تکلیف هلدینگ
WORKER_MULTIPLIER_FOR_PERSONALITY_TEST = 3

# weighted total score (out of 20)
SCORE_WEIGHTS = {"written": 0.30, "iq": 0.25, "personality": 0.15, "interview": 0.30}


def cap_max(structure_size: int) -> int:
    """Maximum replacement headcount: floor(70% of approved structure)."""
    return int(math.floor(structure_size * REPLACEMENT_CAP_RATIO))


def decision_deadline(submitted_at: datetime) -> datetime:
    return submitted_at + timedelta(days=DECISION_DEADLINE_DAYS)


def is_overdue(submitted_at: datetime | None, now: datetime) -> bool:
    if submitted_at is None:
        return False
    return now > decision_deadline(submitted_at)


def weighted_total(written, iq, personality, interview):
    """Weighted total; None unless at least the core scores exist."""
    vals = {"written": written, "iq": iq, "personality": personality, "interview": interview}
    if vals["written"] is None or vals["iq"] is None or vals["interview"] is None:
        return None
    return round(sum((vals[k] or 0.0) * w for k, w in SCORE_WEIGHTS.items()), 2)
