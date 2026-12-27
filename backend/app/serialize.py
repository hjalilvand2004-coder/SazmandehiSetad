"""Serializers: turn ORM objects into API dicts, incl. per-role allowed actions."""
from datetime import datetime

from .models import Applicant, RecruitmentPermit, RecruitmentRequest, User
from .workflow import (
    APPLICANT_STATUS_LABELS,
    ApplicantStatus,
    CALL_TYPES,
    POSITION_TYPES,
    REQ_STATUS_LABELS,
    ReqStatus,
    ROLE_LABELS,
    Role,
    TERMINAL_STATUSES,
    TCG_ACTIVE_STATUSES,
    cap_max,
    decision_deadline,
    is_overdue,
    weighted_total,
)


def _iso(dt: datetime | None):
    return dt.isoformat() if dt else None


def position_dict(p) -> dict:
    return {
        "id": p.id,
        "org_title": p.org_title,
        "job_title": p.job_title,
        "position_type": p.position_type,
        "position_type_label": POSITION_TYPES.get(p.position_type, p.position_type),
        "count": p.count,
        "education": p.education,
        "field": p.field,
        "min_experience": p.min_experience,
        "age_range": p.age_range,
        "classification_code": p.classification_code,
        "notes": p.notes,
    }


def applicant_dict(a: Applicant, with_position: bool = True) -> dict:
    d = {
        "id": a.id,
        "full_name": a.full_name,
        "national_id": a.national_id,
        "phone": a.phone,
        "education": a.education,
        "field": a.field,
        "experience_years": a.experience_years,
        "status": a.status,
        "status_label": APPLICANT_STATUS_LABELS.get(a.status, a.status),
        "selected": a.selected,
        "written": a.written,
        "iq": a.iq,
        "personality": a.personality,
        "interview": a.interview,
        "total_score": a.total_score,
        "notes": a.notes,
        "created_at": _iso(a.created_at),
        "security_check": None,
        "selection_check": None,
        "hiring": None,
    }
    if a.security_check:
        d["security_check"] = {
            "result": a.security_check.result,
            "comment": a.security_check.comment,
            "checked_at": _iso(a.security_check.checked_at),
        }
    if a.selection_check:
        d["selection_check"] = {
            "result": a.selection_check.result,
            "comment": a.selection_check.comment,
            "checked_at": _iso(a.selection_check.checked_at),
        }
    if a.hiring:
        d["hiring"] = {
            "order_no": a.hiring.order_no,
            "start_date": a.hiring.start_date,
            "note": a.hiring.note,
            "issued_at": _iso(a.hiring.issued_at),
        }
    if with_position:
        d["position"] = {
            "id": a.position.id,
            "job_title": a.position.job_title,
            "org_title": a.position.org_title,
            "position_type": a.position.position_type,
            "position_type_label": POSITION_TYPES.get(a.position.position_type, ""),
        }
    return d


def request_summary(r: RecruitmentRequest, now: datetime | None = None) -> dict:
    now = now or datetime.utcnow()
    d = {
        "id": r.id,
        "request_no": r.request_no,
        "company_org": r.company_org,
        "subject": r.subject,
        "status": r.status,
        "status_label": REQ_STATUS_LABELS.get(r.status, r.status),
        "structure_size": r.structure_size,
        "separations_count": r.separations_count,
        "requested_sum": r.requested_sum,
        "positions_count": len(r.positions),
        "applicants_count": len(r.applicants),
        "created_at": _iso(r.created_at),
        "submitted_at": _iso(r.submitted_at),
        "permit_no": r.permit.permit_no if r.permit else None,
        "hired_count": sum(1 for a in r.applicants if a.status == ApplicantStatus.HIRED),
    }
    if r.submitted_at and r.status not in TERMINAL_STATUSES:
        deadline = decision_deadline(r.submitted_at)
        d["deadline"] = _iso(deadline)
        d["overdue"] = now > deadline
        d["days_left"] = round((deadline - now).total_seconds() / 86400, 1)
    else:
        d["deadline"] = None
        d["overdue"] = False
        d["days_left"] = None
    return d


def _allowed_actions(r: RecruitmentRequest, user: User, applicants: list[Applicant]) -> list[str]:
    role, status = user.role, r.status
    acts: list[str] = ["view"]
    if status in TERMINAL_STATUSES:
        return acts

    if role in (Role.COMPANY, Role.ADMIN):
        if status == ReqStatus.DRAFT:
            acts += ["create_edit", "submit"]
        elif status == ReqStatus.PERMITTED:
            acts += ["start_tcg"]
        elif status == ReqStatus.COMMITTEE_FINAL:
            acts += ["introduce_security"]
        elif status == ReqStatus.SELECTION_IN_PROGRESS:
            acts += ["send_docs"]
        elif status == ReqStatus.SECURITY_IN_PROGRESS:
            # اگر همه رد شده باشند امکان بستن درخواست وجود دارد
            decided = [a for a in applicants if a.status in (
                ApplicantStatus.SECURITY_REJECTED, ApplicantStatus.SECURITY_CLEARED)]
            if decided and not any(
                a.status in (ApplicantStatus.SECURITY_CLEARED,) for a in applicants
            ):
                acts += ["close"]
    if role in (Role.GROUP, Role.ADMIN):
        if status == ReqStatus.SUBMITTED:
            acts += ["committee_review"]
        elif status == ReqStatus.TCG_RESULTS:
            acts += ["final_committee"]
    if role in (Role.HQ_HR, Role.ADMIN):
        if status == ReqStatus.HQ_REVIEW:
            acts += ["permit", "hq_reject"]
        elif status == ReqStatus.DOCS_SUBMITTED:
            acts += ["finalize"]
    if role in (Role.TCG, Role.ADMIN):
        if status == ReqStatus.TCG_IN_PROGRESS:
            acts += ["add_applicants", "edit_scores", "call", "submit_results"]
        elif status in TCG_ACTIVE_STATUSES:
            acts += ["edit_scores"]
    if role in (Role.SECURITY, Role.ADMIN) and status == ReqStatus.SECURITY_IN_PROGRESS:
        acts += ["security_check"]
    if role in (Role.SELECTION, Role.ADMIN) and status == ReqStatus.SELECTION_IN_PROGRESS:
        acts += ["selection_check"]
    return acts


def request_detail(db, r: RecruitmentRequest, user: User, now: datetime | None = None) -> dict:
    now = now or datetime.utcnow()
    applicants = sorted(r.applicants, key=lambda a: (a.total_score or -1), reverse=True)
    permit = r.permit
    approved_by_position = {}
    if permit:
        for item in permit.items:
            approved_by_position[item.position_item_id] = item.approved_count

    cap = cap_max(r.structure_size)
    d = request_summary(r, now)
    d.update(
        {
            "description": r.description,
            "separations_detail": r.separations_detail,
            "cap_max": cap,
            "within_cap": r.requested_sum <= cap,
            "positions": [position_dict(p) for p in r.positions],
            "tcg": None,
            "permit": None,
            "committee_sessions": [
                {
                    "id": s.id,
                    "stage": s.stage,
                    "meeting_date": s.meeting_date,
                    "hq_representative_name": s.hq_representative_name,
                    "hq_representative_present": s.hq_representative_present,
                    "counts_match_confirmed": s.counts_match_confirmed,
                    "mismatch_justification": s.mismatch_justification,
                    "structure_size": s.structure_size,
                    "requested_sum": s.requested_sum,
                    "cap_max": s.cap_max,
                    "decision": s.decision,
                    "comment": s.comment,
                    "minutes_no": s.minutes_no,
                    "minutes_date": s.minutes_date,
                    "delay_reason": s.delay_reason,
                    "created_at": _iso(s.created_at),
                }
                for s in r.committee_sessions
            ],
            "applicants": [applicant_dict(a) for a in applicants],
            "logs": [
                {
                    "id": lg.id,
                    "action": lg.action,
                    "from_status": REQ_STATUS_LABELS.get(lg.from_status, lg.from_status),
                    "to_status": REQ_STATUS_LABELS.get(lg.to_status, lg.to_status),
                    "actor_role": ROLE_LABELS.get(lg.actor_role, lg.actor_role),
                    "actor_name": lg.actor_name,
                    "comment": lg.comment,
                    "created_at": _iso(lg.created_at),
                }
                for lg in r.logs
            ],
            "allowed_actions": _allowed_actions(r, user, applicants),
        }
    )
    if r.tcg:
        d["tcg"] = {
            "contract_no": r.tcg.contract_no,
            "call_type": r.tcg.call_type,
            "call_type_label": CALL_TYPES.get(r.tcg.call_type, ""),
            "call_date": r.tcg.call_date,
            "call_channels": r.tcg.call_channels,
            "started_at": _iso(r.tcg.started_at),
            "results_submitted_at": _iso(r.tcg.results_submitted_at),
        }
    if permit:
        d["permit"] = {
            "permit_no": permit.permit_no,
            "issue_date": permit.issue_date,
            "comment": permit.comment,
            "created_at": _iso(permit.created_at),
            "items": [
                {
                    "position_item_id": it.position_item_id,
                    "approved_count": it.approved_count,
                }
                for it in permit.items
            ],
        }
    return d


def permit_dict(p: RecruitmentPermit) -> dict:
    return {
        "id": p.id,
        "request_id": p.request_id,
        "permit_no": p.permit_no,
        "issue_date": p.issue_date,
        "comment": p.comment,
        "created_at": _iso(p.created_at),
        "items": [
            {"position_item_id": it.position_item_id, "approved_count": it.approved_count}
            for it in p.items
        ],
    }


def compute_total(a: Applicant) -> float | None:
    t = weighted_total(a.written, a.iq, a.personality, a.interview)
    return t


def add_log(db, r: RecruitmentRequest, action: str, from_s: str, to_s: str, user: User, comment: str = ""):
    from .models import WorkflowLog

    db.add(
        WorkflowLog(
            request_id=r.id,
            action=action,
            from_status=from_s,
            to_status=to_s,
            actor_role=user.role,
            actor_name=user.full_name,
            comment=comment,
        )
    )
