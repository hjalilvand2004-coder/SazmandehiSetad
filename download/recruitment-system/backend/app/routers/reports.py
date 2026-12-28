"""گزارش‌های مدیریتی و تحلیلی — ۶ گزارش الزامی سند نیازمندی‌ها (بخش ۷).

هر گزارش با پوشه استاندارد برمی‌گردد: تعریف شاخص، بازه زمانی، فیلترهای اعمال‌شده،
زمان آخرین به‌روزرسانی و داده. محتوای هر گزارش مطابق سطح دسترسی نقش فیلتر می‌شود:
- COMPANY: فقط داده شرکت خود
- GROUP / HQ_HR / ADMIN: کل هلدینگ و زیرمجموعه‌ها
- TCG / SECURITY / SELECTION: فقط گزارش‌های غیرمحرمانه (قیف جذب، پرونده‌های در انتظار)
"""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..database import get_db
from ..models import Applicant, RahkaranExchange, RecruitmentRequest, User
from ..workflow import (
    DECISION_DEADLINE_DAYS,
    REQ_STATUS_LABELS,
    ApplicantStatus,
    ReqStatus,
    Role,
    TERMINAL_STATUSES,
)

router = APIRouter(prefix="/reports", tags=["reports"])

FULL_ACCESS = (Role.COMPANY, Role.GROUP, Role.HQ_HR, Role.ADMIN)
LIMITED_ACCESS = {
    Role.TCG: ("funnel", "pending_checks"),
    Role.SECURITY: ("pending_checks", "funnel"),
    Role.SELECTION: ("pending_checks", "funnel"),
}

PIPELINE = [
    ReqStatus.DRAFT,
    ReqStatus.SUBMITTED,
    ReqStatus.HQ_REVIEW,
    ReqStatus.PERMITTED,
    ReqStatus.TCG_IN_PROGRESS,
    ReqStatus.TCG_RESULTS,
    ReqStatus.COMMITTEE_FINAL,
    ReqStatus.SECURITY_IN_PROGRESS,
    ReqStatus.SELECTION_IN_PROGRESS,
    ReqStatus.DOCS_SUBMITTED,
    ReqStatus.FINALIZED,
]

APPLICANT_FUNNEL = [
    (ApplicantStatus.REGISTERED, "ثبت‌نام در فراخوان"),
    (ApplicantStatus.SELECTED, "انتخاب نفر برتر توسط TCG"),
    (ApplicantStatus.COMMITTEE_APPROVED, "تأیید کمیته حرفه‌ای"),
    (ApplicantStatus.SECURITY_CLEARED, "تأیید حراست"),
    (ApplicantStatus.SELECTION_CLEARED, "تأیید گزینش"),
    (ApplicantStatus.HIRED, "قرار رسمی / آغاز به کار"),
]

EXCHANGE_KINDS = {"FINAL_REGISTER": "ثبت نهایی متقاضی", "INQUIRY": "استعلام وضعیت", "VERIFY": "تطبیق داده"}

REPORT_DEFS = {
    "stage_dwell": {
        "title": "توقف پرونده‌ها به تفکیک مرحله، شرکت و هلدینگ",
        "definition": (
            "تعداد پرونده‌هایی که هم‌اکنون در هر مرحله متوقف مانده‌اند و میانگین/حداکثر مدت توقف "
            "(روز تقویمی) بر اساس تاریخچه گردش کار؛ پرونده در مرحله‌ای محسوب می‌شود که آخرین رخداد ثبت‌شده به آن برسد."
        ),
    },
    "decision_deadline": {
        "title": "تعیین‌تکلیف هلدینگ در مهلت مصوب (با تفکیک عودت)",
        "definition": (
            f"درصد درخواست‌هایی که پس از ارسال به هلدینگ، حداکثر ظرف {DECISION_DEADLINE_DAYS} روز تقویمی تعیین‌تکلیف "
            "شدند (تأیید یا رد)؛ عودت برای اصلاح به‌صورت درخواست‌هایی که مجدداً به شرکت بازگشته و بار دیگر ارسال شده‌اند شمارش می‌شود."
        ),
    },
    "capacity": {
        "title": "ظرفیت مجاز، مصرف‌شده و باقی‌مانده به تفکیک ردیف شغلی",
        "definition": (
            "به تفکیک هر ردیف شغلیِ درخواست‌ها: تعداد درخواستی شرکت، ظرفیت تأییدشده در مجوز جذب، "
            "نفرات به‌کارگیری‌شده قطعی (قرار رسمی صادرشده) و ظرفیت باقی‌مانده قابل استفاده."
        ),
    },
    "funnel": {
        "title": "قیف جذب از ثبت‌نام تا مجوز آغاز به کار",
        "definition": (
            "تعداد متقاضیان در هر پله قیف بر اساس وضعیت فعلی هر فرد (ثبت‌نام، انتخاب برتر، تأیید کمیته، تأیید حراست، "
            "تأیید گزینش، قرار رسمی) به‌همراه شاخه‌های رد‌شده؛ هر فرد فقط در یک پله شمرده می‌شود."
        ),
    },
    "pending_checks": {
        "title": "پرونده‌های منتظر حراست و گزینش (بدون جزئیات محرمانه)",
        "definition": (
            "تعداد متقاضیانی که در صف بررسی حراست یا گزینش هستند؛ فقط شمارش تجمیعی ارائه می‌شود و هیچ "
            "یادداشت، نتیجه داخلی یا اطلاعات شخصی افشا نمی‌گردد."
        ),
    },
    "integrations": {
        "title": "مغایرت‌های ثبتی و تبادل‌های ناموفق با راهکاران",
        "definition": (
            "کنترل‌های مغایرت‌یابی سامانه (استخدام بدون استعلام کامل، تجاوز از ظرفیت مجوز، مجوز بدون سفارش کارمندیابی، "
            "ثبت نهایی بدون تبادل موفق) به‌همراه فهرست تراکنش‌های ناموفق با سامانه منابع انسانی مقصد."
        ),
    },
}


def _scope_requests(db: Session, user: User, org: str | None):
    query = db.query(RecruitmentRequest)
    if user.role == Role.COMPANY:
        query = query.filter(RecruitmentRequest.company_org == user.org_name)
    elif org:
        query = query.filter(RecruitmentRequest.company_org == org)
    return query.all()


def _period_filter(query, column, params):
    if params.get("from"):
        query = query.filter(column >= datetime.fromisoformat(params["from"]))
    if params.get("to"):
        query = query.filter(column <= datetime.fromisoformat(params["to"]) + timedelta(days=1))
    return query


def _envelope(rid: str, data, params: dict, extra: dict | None = None) -> dict:
    cleaned = {k: v for k, v in params.items() if v not in (None, "", "ALL")}
    period_label = "کل بازه زمانی"
    if params.get("from") or params.get("to"):
        period_label = f"از {params.get('from') or 'ابتدا'} تا {params.get('to') or 'امروز'}"
    env = {
        "id": rid,
        "title": REPORT_DEFS[rid]["title"],
        "definition": REPORT_DEFS[rid]["definition"],
        "period": {"from": params.get("from"), "to": params.get("to"), "label": period_label},
        "filters_applied": cleaned or {"محدوده": "مطابق سطح دسترسی نقش کاربر"},
        "generated_at": datetime.utcnow().isoformat(timespec="seconds"),
        "data_source": "زنده از پایگاه داده سامانه",
        "access_note": "محتوا مطابق سطح دسترسی نقش شما فیلتر شده است",
    }
    if extra:
        env.update(extra)
    env["data"] = data
    return env


def _check_access(user: User, rid: str) -> None:
    if user.role in FULL_ACCESS:
        return
    allowed = LIMITED_ACCESS.get(user.role)
    if allowed is None or rid not in allowed:
        raise HTTPException(403, "این گزارش برای نقش شما قابل دسترس نیست")


@router.get("")
def catalog(user: User = Depends(get_current_user)):
    """فهرست گزارش‌های قابل دسترس برای نقش کاربر جاری."""
    if user.role in FULL_ACCESS:
        ids = list(REPORT_DEFS.keys())
    else:
        ids = list(LIMITED_ACCESS.get(user.role, []))
    return [
        {"id": rid, "title": REPORT_DEFS[rid]["title"], "definition": REPORT_DEFS[rid]["definition"]}
        for rid in ids
    ]


def _apply_common_filters(db: Session, user: User, params: dict):
    requests = _scope_requests(db, user, params.get("org"))
    if params.get("holding"):
        from ..holdings import company_holding_map
        hmap = company_holding_map(db)
        orgs = [c for c, h in hmap.items() if h == params["holding"]]
        requests = [r for r in requests if r.company_org in orgs]
    if params.get("status"):
        requests = [r for r in requests if r.status == params["status"]]
    if params.get("from") or params.get("to"):
        lo = datetime.fromisoformat(params["from"]) if params.get("from") else datetime.min
        hi = datetime.fromisoformat(params["to"]) + timedelta(days=1) if params.get("to") else datetime.max
        requests = [r for r in requests if lo <= (r.submitted_at or r.created_at) <= hi]
    if params.get("position_type"):
        ptype = params["position_type"]
        requests = [r for r in requests if any(p.position_type == ptype for p in r.positions)]
    return requests


# ---------- گزارش ۱: توقف پرونده‌ها ----------
def _report_stage_dwell(db: Session, user: User, params: dict, now: datetime) -> dict:
    requests = _apply_common_filters(db, user, params)
    per_stage_open: dict[str, list[float]] = {}
    per_stage_hist: dict[str, list[float]] = {}
    per_company: dict[str, dict] = {}

    for r in requests:
        logs = sorted(r.logs, key=lambda l: l.id)
        segments = []
        for a, b in zip(logs[:-1], logs[1:]):
            stage = a.to_status or a.from_status
            if stage:
                segments.append((stage, b.created_at - a.created_at, False))
        if logs:
            last = logs[-1]
            if last.to_status and last.to_status not in TERMINAL_STATUSES:
                segments.append((last.to_status, now - last.created_at, True))
        company = per_company.setdefault(
            r.company_org, {"open_total": 0, "open_days": 0.0, "stages": {}, "requests": 0}
        )
        company["requests"] += 1
        for stage, delta, is_open in segments:
            days = round(delta.total_seconds() / 86400, 1)
            if is_open:
                per_stage_open.setdefault(stage, []).append(days)
                company["open_total"] += 1
                company["open_days"] += days
                company["stages"][stage] = company["stages"].get(stage, 0) + 1
            else:
                per_stage_hist.setdefault(stage, []).append(days)

    def agg(values):
        if not values:
            return {"avg": 0, "max": 0}
        return {"avg": round(sum(values) / len(values), 1), "max": round(max(values), 1)}

    stages = []
    for s in PIPELINE + [ReqStatus.CLOSED, ReqStatus.REJECTED_BY_GROUP, ReqStatus.REJECTED_BY_HQ]:
        open_list = per_stage_open.get(s, [])
        hist_list = per_stage_hist.get(s, [])
        stages.append({
            "status": s,
            "label": REQ_STATUS_LABELS.get(s, s),
            "open_count": len(open_list),
            "open_avg_days": round(sum(open_list) / len(open_list), 1) if open_list else 0,
            "hist_count": len(hist_list),
            "hist_avg_days": agg(hist_list)["avg"],
            "hist_max_days": agg(hist_list)["max"],
        })

    return {
        "stages": stages,
        "companies": [
            {
                "company": c,
                "requests": v["requests"],
                "open_total": v["open_total"],
                "open_avg_days": round(v["open_days"] / v["open_total"], 1) if v["open_total"] else 0,
                "stages": [
                    {"status": s, "label": REQ_STATUS_LABELS.get(s, s), "count": n}
                    for s, n in sorted(v["stages"].items(), key=lambda kv: -kv[1])
                ],
            }
            for c, v in sorted(per_company.items(), key=lambda kv: -kv[1]["open_total"])
        ],
        "total_requests": len(requests),
    }


# ---------- گزارش ۲: مهلت تعیین‌تکلیف هلدینگ ----------
def _report_decision_deadline(db: Session, user: User, params: dict, now: datetime) -> dict:
    requests = _apply_common_filters(db, user, params)
    decided = [r for r in requests if r.submitted_at and r.decided_at]
    on_time = [r for r in decided if (r.decided_at - r.submitted_at) <= timedelta(days=DECISION_DEADLINE_DAYS)]
    late = [r for r in decided if r not in on_time]

    # عودت: درخواست‌هایی که پس از ارسال، به پیش‌نویس بازگشته و بار دیگر ارسال شده‌اند
    resubmitted_ids = set()
    for r in requests:
        submit_logs = [l for l in r.logs if l.to_status == ReqStatus.SUBMITTED]
        if len(submit_logs) > 1:
            resubmitted_ids.add(r.id)

    rejected = [r for r in decided if r.status == ReqStatus.REJECTED_BY_GROUP]
    pending = [r for r in requests if r.status == ReqStatus.SUBMITTED and r.submitted_at]
    overdue = []
    for r in pending:
        days = (now - (r.submitted_at or now)).total_seconds() / 86400
        if days > DECISION_DEADLINE_DAYS:
            overdue.append({"request_no": r.request_no, "company": r.company_org, "subject": r.subject,
                            "days_over": round(days - DECISION_DEADLINE_DAYS, 1)})

    durations = sorted((r.decided_at - r.submitted_at).total_seconds() / 86400 for r in decided)
    median = durations[len(durations) // 2] if durations else 0
    return {
        "deadline_days": DECISION_DEADLINE_DAYS,
        "decided_total": len(decided),
        "on_time": len(on_time),
        "on_time_pct": round(len(on_time) * 100 / len(decided)) if decided else 0,
        "late": len(late),
        "late_pct": round(len(late) * 100 / len(decided)) if decided else 0,
        "rejected_total": len(rejected),
        "returned_total": len(resubmitted_ids),
        "pending_total": len(pending),
        "pending_overdue": overdue,
        "avg_days": round(sum(durations) / len(durations), 1) if durations else 0,
        "median_days": round(median, 1),
        "by_company": [
            {"company": c,
             "decided": sum(1 for r in decided if r.company_org == c),
             "on_time": sum(1 for r in on_time if r.company_org == c),
             "late": sum(1 for r in late if r.company_org == c),
             "pending": sum(1 for r in pending if r.company_org == c)}
            for c in sorted({r.company_org for r in requests})
        ],
    }


# ---------- گزارش ۳: ظرفیت ردیف‌های شغلی ----------
def _report_capacity(db: Session, user: User, params: dict) -> dict:
    requests = _apply_common_filters(db, user, params)
    rows = []
    for r in requests:
        permit = r.permit
        approved_map = {i.position_item_id: i.approved_count for i in permit.items} if permit else {}
        for p in r.positions:
            hired = sum(1 for a in r.applicants if a.position_item_id == p.id and a.status == ApplicantStatus.HIRED)
            approved = approved_map.get(p.id, 0)
            rows.append({
                "request_no": r.request_no,
                "company": r.company_org,
                "status": r.status,
                "status_label": REQ_STATUS_LABELS.get(r.status, r.status),
                "job_title": p.job_title,
                "position_type": p.position_type,
                "requested": p.count,
                "approved": approved,
                "hired": hired,
                "remaining": max(approved - hired, 0),
                "utilization_pct": round(hired * 100 / approved) if approved else 0,
            })
    totals = {
        "requested": sum(x["requested"] for x in rows),
        "approved": sum(x["approved"] for x in rows),
        "hired": sum(x["hired"] for x in rows),
        "remaining": sum(x["remaining"] for x in rows),
    }
    return {"rows": rows, "totals": totals}


# ---------- گزارش ۴: قیف جذب ----------
def _report_funnel(db: Session, user: User, params: dict) -> dict:
    requests = _apply_common_filters(db, user, params)
    req_ids = [r.id for r in requests]
    if not req_ids:
        return {"steps": [], "rejected": [], "conversion_pct": 0, "total_registered": 0}
    query = db.query(Applicant).filter(Applicant.request_id.in_(req_ids))
    if params.get("from"):
        query = query.filter(Applicant.created_at >= datetime.fromisoformat(params["from"]))
    if params.get("to"):
        query = query.filter(Applicant.created_at <= datetime.fromisoformat(params["to"]) + timedelta(days=1))
    applicants = query.all()

    counts = {}
    for a in applicants:
        counts[a.status] = counts.get(a.status, 0) + 1
    steps, prev_count = [], 0
    for i, (status, label) in enumerate(APPLICANT_FUNNEL):
        c = counts.get(status, 0)
        steps.append({
            "status": status, "label": label, "count": c,
            "from_prev_pct": 100 if i == 0 else (round(c * 100 / prev_count) if prev_count else 0),
        })
        prev_count = c
    rejected = [
        {"label": lbl, "count": counts.get(st, 0)}
        for st, lbl in [
            (ApplicantStatus.COMMITTEE_REJECTED, "رد در کمیته حرفه‌ای"),
            (ApplicantStatus.SECURITY_REJECTED, "عدم تأیید حراستی"),
            (ApplicantStatus.SELECTION_REJECTED, "عدم تأیید گزینشی"),
        ]
    ]
    total_reg = counts.get(ApplicantStatus.REGISTERED, 0) or len(applicants)
    hired = counts.get(ApplicantStatus.HIRED, 0)
    return {
        "steps": steps,
        "rejected": rejected,
        "total_registered": total_reg,
        "total_applicants": len(applicants),
        "conversion_pct": round(hired * 100 / total_reg) if total_reg else 0,
        "by_company": [
            {"company": r.company_org, "applicants": sum(1 for a in applicants if a.request_id == r.id)}
            for r in requests
        ][:12],
    }


# ---------- گزارش ۵: منتظر حراست/گزینش ----------
def _report_pending_checks(db: Session, user: User, params: dict) -> dict:
    requests = _apply_common_filters(db, user, params)
    req_ids = [r.id for r in requests]
    awaiting_security = awaiting_selection = 0
    if req_ids:
        awaiting_security = (
            db.query(Applicant).filter(Applicant.request_id.in_(req_ids),
                                       Applicant.status == ApplicantStatus.COMMITTEE_APPROVED).count()
        )
        awaiting_selection = (
            db.query(Applicant).filter(Applicant.request_id.in_(req_ids),
                                       Applicant.status == ApplicantStatus.SECURITY_CLEARED).count()
        )
    sec_requests = [r for r in requests if r.status == ReqStatus.SECURITY_IN_PROGRESS]
    sel_requests = [r for r in requests if r.status == ReqStatus.SELECTION_IN_PROGRESS]
    return {
        "awaiting_security": awaiting_security,
        "awaiting_selection": awaiting_selection,
        "security_in_progress_requests": len(sec_requests),
        "selection_in_progress_requests": len(sel_requests),
        "by_company": [
            {"company": r.company_org,
             "awaiting_security": sum(
                 1 for a in r.applicants if a.status == ApplicantStatus.COMMITTEE_APPROVED),
             "awaiting_selection": sum(
                 1 for a in r.applicants if a.status == ApplicantStatus.SECURITY_CLEARED)}
            for r in requests
            if any(a.status in (ApplicantStatus.COMMITTEE_APPROVED, ApplicantStatus.SECURITY_CLEARED) for a in r.applicants)
        ],
        "confidentiality_note": "فقط شمارش تجمیعی ارائه می‌شود؛ یادداشت‌ها و نتایج داخلی حراست/گزینش افشا نمی‌گردد",
    }


# ---------- گزارش ۶: مغایرت‌ها و تبادل راهکاران ----------
def _report_integrations(db: Session, user: User, params: dict) -> dict:
    if user.role in (Role.TCG, Role.SECURITY, Role.SELECTION):
        raise HTTPException(403, "این گزارش برای نقش شما قابل دسترس نیست")
    requests = _apply_common_filters(db, user, params)
    req_ids = [r.id for r in requests]

    ex_query = db.query(RahkaranExchange)
    if req_ids:
        ex_query = ex_query.filter(RahkaranExchange.request_id.in_(req_ids))
    exchanges = ex_query.order_by(RahkaranExchange.updated_at.desc()).all()
    ex_counts = {"PENDING": 0, "SUCCESS": 0, "FAILED": 0}
    for e in exchanges:
        ex_counts[e.status] = ex_counts.get(e.status, 0) + 1

    failed_rows = []
    req_by_id = {r.id: r for r in requests}
    for e in exchanges:
        if e.status == "FAILED":
            r = req_by_id.get(e.request_id)
            failed_rows.append({
                "request_no": r.request_no if r else "",
                "kind": EXCHANGE_KINDS.get(e.kind, e.kind),
                "error_text": e.error_text,
                "attempts": e.attempts,
                "updated_at": e.updated_at.isoformat(timespec="seconds") if e.updated_at else "",
            })

    # کنترل‌های مغایرت‌یابی
    d_no_check, d_over_cap, d_permit_no_tcg, d_final_no_exchange = [], [], [], []
    for r in requests:
        for a in r.applicants:
            if a.status == ApplicantStatus.HIRED:
                sec = a.security_check.result == "CLEARED" if a.security_check else False
                sel = a.selection_check.result == "CLEARED" if a.selection_check else False
                if not (sec and sel):
                    d_no_check.append(r.request_no)
        if r.permit:
            approved_map = {i.position_item_id: i.approved_count for i in r.permit.items}
            for pid, cap in approved_map.items():
                hired = sum(1 for a in r.applicants if a.position_item_id == pid and a.status == ApplicantStatus.HIRED)
                if hired > cap:
                    d_over_cap.append(r.request_no)
        if r.permit and r.tcg is None:
            d_permit_no_tcg.append(r.request_no)
        if r.status == ReqStatus.FINALIZED:
            has_success = any(e.request_id == r.id and e.status == "SUCCESS" for e in exchanges)
            if not has_success:
                d_final_no_exchange.append(r.request_no)

    def dedup(lst):
        return sorted(set(lst))

    discrepancies = [
        {"code": "D-01", "label": "قرار رسمی بدون استعلام کامل صلاحیت",
         "description": "متقاضیانِ ثبت‌نهایی‌شده که تأیید حراست یا گزینش آن‌ها در سامانه ثبت نشده است",
         "count": len(d_no_check), "examples": dedup(d_no_check)[:5], "severity": "high"},
        {"code": "D-02", "label": "مصرف ظرفیت بیش از مجوز",
         "description": "ردیف‌های شغلی که تعداد به‌کارگیری قطعی از ظرفیت مجوز بیشتر شده است",
         "count": len(d_over_cap), "examples": dedup(d_over_cap)[:5], "severity": "high"},
        {"code": "D-03", "label": "مجوز جذب بدون سفارش کارمندیابی",
         "description": "درخواست‌هایی که مجوز دارند ولی قرارداد/سفارش TCG ثبت نشده است",
         "count": len(d_permit_no_tcg), "examples": dedup(d_permit_no_tcg)[:5], "severity": "medium"},
        {"code": "D-04", "label": "ثبت نهایی بدون تبادل موفق با راهکاران",
         "description": "پرونده‌های نهایی‌شده که شناسه ثبت موفق از سامانه مقصد دریافت نشده است",
         "count": len(d_final_no_exchange), "examples": dedup(d_final_no_exchange)[:5], "severity": "high"},
        {"code": "D-05", "label": "تراکنش‌های ناموفق نیازمند رسیدگی",
         "description": "تبادل‌هایی که باید پس از رفع مشکل مجدداً ارسال شوند (پس از استعلام وضعیت مقصد)",
         "count": ex_counts.get("FAILED", 0), "examples": [], "severity": "medium"},
    ]
    return {
        "exchange_summary": ex_counts,
        "exchange_total": len(exchanges),
        "failed_exchanges": failed_rows[:20],
        "discrepancies": discrepancies,
        "reference_note": "نتیجه هر استعلام مستقل ثبت می‌شود؛ «در انتظار پاسخ» به معنای «بدون مغایرت» نیست",
    }


_REPORT_IMPL = {
    "stage_dwell": lambda db, u, p, now: _report_stage_dwell(db, u, p, now),
    "decision_deadline": lambda db, u, p, now: _report_decision_deadline(db, u, p, now),
    "capacity": lambda db, u, p, now: _report_capacity(db, u, p),
    "funnel": lambda db, u, p, now: _report_funnel(db, u, p),
    "pending_checks": lambda db, u, p, now: _report_pending_checks(db, u, p),
    "integrations": lambda db, u, p, now: _report_integrations(db, u, p),
}


@router.get("/{rid}")
def run_report(
    rid: str,
    org: str | None = None,
    status: str | None = None,
    position_type: str | None = None,
    holding: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_access(user, rid)
    if rid not in REPORT_DEFS:
        raise HTTPException(404, "گزارش یافت نشد")
    params = {"org": org, "status": status, "position_type": position_type,
              "holding": holding, "from": from_date, "to": to_date}
    now = datetime.utcnow()
    return _envelope(rid, _REPORT_IMPL[rid](db, user, params, now), params)


# ==================================================================
# دریل‌دان گزارش‌ها — لایه‌های تفصیلی (حداقل ۳ لایه)
# لایه ۱: نمودار اصلی → لایه ۲: ریز تفکیک انتخاب کاربر → لایه ۳: پرونده/متقاضی
# ==================================================================

def _stage_days(r, now):
    logs = sorted(r.logs, key=lambda l: l.id)
    if not logs:
        return 0, None
    last = logs[-1]
    days = round((now - last.created_at).total_seconds() / 86400, 1)
    return days, last.created_at


def _drill_stage_dwell(db, user, params, value, now):
    requests = _apply_common_filters(db, user, params)
    if params["key"] == "stage":
        rows = []
        for r in requests:
            if r.status != value:
                continue
            days, started = _stage_days(r, now)
            rows.append({"request_no": r.request_no, "company": r.company_org, "subject": r.subject,
                         "stage": REQ_STATUS_LABELS.get(r.status, r.status), "days_in_stage": days,
                         "started_at": started.isoformat(timespec="seconds") if started else "",
                         "request_id": r.id})
        rows.sort(key=lambda x: -x["days_in_stage"])
        return ({"request_no": "شماره", "company": "شرکت", "subject": "موضوع", "stage": "مرحله",
                 "days_in_stage": "روزهای توقف", "started_at": "شروع مرحله"}, rows,
                f"پرونده‌های متوقف در مرحله «{REQ_STATUS_LABELS.get(value, value)}»")
    # key=company
    rows = []
    for r in requests:
        if r.company_org != value:
            continue
        days, started = _stage_days(r, now)
        if r.status in TERMINAL_STATUSES:
            continue
        rows.append({"stage": REQ_STATUS_LABELS.get(r.status, r.status), "request_no": r.request_no,
                     "subject": r.subject, "days_in_stage": days, "request_id": r.id})
    agg = {}
    for row in rows:
        agg[row["stage"]] = agg.get(row["stage"], 0) + 1
    rows = [{"stage": k, "open_count": v} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]
    return ({"stage": "مرحله", "open_count": "تعداد متوقف"}, rows, f"توزیع مراحل توقف شرکت «{value}»")


def _drill_decision_deadline(db, user, params, value, now):
    requests = _apply_common_filters(db, user, params)
    decided = [r for r in requests if r.submitted_at and r.decided_at]
    resubmitted_ids = {r.id for r in requests if len([l for l in r.logs if l.to_status == ReqStatus.SUBMITTED]) > 1}
    buckets = {
        "on_time": [r for r in decided if (r.decided_at - r.submitted_at) <= timedelta(days=DECISION_DEADLINE_DAYS)],
        "late": [r for r in decided if (r.decided_at - r.submitted_at) > timedelta(days=DECISION_DEADLINE_DAYS)],
        "rejected": [r for r in decided if r.status == ReqStatus.REJECTED_BY_GROUP],
        "returned": [r for r in requests if r.id in resubmitted_ids],
        "pending": [r for r in requests if r.status == ReqStatus.SUBMITTED and r.submitted_at],
    }
    rows = []
    for r in buckets.get(value, []):
        days = round((now - (r.submitted_at or now)).total_seconds() / 86400, 1)
        over = "بله" if (value == "pending" and days > DECISION_DEADLINE_DAYS) else ""
        rows.append({"request_no": r.request_no, "company": r.company_org, "subject": r.subject,
                     "submitted_at": r.submitted_at.isoformat(timespec="seconds") if r.submitted_at else "",
                     "decided_at": r.decided_at.isoformat(timespec="seconds") if r.decided_at else "—",
                     "days": round((r.decided_at - r.submitted_at).total_seconds() / 86400, 1) if r.decided_at else days,
                     "over": over, "request_id": r.id})
    labels = {"on_time": "تعیین‌تکلیف در مهلت", "late": "تعیین‌تکلیف خارج از مهلت", "rejected": "ردشده در کمیته",
              "returned": "عودت‌شده به شرکت", "pending": "در انتظار تعیین تکلیف"}
    cols = {"request_no": "شماره", "company": "شرکت", "subject": "موضوع", "submitted_at": "ارسال",
            "decided_at": "تعیین تکلیف", "days": "روز", "over": "خارج از مهلت"}
    return cols, rows, labels.get(value, value)


def _drill_capacity(db, user, params, value, now):
    requests = _apply_common_filters(db, user, params)
    rows = []
    for r in requests:
        permit = r.permit
        approved_map = {i.position_item_id: i.approved_count for i in permit.items} if permit else {}
        for p in r.positions:
            if p.job_title != value:
                continue
            hired = sum(1 for a in r.applicants if a.position_item_id == p.id and a.status == ApplicantStatus.HIRED)
            approved = approved_map.get(p.id, 0)
            rows.append({"request_no": r.request_no, "company": r.company_org, "requested": p.count,
                         "approved": approved, "hired": hired, "remaining": max(approved - hired, 0),
                         "utilization_pct": round(hired * 100 / approved) if approved else 0,
                         "status_label": REQ_STATUS_LABELS.get(r.status, r.status), "request_id": r.id})
    cols = {"request_no": "شماره", "company": "شرکت", "requested": "درخواستی", "approved": "مجاز",
            "hired": "مصرف‌شده", "remaining": "باقی‌مانده", "utilization_pct": "مصرف٪", "status_label": "وضعیت"}
    return cols, rows, f"ردیف شغلی «{value}» به تفکیک درخواست‌ها"


def _drill_funnel(db, user, params, value, now):
    requests = _apply_common_filters(db, user, params)
    req_ids = [r.id for r in requests]
    if not req_ids:
        return {"company": "شرکت", "count": "تعداد"}, [], "متقاضیان"
    query = db.query(Applicant).filter(Applicant.request_id.in_(req_ids), Applicant.status == value)
    applicants = query.all()
    req_by_id = {r.id: r for r in requests}
    if user.role in (Role.TCG, Role.SECURITY, Role.SELECTION):
        # نقش‌های محدود: فقط شمارش تجمیعی به‌تفکیک شرکت، بدون داده شخصی
        agg = {}
        for a in applicants:
            r = req_by_id.get(a.request_id)
            if r:
                agg[r.company_org] = agg.get(r.company_org, 0) + 1
        rows = [{"company": k, "count": v} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]
        return {"company": "شرکت", "count": "تعداد متقاضی"}, rows, "تعداد متقاضیان به تفکیک شرکت"
    pos_by_id = {p.id: p for r in requests for p in r.positions}
    rows = []
    for a in applicants:
        r = req_by_id.get(a.request_id)
        pos = pos_by_id.get(a.position_item_id)
        rows.append({"full_name": a.full_name, "request_no": r.request_no if r else "", "company": r.company_org if r else "",
                     "position": pos.job_title if pos else "", "total_score": a.total_score or 0,
                     "days": round((now - a.created_at).total_seconds() / 86400, 1), "request_id": a.request_id})
    rows.sort(key=lambda x: -x["total_score"])
    cols = {"full_name": "نام متقاضی", "request_no": "درخواست", "company": "شرکت", "position": "ردیف شغلی",
            "total_score": "امتیاز کل", "days": "روز از ثبت‌نام"}
    return cols, rows, f"متقاضیان در پله «{value}» — مرتب بر اساس امتیاز"


def _drill_pending_checks(db, user, params, value, now):
    requests = _apply_common_filters(db, user, params)
    target = ApplicantStatus.COMMITTEE_APPROVED if value == "security" else ApplicantStatus.SECURITY_CLEARED
    rows = []
    for r in requests:
        n = sum(1 for a in r.applicants if a.status == target)
        if n:
            rows.append({"request_no": r.request_no, "company": r.company_org, "subject": r.subject,
                         "awaiting_count": n, "request_id": r.id})
    rows.sort(key=lambda x: -x["awaiting_count"])
    label = "صف بررسی حراست" if value == "security" else "صف بررسی گزینش"
    cols = {"request_no": "شماره پرونده", "company": "شرکت", "subject": "موضوع", "awaiting_count": "تعداد در صف"}
    return cols, rows, f"{label} — شمارش به تفکیک پرونده (بدون جزئیات محرمانه)"


def _drill_integrations(db, user, params, value, now):
    if user.role in (Role.TCG, Role.SECURITY, Role.SELECTION):
        raise HTTPException(403, "این گزارش برای نقش شما قابل دسترس نیست")
    requests = _apply_common_filters(db, user, params)
    req_by_id = {r.id: r for r in requests}
    req_ids = [r.id for r in requests]
    ex_query = db.query(RahkaranExchange)
    if req_ids:
        ex_query = ex_query.filter(RahkaranExchange.request_id.in_(req_ids))
    exchanges = ex_query.order_by(RahkaranExchange.updated_at.desc()).all()

    rows = []
    if value == "D-05":
        for e in exchanges:
            if e.status == "FAILED":
                r = req_by_id.get(e.request_id)
                rows.append({"request_no": r.request_no if r else "", "company": r.company_org if r else "",
                             "kind": EXCHANGE_KINDS.get(e.kind, e.kind), "error_text": e.error_text,
                             "attempts": e.attempts,
                             "updated_at": e.updated_at.isoformat(timespec="seconds") if e.updated_at else "",
                             "request_id": e.request_id})
        cols = {"request_no": "شماره", "company": "شرکت", "kind": "نوع تراکنش", "error_text": "خطا",
                "attempts": "تلاش‌ها", "updated_at": "آخرین تلاش"}
        return cols, rows, "تراکنش‌های ناموفق با راهکاران"
    # سایر کنترل‌ها: پرونده‌های دارای مغایرت
    target_ids = set()
    for r in requests:
        if value == "D-01":
            for a in r.applicants:
                if a.status == ApplicantStatus.HIRED:
                    sec = a.security_check and a.security_check.result == "CLEARED"
                    sel = a.selection_check and a.selection_check.result == "CLEARED"
                    if not (sec and sel):
                        target_ids.add(r.id)
        elif value == "D-02" and r.permit:
            approved_map = {i.position_item_id: i.approved_count for i in r.permit.items}
            for pid, cap in approved_map.items():
                hired = sum(1 for a in r.applicants if a.position_item_id == pid and a.status == ApplicantStatus.HIRED)
                if hired > cap:
                    target_ids.add(r.id)
        elif value == "D-03" and r.permit and r.tcg is None:
            target_ids.add(r.id)
        elif value == "D-04" and r.status == ReqStatus.FINALIZED:
            if not any(e.request_id == r.id and e.status == "SUCCESS" for e in exchanges):
                target_ids.add(r.id)
    for rid_ in sorted(target_ids):
        r = req_by_id.get(rid_)
        if r:
            rows.append({"request_no": r.request_no, "company": r.company_org, "subject": r.subject,
                         "status_label": REQ_STATUS_LABELS.get(r.status, r.status), "request_id": r.id})
    cols = {"request_no": "شماره", "company": "شرکت", "subject": "موضوع", "status_label": "وضعیت"}
    return cols, rows, f"پرونده‌های دارای مغایرت {value}"


DRILL_IMPL = {
    "stage_dwell": _drill_stage_dwell,
    "decision_deadline": _drill_decision_deadline,
    "capacity": _drill_capacity,
    "funnel": _drill_funnel,
    "pending_checks": _drill_pending_checks,
    "integrations": _drill_integrations,
}


@router.get("/{rid}/drill")
def drill_report(
    rid: str,
    key: str = "",
    value: str = "",
    org: str | None = None,
    position_type: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_access(user, rid)
    if rid not in DRILL_IMPL:
        raise HTTPException(404, "گزارش یافت نشد")
    params = {"org": org, "status": None, "position_type": position_type,
              "from": from_date, "to": to_date, "key": key}
    now = datetime.utcnow()
    cols, rows, title = DRILL_IMPL[rid](db, user, params, value, now)
    cleaned = {k: v for k, v in params.items() if v not in (None, "", "ALL")}
    return {
        "id": rid,
        "title": title,
        "columns": cols,
        "rows": rows,
        "generated_at": now.isoformat(timespec="seconds"),
        "filters_applied": cleaned or {"محدوده": "مطابق سطح دسترسی نقش کاربر"},
        "parent_title": REPORT_DEFS[rid]["title"],
    }
