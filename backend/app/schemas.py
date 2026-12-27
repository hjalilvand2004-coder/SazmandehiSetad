"""Pydantic request/response schemas (v2)."""
from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str
    password: str


class PositionIn(BaseModel):
    org_title: str = Field(..., description="عنوان سازمانی")
    job_title: str = Field(..., description="عنوان شغل")
    position_type: str = "EXPERT"  # EXPERT / WORKER
    count: int = Field(..., ge=1)
    education: str = ""
    field: str = ""
    min_experience: int = 0
    age_range: str = ""
    classification_code: str = ""
    notes: str = ""


class RequestIn(BaseModel):
    subject: str
    description: str = ""
    structure_size: int = Field(..., ge=1, description="ساختار مصوب حوزه ستادی")
    separations_count: int = Field(0, ge=0, description="تعداد نفرات قطع همکاری کرده")
    separations_detail: str = ""
    org_unit_id: int | None = Field(None, description="واحد سازمانی مبنای درخواست (تشکیلات)")
    org_unit_name: str = Field("", description="نام واحد سازمانی مبنای درخواست")
    positions: list[PositionIn] = Field(..., min_length=1)


class CommitteeReviewIn(BaseModel):
    """کمیته جذب مرحله ۱ (بررسی درخواست شرکت)."""

    meeting_date: str
    hq_representative_name: str
    hq_representative_present: bool
    counts_match_confirmed: bool
    mismatch_justification: str = ""
    decision: str  # APPROVED / REJECTED
    comment: str = ""
    delay_reason: str = ""


class PermitItemIn(BaseModel):
    position_item_id: int
    approved_count: int = Field(..., ge=0)


class PermitIn(BaseModel):
    permit_no: str
    issue_date: str = ""
    comment: str = ""
    items: list[PermitItemIn] = Field(..., min_length=1)


class RejectIn(BaseModel):
    comment: str = ""


class TcgStartIn(BaseModel):
    contract_no: str


class CallIn(BaseModel):
    call_type: str  # LIMITED / UNLIMITED
    call_date: str = ""
    call_channels: str = ""


class ApplicantIn(BaseModel):
    full_name: str
    national_id: str = ""
    phone: str = ""
    education: str = ""
    field: str = ""
    experience_years: int = 0
    position_item_id: int
    notes: str = ""


class ApplicantUpdateIn(BaseModel):
    written: float | None = None
    iq: float | None = None
    personality: float | None = None
    interview: float | None = None
    selected: bool | None = None
    notes: str | None = None


class FinalCommitteeIn(BaseModel):
    """کمیته جذب مرحله ۲ (صلاحیت حرفه‌ای نفرات برتر)."""

    meeting_date: str
    hq_representative_name: str
    hq_representative_present: bool
    approved_ids: list[int] = Field(..., description="شناسه متقاضیان تایید شده")
    minutes_no: str = ""
    comment: str = ""


class CheckIn(BaseModel):
    result: str  # CLEARED / REJECTED
    comment: str = ""


class HireIn(BaseModel):
    applicant_id: int
    order_no: str
    start_date: str = ""
    note: str = ""


class FinalizeIn(BaseModel):
    hires: list[HireIn] = Field(..., min_length=1)
