"""SQLAlchemy ORM models."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.utcnow()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    salt: Mapped[str] = mapped_column(String(64))
    full_name: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(32))
    org_name: Mapped[str] = mapped_column(String(128), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class RecruitmentRequest(Base):
    """درخواست جذب نیرو — main workflow entity (created by the company)."""

    __tablename__ = "recruitment_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_no: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    company_org: Mapped[str] = mapped_column(String(128))
    subject: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text, default="")
    structure_size: Mapped[int] = mapped_column(Integer)  # ساختار مصوب حوزه ستادی
    separations_count: Mapped[int] = mapped_column(Integer, default=0)  # نفرات قطع همکاری
    separations_detail: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # واحد سازمانی مبنای درخواست (بر اساس کمبود نیرو — بخش تشکیلات)
    org_unit_id: Mapped[int | None] = mapped_column(ForeignKey("org_units.id"), nullable=True)
    org_unit_name: Mapped[str] = mapped_column(String(128), default="")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # group decision

    positions: Mapped[list["PositionItem"]] = relationship(
        back_populates="request", cascade="all, delete-orphan"
    )
    permit: Mapped["RecruitmentPermit | None"] = relationship(
        back_populates="request", uselist=False, cascade="all, delete-orphan"
    )
    committee_sessions: Mapped[list["CommitteeSession"]] = relationship(
        back_populates="request", cascade="all, delete-orphan"
    )
    tcg: Mapped["TcgProcess | None"] = relationship(
        back_populates="request", uselist=False, cascade="all, delete-orphan"
    )
    applicants: Mapped[list["Applicant"]] = relationship(
        back_populates="request", cascade="all, delete-orphan"
    )
    logs: Mapped[list["WorkflowLog"]] = relationship(
        back_populates="request", cascade="all, delete-orphan", order_by="WorkflowLog.id"
    )

    @property
    def requested_sum(self) -> int:
        return sum(p.count for p in self.positions)


class PositionItem(Base):
    """عنوان سازمانی / شغل نیازمند جذب + شرایط احراز بر اساس طبقه‌بندی مشاغل."""

    __tablename__ = "position_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    org_title: Mapped[str] = mapped_column(String(128))
    job_title: Mapped[str] = mapped_column(String(128))
    position_type: Mapped[str] = mapped_column(String(16), default="EXPERT")  # EXPERT / WORKER
    count: Mapped[int] = mapped_column(Integer)
    education: Mapped[str] = mapped_column(String(128), default="")
    field: Mapped[str] = mapped_column(String(128), default="")
    min_experience: Mapped[int] = mapped_column(Integer, default=0)
    age_range: Mapped[str] = mapped_column(String(64), default="")
    classification_code: Mapped[str] = mapped_column(String(64), default="")
    notes: Mapped[str] = mapped_column(Text, default="")

    request: Mapped[RecruitmentRequest] = relationship(back_populates="positions")


class CommitteeSession(Base):
    """جلسه کمیته جذب (مرحله ۱: بررسی درخواست / مرحله ۲: صلاحیت حرفه‌ای)."""

    __tablename__ = "committee_sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    stage: Mapped[int] = mapped_column(Integer)  # 1 / 2
    meeting_date: Mapped[str] = mapped_column(String(32), default="")
    hq_representative_name: Mapped[str] = mapped_column(String(128), default="")
    hq_representative_present: Mapped[bool] = mapped_column(Boolean, default=False)
    counts_match_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    mismatch_justification: Mapped[str] = mapped_column(Text, default="")
    structure_size: Mapped[int] = mapped_column(Integer, default=0)
    requested_sum: Mapped[int] = mapped_column(Integer, default=0)
    cap_max: Mapped[int] = mapped_column(Integer, default=0)
    decision: Mapped[str] = mapped_column(String(16), default="")  # APPROVED / REJECTED
    comment: Mapped[str] = mapped_column(Text, default="")
    minutes_no: Mapped[str] = mapped_column(String(64), default="")  # شماره صورتجلسه
    minutes_date: Mapped[str] = mapped_column(String(32), default="")
    delay_reason: Mapped[str] = mapped_column(Text, default="")  # اگر از مهلت یک‌هفته گذشته باشد
    decided_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    request: Mapped[RecruitmentRequest] = relationship(back_populates="committee_sessions")


class RecruitmentPermit(Base):
    """مجوز جذب صادرشده توسط منابع انسانی ستاد."""

    __tablename__ = "recruitment_permits"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), unique=True)
    permit_no: Mapped[str] = mapped_column(String(64))
    issue_date: Mapped[str] = mapped_column(String(32), default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    issued_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    request: Mapped[RecruitmentRequest] = relationship(back_populates="permit")
    items: Mapped[list["PermitItem"]] = relationship(
        back_populates="permit", cascade="all, delete-orphan"
    )


class PermitItem(Base):
    __tablename__ = "permit_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    permit_id: Mapped[int] = mapped_column(ForeignKey("recruitment_permits.id"), index=True)
    position_item_id: Mapped[int] = mapped_column(ForeignKey("position_items.id"))
    approved_count: Mapped[int] = mapped_column(Integer)

    permit: Mapped[RecruitmentPermit] = relationship(back_populates="items")


class TcgProcess(Base):
    """فرآیند کارمندیابی توسط گروه مشاوران تدبیر."""

    __tablename__ = "tcg_processes"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), unique=True)
    contract_no: Mapped[str] = mapped_column(String(64), default="")  # قرارداد با TCG
    call_type: Mapped[str] = mapped_column(String(16), default="")  # LIMITED / UNLIMITED
    call_date: Mapped[str] = mapped_column(String(32), default="")
    call_channels: Mapped[str] = mapped_column(String(256), default="")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    results_submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    request: Mapped[RecruitmentRequest] = relationship(back_populates="tcg")


class Applicant(Base):
    """متقاضی جذب."""

    __tablename__ = "applicants"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    position_item_id: Mapped[int] = mapped_column(ForeignKey("position_items.id"), index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    national_id: Mapped[str] = mapped_column(String(32), default="")
    phone: Mapped[str] = mapped_column(String(32), default="")
    education: Mapped[str] = mapped_column(String(128), default="")
    field: Mapped[str] = mapped_column(String(128), default="")
    experience_years: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="REGISTERED", index=True)
    selected: Mapped[bool] = mapped_column(Boolean, default=False)
    written: Mapped[float | None] = mapped_column(Float, nullable=True)
    iq: Mapped[float | None] = mapped_column(Float, nullable=True)
    personality: Mapped[float | None] = mapped_column(Float, nullable=True)
    interview: Mapped[float | None] = mapped_column(Float, nullable=True)
    total_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    request: Mapped[RecruitmentRequest] = relationship(back_populates="applicants")
    position: Mapped[PositionItem] = relationship()
    security_check: Mapped["SecurityCheck | None"] = relationship(
        back_populates="applicant", uselist=False, cascade="all, delete-orphan"
    )
    selection_check: Mapped["SelectionCheck | None"] = relationship(
        back_populates="applicant", uselist=False, cascade="all, delete-orphan"
    )
    hiring: Mapped["HiringRecord | None"] = relationship(
        back_populates="applicant", uselist=False, cascade="all, delete-orphan"
    )


class SecurityCheck(Base):
    __tablename__ = "security_checks"

    id: Mapped[int] = mapped_column(primary_key=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicants.id"), unique=True)
    result: Mapped[str] = mapped_column(String(16))  # CLEARED / REJECTED
    comment: Mapped[str] = mapped_column(Text, default="")
    checked_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    applicant: Mapped[Applicant] = relationship(back_populates="security_check")


class SelectionCheck(Base):
    __tablename__ = "selection_checks"

    id: Mapped[int] = mapped_column(primary_key=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicants.id"), unique=True)
    result: Mapped[str] = mapped_column(String(16))
    comment: Mapped[str] = mapped_column(Text, default="")
    checked_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    applicant: Mapped[Applicant] = relationship(back_populates="selection_check")


class HiringRecord(Base):
    """ثبت نهایی در سامانه و صدور قرار رسمی (حکم کارگزینی)."""

    __tablename__ = "hiring_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicants.id"), unique=True)
    order_no: Mapped[str] = mapped_column(String(64))  # شماره قرار رسمی
    start_date: Mapped[str] = mapped_column(String(32), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    issued_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    issued_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    applicant: Mapped[Applicant] = relationship(back_populates="hiring")


class WorkflowLog(Base):
    """تاریخچه کامل گردش کار (گام‌های بخشنامه)."""

    __tablename__ = "workflow_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    action: Mapped[str] = mapped_column(String(256))
    from_status: Mapped[str] = mapped_column(String(32), default="")
    to_status: Mapped[str] = mapped_column(String(32), default="")
    actor_role: Mapped[str] = mapped_column(String(32), default="")
    actor_name: Mapped[str] = mapped_column(String(128), default="")
    comment: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    request: Mapped[RecruitmentRequest] = relationship(back_populates="logs")


# ==================================================================
# ساختار و تشکیلات / منابع انسانی (بخش ج) + تبادل با راهکاران (گزارش ۶)
# ==================================================================

ORG_UNIT_TYPES = {
    "HOLDING": "هلدینگ / گروه",
    "COMPANY": "شرکت",
    "DEPUTY": "معاونت",
    "DEPARTMENT": "اداره / مدیریت",
    "UNIT": "واحد / گروه کاری",
    "OFFICE": "دفتر / ایستگاه",
}

EMPLOYMENT_TYPES = {
    "OFFICIAL": "رسمی",
    "CONTRACTUAL": "قراردادی",
    "PROJECT": "پروژه‌ای",
    "TEMPORARY": "موقت / ساعتی",
}

EMPLOYEE_STATUSES = {
    "ACTIVE": "شاغل",
    "LEAVE": "مرخصی / مأموریت بلندمدت",
    "SEPARATED": "قطع همکاری",
}


class OrgUnit(Base):
    """واحد تشکیلاتی — درخت سازمانی هر شرکت (و هلدینگ)."""

    __tablename__ = "org_units"

    id: Mapped[int] = mapped_column(primary_key=True)
    org_name: Mapped[str] = mapped_column(String(128), index=True)  # شرکت/هلدینگ مالک
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("org_units.id"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    code: Mapped[str] = mapped_column(String(32), default="")
    unit_type: Mapped[str] = mapped_column(String(16), default="UNIT")  # ORG_UNIT_TYPES
    authorized_headcount: Mapped[int] = mapped_column(Integer, default=0)  # ظرفیت پست مصوب واحد
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    positions: Mapped[list["OrgPosition"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan"
    )
    employees: Mapped[list["Employee"]] = relationship(
        back_populates="unit", cascade="all, delete-orphan"
    )


class OrgPosition(Base):
    """عنوان پست سازمانی مصوب در یک واحد تشکیلاتی."""

    __tablename__ = "org_positions"

    id: Mapped[int] = mapped_column(primary_key=True)
    org_unit_id: Mapped[int] = mapped_column(ForeignKey("org_units.id"), index=True)
    title: Mapped[str] = mapped_column(String(128))
    job_class: Mapped[str] = mapped_column(String(64), default="")  # طبقه شغلی
    position_type: Mapped[str] = mapped_column(String(16), default="EXPERT")  # EXPERT / WORKER
    count: Mapped[int] = mapped_column(Integer, default=1)  # تعداد پست در این عنوان
    notes: Mapped[str] = mapped_column(Text, default="")

    unit: Mapped[OrgUnit] = relationship(back_populates="positions")


class Employee(Base):
    """نیروی انسانی زیرمجموعه واحدهای تشکیلاتی."""

    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    org_name: Mapped[str] = mapped_column(String(128), index=True)
    org_unit_id: Mapped[int | None] = mapped_column(ForeignKey("org_units.id"), nullable=True, index=True)
    org_position_id: Mapped[int | None] = mapped_column(ForeignKey("org_positions.id"), nullable=True)
    full_name: Mapped[str] = mapped_column(String(128))
    national_id: Mapped[str] = mapped_column(String(32), default="")
    personnel_code: Mapped[str] = mapped_column(String(32), default="")
    employment_type: Mapped[str] = mapped_column(String(16), default="OFFICIAL")  # EMPLOYMENT_TYPES
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE", index=True)  # EMPLOYEE_STATUSES
    job_title: Mapped[str] = mapped_column(String(128), default="")
    education: Mapped[str] = mapped_column(String(128), default="")
    hire_date: Mapped[str] = mapped_column(String(32), default="")  # شمسی ۱۴۰۲/۰۵/۰۱
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    unit: Mapped[OrgUnit | None] = relationship(back_populates="employees")
    position: Mapped[OrgPosition | None] = relationship()


class RahkaranExchange(Base):
    """تراکنش تبادل با سامانه منابع انسانی مقصد (راهکاران) — گزارش مغایرت‌ها."""

    __tablename__ = "rahkaran_exchanges"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("recruitment_requests.id"), index=True)
    applicant_id: Mapped[int | None] = mapped_column(ForeignKey("applicants.id"), nullable=True)
    kind: Mapped[str] = mapped_column(String(16), default="FINAL_REGISTER")  # FINAL_REGISTER / INQUIRY / VERIFY
    status: Mapped[str] = mapped_column(String(16), default="PENDING", index=True)  # PENDING / SUCCESS / FAILED
    rahkaran_ref: Mapped[str] = mapped_column(String(64), default="")
    error_text: Mapped[str] = mapped_column(Text, default="")
    attempts: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class OrgCompany(Base):
    """شرکت‌ها و هلدینگ‌ها — هر شرکت زیرمجموعه یک هلدینگ است (هلدینگ خودش هم یک ردیف با kind=HOLDING).

    ساختار برای گزارش‌های مدیریتی: کنکاش هر پرونده از ابتدا به هلدینگ مادر گره می‌خورد.
    """

    __tablename__ = "org_companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    kind: Mapped[str] = mapped_column(String(16), default="COMPANY", index=True)  # HOLDING / COMPANY
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("org_companies.id"), nullable=True, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    parent: Mapped["OrgCompany | None"] = relationship(remote_side=[id])
