"""Demo seed data: role users, org structure, HR records and a rich set of sample requests."""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from .auth import hash_password
from .models import (
    Applicant,
    Employee,
    HiringRecord,
    OrgPosition,
    OrgUnit,
    PermitItem,
    PositionItem,
    RahkaranExchange,
    RecruitmentPermit,
    RecruitmentRequest,
    SecurityCheck,
    SelectionCheck,
    TcgProcess,
    User,
    WorkflowLog,
)
from .workflow import ApplicantStatus, ReqStatus, Role

DEMO_PASSWORD = "123456"

DEMO_USERS = [
    ("admin", "مدیر سامانه", Role.ADMIN, "هلدینگ"),
    ("company", "کارشناس جذب شرکت", Role.COMPANY, "شرکت زیرمجموعه نمونه"),
    ("group", "دبیر کمیته جذب گروه", Role.GROUP, "هلدینگ"),
    ("hqhr", "کارشناس منابع انسانی ستاد", Role.HQ_HR, "هلدینگ"),
    ("tcg", "کارشناس کارمندیابی TCG", Role.TCG, "گروه مشاوران تدبیر"),
    ("security", "کارشناس حراست", Role.SECURITY, "هلدینگ"),
    ("selection", "کارشناس گزینش", Role.SELECTION, "هلدینگ"),
]

SAMPLE_POSITIONS = [
    {
        "org_title": "سرپرست کارشناسی برق و ابزار دقیق",
        "job_title": "کارشناس ارشد برق و ابزار دقیق",
        "position_type": "EXPERT",
        "count": 2,
        "education": "کارشناسی ارشد مهندسی برق (الکترونیک/کنترل)",
        "field": "برق - کنترل و ابزار دقیق",
        "min_experience": 5,
        "age_range": "حداکثر ۴۵ سال",
        "classification_code": "EX-ELC-204",
        "notes": "آشنایی با سیستم‌های DCS و استانداردهای ایمنی",
    },
    {
        "org_title": "کارشناس فناوری اطلاعات",
        "job_title": "کارشناس شبکه و امنیت اطلاعات",
        "position_type": "EXPERT",
        "count": 1,
        "education": "کارشناسی مهندسی کامپیوتر",
        "field": "شبکه‌های کامپیوتری / امنیت اطلاعات",
        "min_experience": 3,
        "age_range": "حداکثر ۴۰ سال",
        "classification_code": "EX-IT-117",
        "notes": "مدارک CCNA / امنیت شبکه امتیاز مثبت دارد",
    },
    {
        "org_title": "تکنسین تعمیرات خط تولید",
        "job_title": "کارگر فنی ماهر تأسیسات",
        "position_type": "WORKER",
        "count": 1,
        "education": "دیپلم فنی و حرفه‌ای",
        "field": "تأسیسات مکانیکی",
        "min_experience": 2,
        "age_range": "حداکثر ۳۵ سال",
        "classification_code": "WK-MEC-021",
        "notes": "",
    },
]

ORG1 = "شرکت زیرمجموعه نمونه"
ORG2 = "شرکت پتروشیمی زیرمجموعه"

# (key, parent_key, name, code, unit_type, authorized)
UNIT_TREE = [
    ("root1", None, ORG1, "ORG-100", "COMPANY", 120),
    ("dep_prod", "root1", "معاونت تولید", "ORG-110", "DEPUTY", 55),
    ("dep_elec", "dep_prod", "اداره برق و ابزار دقیق", "ORG-111", "DEPARTMENT", 14),
    ("dep_ctrl", "dep_prod", "اداره کنترل تولید", "ORG-112", "DEPARTMENT", 10),
    ("dep_it", "root1", "معاونت فناوری اطلاعات", "ORG-120", "DEPUTY", 20),
    ("dep_net", "dep_it", "اداره شبکه و امنیت", "ORG-121", "DEPARTMENT", 8),
    ("dep_sw", "dep_it", "اداره توسعه نرم‌افزار", "ORG-122", "DEPARTMENT", 8),
    ("dep_hr", "root1", "معاونت منابع انسانی و پشتیبانی", "ORG-130", "DEPUTY", 25),
    ("dep_hr1", "dep_hr", "اداره منابع انسانی", "ORG-131", "DEPARTMENT", 8),
    ("dep_maint", "dep_hr", "اداره تأسیسات و نگهداری", "ORG-132", "DEPARTMENT", 16),
    ("root2", None, ORG2, "ORG-200", "COMPANY", 80),
    ("dep_ops", "root2", "معاونت عملیات", "ORG-210", "DEPUTY", 45),
    ("dep_op1", "dep_ops", "اداره بهره‌برداری", "ORG-211", "DEPARTMENT", 30),
    ("dep_hse", "dep_ops", "اداره ایمنی و HSE", "ORG-212", "DEPARTMENT", 10),
    ("dep_fin", "root2", "معاونت اداری و مالی", "ORG-220", "DEPUTY", 25),
    ("dep_fin1", "dep_fin", "اداره مالی", "ORG-221", "DEPARTMENT", 10),
    ("dep_serv", "dep_fin", "اداره حراست و خدمات", "ORG-222", "DEPARTMENT", 8),
]

# (unit_key, title, job_class, type, count)
UNIT_POSITIONS = [
    ("dep_elec", "کارشناس ارشد برق و ابزار دقیق", "EX-ELC-204", "EXPERT", 4),
    ("dep_elec", "کارشناس برق قدرت", "EX-ELC-210", "EXPERT", 3),
    ("dep_elec", "تکنسین ابزار دقیق", "TC-ELC-041", "WORKER", 4),
    ("dep_ctrl", "کارشناس کنترل تولید", "EX-PRD-330", "EXPERT", 3),
    ("dep_ctrl", "کارشناس ارشد برنامه‌ریزی تولید", "EX-PRD-331", "EXPERT", 2),
    ("dep_net", "کارشناس شبکه و امنیت اطلاعات", "EX-IT-117", "EXPERT", 4),
    ("dep_net", "کارشناس زیرساخت و مجازی‌سازی", "EX-IT-118", "EXPERT", 2),
    ("dep_sw", "کارشناس توسعه نرم‌افزار", "EX-IT-121", "EXPERT", 4),
    ("dep_sw", "کارشناس ارشد تحلیل سیستم", "EX-IT-122", "EXPERT", 2),
    ("dep_hr1", "کارشناس منابع انسانی", "EX-HR-410", "EXPERT", 3),
    ("dep_hr1", "کارشناس آموزش و توسعه", "EX-HR-411", "EXPERT", 2),
    ("dep_maint", "کارگر فنی ماهر تأسیسات", "WK-MEC-021", "WORKER", 6),
    ("dep_maint", "تکنسین مکانیک صنعتی", "TC-MEC-042", "WORKER", 5),
    ("dep_op1", "کارشناس ارشد بهره‌برداری", "EX-OPS-501", "EXPERT", 6),
    ("dep_op1", "سرپرست شیفت بهره‌برداری", "EX-OPS-502", "EXPERT", 5),
    ("dep_hse", "کارشناس HSE", "EX-HSE-520", "EXPERT", 3),
    ("dep_fin1", "کارشناس مالی و حسابداری", "EX-FIN-610", "EXPERT", 3),
    ("dep_serv", "کارشناس خدمات و پشتیبانی", "EX-SRV-620", "EXPERT", 2),
]

FIRST_NAMES = ["علی", "محمدحسین", "رضا", "امیر", "سعید", "حامد", "مهدی", "بهنام", "کامران", "یاسر",
               "فرید", "آرش", "بهروز", "پیمان", "مسعود", "سینا", "حمیدرضا", "جواد", "ناصر", "مرتضی"]
LAST_NAMES = ["محمدی", "احمدی", "کریمی", "حسینی", "رضایی", "موسوی", "جعفری", "شریفی", "قاسمی", "نوری",
              "سلطانی", "کاظمی", "فرهادی", "تهرانی", "اسدی", "زمانی", "بهرامی", "عزیزی", "شمس", "یوسفی"]

EMPLOYMENT_CYCLE = ["OFFICIAL", "OFFICIAL", "CONTRACTUAL", "OFFICIAL", "PROJECT", "CONTRACTUAL", "OFFICIAL", "TEMPORARY"]
HIRE_DATES = ["1396/04/12", "1397/09/01", "1398/02/20", "1399/07/15", "1400/10/03",
              "1401/05/25", "1402/03/10", "1403/01/18", "1402/11/05", "1401/08/14"]


def _days_ago(n: int) -> datetime:
    return datetime.utcnow() - timedelta(days=n)


def seed_if_empty(db: Session) -> None:
    if db.query(User).count() > 0:
        _upgrade_seed(db)
        return
    for username, full_name, role, org in DEMO_USERS:
        salt, password_hash = hash_password(DEMO_PASSWORD)
        db.add(User(username=username, password_hash=password_hash, salt=salt,
                    full_name=full_name, role=role, org_name=org))
    db.commit()

    company = db.query(User).filter(User.username == "company").first()
    r = RecruitmentRequest(
        request_no="RQ-1405-0001",
        company_org=company.org_name,
        subject="درخواست جذب نیرو برای مشاغل کارشناسی و بالاتر مطابق بخشنامه جذب",
        description=(
            "پیرو مجوز جذب اخذ شده و مشخصات نفرات قطع همکاری (۳ نفر)، تقاضا می‌شود "
            "دستور فرمایید موضوع در دستور کار کمیته جذب گروه قرار گیرد."
        ),
        structure_size=20,
        separations_count=3,
        separations_detail="۲ نفر بازنشستگی، ۱ نفر استعفا (کد پرسنلی ۱۱۲۳، ۱۲۰۷، ۱۳۴۵)",
        status=ReqStatus.DRAFT,
        created_by=company.id,
        created_at=_days_ago(12),
    )
    for p in SAMPLE_POSITIONS:
        r.positions.append(PositionItem(**p))
    db.add(r)
    db.commit()
    _seed_org(db)
    _seed_demo_requests(db, company)


def _upgrade_seed(db: Session) -> None:
    """برای پایگاه‌های داده موجود: در صورت خالی بودن تشکیلات، داده نمونه ساخته می‌شود."""
    if db.query(OrgUnit).count() == 0:
        _seed_org(db)
        company = db.query(User).filter(User.username == "company").first()
        if company is not None:
            _seed_demo_requests(db, company)


def _seed_org(db: Session) -> None:
    units: dict[str, OrgUnit] = {}
    for key, parent, name, code, utype, auth in UNIT_TREE:
        u = OrgUnit(org_name=name if utype == "COMPANY" else (units[parent].org_name if parent else "هلدینگ"),
                    parent_id=units[parent].id if parent else None,
                    name=name, code=code, unit_type=utype, authorized_headcount=auth)
        db.add(u)
        db.flush()  # برای دسترسی به id هنگام ساخت زیرمجموعه‌ها
        units[key] = u
    db.commit()
    for unit_key, title, job_class, ptype, count in UNIT_POSITIONS:
        db.add(OrgPosition(org_unit_id=units[unit_key].id, title=title,
                           job_class=job_class, position_type=ptype, count=count))
    db.commit()
    _seed_employees(db, units)


def _seed_employees(db: Session, units: dict[str, OrgUnit]) -> None:
    """نیروی انسانی نمونه: ترکیب واقع‌نما با کمبود نیرو در اداره برق/شبکه."""
    positions_by_unit: dict[int, list[OrgPosition]] = {}
    for p in db.query(OrgPosition).all():
        positions_by_unit.setdefault(p.org_unit_id, []).append(p)

    counter = 0
    # نقشه ظرفیت واقع‌نما: نسبت پرشدن هر واحد (خلص واقعی برای کمبود نیرو)
    FILL = {"dep_elec": 9, "dep_ctrl": 8, "dep_net": 6, "dep_sw": 7, "dep_hr1": 6,
            "dep_maint": 13, "dep_op1": 24, "dep_hse": 8, "dep_fin1": 9, "dep_serv": 6}
    for key, active_count in FILL.items():
        unit = units[key]
        unit_positions = positions_by_unit.get(unit.id, [])
        status_pool = ["ACTIVE"] * active_count + ["LEAVE", "ACTIVE", "SEPARATED", "ACTIVE"]
        pool = status_pool[: active_count + 3]
        for i, st in enumerate(pool):
            name = f"{FIRST_NAMES[(counter + i) % 20]} {LAST_NAMES[(counter + i * 3) % 20]}"
            pos = unit_positions[i % len(unit_positions)] if unit_positions else None
            counter += 1
            db.add(Employee(
                org_name=unit.org_name,
                org_unit_id=unit.id,
                org_position_id=pos.id if pos else None,
                full_name=name,
                national_id=f"00{10000000 + counter * 137917 % 89999999}",
                personnel_code=f"{11000 + counter}",
                employment_type=EMPLOYMENT_CYCLE[counter % len(EMPLOYMENT_CYCLE)],
                status=st,
                job_title=pos.title if pos else "",
                education=["کارشناسی مهندسی برق", "کارشناسی ارشد مهندسی صنایع", "کارشناسی کامپیوتر",
                           "کارشناسی مکانیک", "دیپلم فنی و حرفه‌ای", "کارشناسی حسابداری"][counter % 6],
                hire_date=HIRE_DATES[counter % len(HIRE_DATES)],
            ))
    # نیرو در معاونت‌ها و ریشه‌ها
    for key in ("root1", "dep_prod", "dep_it", "dep_hr", "root2", "dep_ops", "dep_fin"):
        unit = units[key]
        for i in range(4 if key.startswith(("root", "dep_")) else 2):
            counter += 1
            db.add(Employee(
                org_name=unit.org_name, org_unit_id=unit.id,
                full_name=f"{FIRST_NAMES[counter % 20]} {LAST_NAMES[(counter * 7) % 20]}",
                national_id=f"00{10000000 + counter * 137917 % 89999999}",
                personnel_code=f"{11000 + counter}",
                employment_type="OFFICIAL" if counter % 3 else "CONTRACTUAL",
                status="ACTIVE",
                job_title="مدیر واحد" if i == 0 else "کارشناس",
                education="کارشناسی ارشد مدیریت",
                hire_date=HIRE_DATES[counter % len(HIRE_DATES)],
            ))
    db.commit()


def _log(db, r, days, action, frm, to, role, actor, comment=""):
    db.add(WorkflowLog(request_id=r.id, action=action, from_status=frm, to_status=to,
                       actor_role=role, actor_name=actor, comment=comment,
                       created_at=_days_ago(days)))


def _permit(db, r, days, approved_by_position):
    permit = RecruitmentPermit(request_id=r.id, permit_no=f"PRM-1405-{r.id:03d}",
                               issue_date="1405/10/01", comment="", issued_by=r.created_by,
                               created_at=_days_ago(days))
    db.add(permit)
    db.flush()
    for pos_item_id, count in approved_by_position.items():
        db.add(PermitItem(permit_id=permit.id, position_item_id=pos_item_id, approved_count=count))
    db.commit()


def _tcg(db, r, days):
    db.add(TcgProcess(request_id=r.id, contract_no=f"TC-1405-{r.id:03d}", call_type="LIMITED",
                      call_date="1405/09/20", call_channels="پرتال متقاضی + معرفی داخلی",
                      started_at=_days_ago(days)))
    db.commit()


def _applicant(db, r, pos, name, status, scores=None, sec=None, sel=None, hired=None):
    a = Applicant(request_id=r.id, position_item_id=pos.id, full_name=name,
                  national_id=f"00{len(name) * 7919 % 89999999}", phone="0912-0000000",
                  education="کارشناسی مهندسی", field="برق - کنترل", experience_years=4,
                  status=status, created_at=_days_ago(40))
    if scores:
        a.written, a.iq, a.personality, a.interview, a.total_score = scores
    db.add(a)
    db.flush()
    if sec:
        db.add(SecurityCheck(applicant_id=a.id, result=sec[0], comment=sec[1],
                             checked_by=r.created_by, checked_at=_days_ago(sec[2])))
    if sel:
        db.add(SelectionCheck(applicant_id=a.id, result=sel[0], comment=sel[1],
                              checked_by=r.created_by, checked_at=_days_ago(sel[2])))
    if hired:
        db.add(HiringRecord(request_id=r.id, applicant_id=a.id, order_no=hired[0],
                            start_date=hired[1], note="", issued_by=r.created_by,
                            issued_at=_days_ago(hired[2])))
        db.add(RahkaranExchange(request_id=r.id, applicant_id=a.id, kind="FINAL_REGISTER",
                                status=hired[3], rahkaran_ref=hired[4] if len(hired) > 4 else "",
                                error_text=hired[5] if len(hired) > 5 else "", attempts=2,
                                created_at=_days_ago(hired[2]), updated_at=_days_ago(hired[2] - 1)))
    return a


def _req(db, company, no, subject, structure, status, positions, created_days, org_unit=None):
    r = RecruitmentRequest(request_no=no, company_org=company.org_name, subject=subject,
                           description="داده نمونه گزارش‌ها — ثبت‌شده از طریق گردش کار سامانه",
                           structure_size=structure, separations_count=2,
                           separations_detail="۱ نفر بازنشستگی، ۱ نفر استعفا",
                           status=status, created_by=company.id, created_at=_days_ago(created_days),
                           org_unit_id=org_unit.id if org_unit else None,
                           org_unit_name=org_unit.name if org_unit else "")
    for p in positions:
        r.positions.append(PositionItem(**p))
    db.add(r)
    db.commit()
    return r


P_ELECTRIC = {
    "org_title": "کارشناس برق و ابزار دقیق", "job_title": "کارشناس ارشد برق و ابزار دقیق",
    "position_type": "EXPERT", "count": 2, "education": "کارشناسی ارشد برق - کنترل",
    "field": "کنترل و ابزار دقیق", "min_experience": 4, "age_range": "حداکثر ۴۵ سال",
    "classification_code": "EX-ELC-204", "notes": ""}
P_IT = {
    "org_title": "کارشناس شبکه", "job_title": "کارشناس شبکه و امنیت اطلاعات",
    "position_type": "EXPERT", "count": 2, "education": "کارشناسی کامپیوتر",
    "field": "شبکه", "min_experience": 3, "age_range": "حداکثر ۴۰ سال",
    "classification_code": "EX-IT-117", "notes": ""}
P_WORKER = {
    "org_title": "کارگر فنی تأسیسات", "job_title": "کارگر فنی ماهر تأسیسات",
    "position_type": "WORKER", "count": 2, "education": "دیپلم فنی",
    "field": "تأسیسات", "min_experience": 2, "age_range": "حداکثر ۳۵ سال",
    "classification_code": "WK-MEC-021", "notes": ""}
P_HSE = {
    "org_title": "کارشناس HSE", "job_title": "کارشناس ایمنی و بهداشت HSE",
    "position_type": "EXPERT", "count": 1, "education": "کارشناسی شیمی/محیط زیست",
    "field": "HSE", "min_experience": 3, "age_range": "حداکثر ۴۰ سال",
    "classification_code": "EX-HSE-520", "notes": ""}


def _seed_demo_requests(db: Session, company) -> None:
    """۱۰ درخواست نمونه در مراحل مختلف با تاریخچه زمانی برای گزارش‌های تحلیلی."""
    elec_unit = db.query(OrgUnit).filter(OrgUnit.name == "اداره برق و ابزار دقیق").first()
    net_unit = db.query(OrgUnit).filter(OrgUnit.name == "اداره شبکه و امنیت").first()

    # ردیف‌ها برای ارجاع
    db.commit()

    # RQ-0001: پیش‌نویس موجود → واحد مبنای کمبود نیرو (اداره برق)
    r1 = db.query(RecruitmentRequest).filter(RecruitmentRequest.request_no == "RQ-1405-0001").first()
    if r1 is not None and elec_unit is not None:
        r1.org_unit_id, r1.org_unit_name = elec_unit.id, elec_unit.name
        db.commit()

    # RQ-0002: SUBMITTED — خارج از مهلت (۹ روز پیش ارسال، هنوز تعیین تکلیف نشده)
    r2 = _req(db, company, "RQ-1405-0002", "درخواست جذب کارشناس شبکه برای اداره شبکه و امنیت",
              20, ReqStatus.SUBMITTED, [P_IT], 9, org_unit=net_unit)
    _log(db, r2, 9, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r2, 9, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")

    # RQ-0003: HQ_REVIEW — تعیین تکلیف در مهلت (۵ روز پیش تأیید کمیته)
    r3 = _req(db, company, "RQ-1405-0003", "درخواست جذب کارشناس HSE برای اداره ایمنی",
              15, ReqStatus.HQ_REVIEW, [P_HSE], 6)
    _log(db, r3, 6, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r3, 6, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r3, 5, "تأیید کمیته جذب مرحله ۱ (در مهلت مصوب)", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه", "جلسه ۱۴۰۵/۱۰/۰۲ — حضور نماینده ستاد ثبت شد")

    # RQ-0004: PERMITTED — تعیین تکلیف خارج از مهلت با عودت قبلی (submitted 20d → عودت 18d → ارسال مجدد 17d → تأیید 12d)
    r4 = _req(db, company, "RQ-1405-0004", "درخواست جذب کارشناس برق برای اداره برق و ابزار دقیق",
              20, ReqStatus.PERMITTED, [P_ELECTRIC], 20, org_unit=elec_unit)
    _log(db, r4, 20, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r4, 20, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r4, 18, "عودت درخواست برای تکمیل مدارک", ReqStatus.SUBMITTED, ReqStatus.DRAFT, Role.GROUP, "دبیر کمیته جذب گروه", "تطبیق سقف ۷۰٪ نیازمند مستندات کامل‌تر بود")
    _log(db, r4, 17, "ارسال مجدد مکاتبه پس از اصلاح", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r4, 12, "تأیید کمیته جذب مرحله ۱ (خارج از مهلت)", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه", "تأخیر به‌دلیل تکمیل مستندات")
    _log(db, r4, 10, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _permit(db, r4, 10, {r4.positions[0].id: 2})

    # RQ-0005: REJECTED_BY_GROUP
    r5 = _req(db, company, "RQ-1405-0005", "درخواست جذب پیمانکار موقت پروژه‌ای",
              12, ReqStatus.REJECTED_BY_GROUP, [P_WORKER], 10)
    _log(db, r5, 10, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r5, 10, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r5, 4, "رد درخواست در کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.REJECTED_BY_GROUP, Role.GROUP, "دبیر کمیته جذب گروه", "دلیل: عدم تطبیق با طبقه‌بندی مشاغل مصوب")

    # RQ-0006: TCG_IN_PROGRESS — متقاضیان ثبت‌نام
    r6 = _req(db, company, "RQ-1405-0006", "درخواست جذب کارشناس توسعه نرم‌افزار",
              18, ReqStatus.TCG_IN_PROGRESS, [P_IT], 30)
    _log(db, r6, 30, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r6, 30, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r6, 29, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r6, 27, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r6, 26, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r6, 27, {r6.positions[0].id: 2})
    _tcg(db, r6, 26)
    for nm in ["فرید شمس", "آرش عزیزی", "بهروز بهرامی", "پیمان تهرانی", "مسعود اسدی"]:
        _applicant(db, r6, r6.positions[0], nm, ApplicantStatus.REGISTERED)

    # RQ-0007: TCG_RESULTS — نفرات برتر اعلام شده
    r7 = _req(db, company, "RQ-1405-0007", "درخواست جذب کارشناس ارشد برنامه‌ریزی تولید",
              16, ReqStatus.TCG_RESULTS, [P_ELECTRIC], 35)
    _log(db, r7, 35, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r7, 35, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r7, 34, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r7, 33, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r7, 32, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r7, 33, {r7.positions[0].id: 2})
    _tcg(db, r7, 32)
    _log(db, r7, 6, "اعلام نتایج ارزیابی توسط TCG", ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS, Role.TCG, "کارشناس کارمندیابی TCG")
    _applicant(db, r7, r7.positions[0], "کامران کاظمی", ApplicantStatus.SELECTED, scores=(18.5, 112, 62, 17.5, 78.2))
    _applicant(db, r7, r7.positions[0], "یاسر شریفی", ApplicantStatus.SELECTED, scores=(17.2, 108, 58, 16.8, 74.1))
    _applicant(db, r7, r7.positions[0], "سینا قاسمی", ApplicantStatus.SELECTED, scores=(16.4, 104, 55, 15.9, 71.0))
    _applicant(db, r7, r7.positions[0], "جواد نوری", ApplicantStatus.REGISTERED, scores=(13.1, 96, 48, 12.0, 61.5))
    _applicant(db, r7, r7.positions[0], "مرتضی یوسفی", ApplicantStatus.REGISTERED, scores=(11.8, 92, 45, 10.5, 58.0))

    # RQ-0008: SECURITY_IN_PROGRESS — ۲ نفر منتظر حراست + ۱ تأیید حراستی + ۱ رد حراستی
    r8 = _req(db, company, "RQ-1405-0008", "درخواست جذب تکنسین ابزار دقیق",
              14, ReqStatus.SECURITY_IN_PROGRESS, [P_ELECTRIC], 45)
    _log(db, r8, 45, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r8, 45, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r8, 44, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r8, 43, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r8, 42, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r8, 43, {r8.positions[0].id: 2})
    _tcg(db, r8, 42)
    _log(db, r8, 12, "اعلام نتایج ارزیابی توسط TCG", ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS, Role.TCG, "کارشناس کارمندیابی TCG")
    _log(db, r8, 8, "تأیید کمیته حرفه‌ای مرحله ۲", ReqStatus.TCG_RESULTS, ReqStatus.COMMITTEE_FINAL, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r8, 5, "معرفی نفرات به حراست و گزینش", ReqStatus.COMMITTEE_FINAL, ReqStatus.SECURITY_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _applicant(db, r8, r8.positions[0], "حامد رضایی", ApplicantStatus.COMMITTEE_APPROVED, scores=(18.0, 110, 60, 17.0, 76.5))
    _applicant(db, r8, r8.positions[0], "مهدی فرهادی", ApplicantStatus.COMMITTEE_APPROVED, scores=(17.4, 106, 57, 16.5, 73.8))
    _applicant(db, r8, r8.positions[0], "سعید جعفری", ApplicantStatus.SECURITY_CLEARED, scores=(17.8, 109, 59, 16.9, 75.4), sec=("CLEARED", "بدون مورد خاص", 3))
    _applicant(db, r8, r8.positions[0], "ناصر زمانی", ApplicantStatus.SECURITY_REJECTED, scores=(16.9, 103, 54, 16.0, 70.2), sec=("REJECTED", "عدم احراز — جزئیات محرمانه", 2))

    # RQ-0009: SELECTION_IN_PROGRESS — ۲ منتظر گزینش + ۱ تأیید گزینشی
    r9 = _req(db, company, "RQ-1405-0009", "درخواست جذب کارشناس مالی برای اداره مالی",
              15, ReqStatus.SELECTION_IN_PROGRESS, [P_HSE], 50)
    _log(db, r9, 50, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r9, 50, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r9, 49, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r9, 48, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r9, 47, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r9, 48, {r9.positions[0].id: 1})
    _tcg(db, r9, 47)
    _log(db, r9, 16, "اعلام نتایج ارزیابی توسط TCG", ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS, Role.TCG, "کارشناس کارمندیابی TCG")
    _log(db, r9, 14, "تأیید کمیته حرفه‌ای مرحله ۲", ReqStatus.TCG_RESULTS, ReqStatus.COMMITTEE_FINAL, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r9, 11, "معرفی نفرات به حراست و گزینش", ReqStatus.COMMITTEE_FINAL, ReqStatus.SECURITY_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r9, 3, "تکمیل بررسی حراستی و انتقال به گزینش", ReqStatus.SECURITY_IN_PROGRESS, ReqStatus.SELECTION_IN_PROGRESS, Role.SECURITY, "کارشناس حراست")
    _applicant(db, r9, r9.positions[0], "حمیدرضا محمدی", ApplicantStatus.SECURITY_CLEARED, scores=(18.9, 114, 63, 18.0, 79.6), sec=("CLEARED", "", 6))
    _applicant(db, r9, r9.positions[0], "رضا کریمی", ApplicantStatus.SECURITY_CLEARED, scores=(17.6, 107, 58, 16.7, 74.9), sec=("CLEARED", "", 6))
    _applicant(db, r9, r9.positions[0], "امیر احمدی", ApplicantStatus.SELECTION_CLEARED, scores=(19.2, 116, 65, 18.5, 81.0), sec=("CLEARED", "", 6), sel=("CLEARED", "", 2))

    # RQ-0010: DOCS_SUBMITTED — مستندات ارسال‌شده + تبادل ناقص با راهکاران
    r10 = _req(db, company, "RQ-1405-0010", "درخواست جذب سرپرست شیفت بهره‌برداری",
               18, ReqStatus.DOCS_SUBMITTED, [P_ELECTRIC], 60)
    _log(db, r10, 60, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r10, 60, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r10, 59, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r10, 58, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r10, 57, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r10, 58, {r10.positions[0].id: 2})
    _tcg(db, r10, 57)
    _log(db, r10, 25, "اعلام نتایج ارزیابی توسط TCG", ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS, Role.TCG, "کارشناس کارمندیابی TCG")
    _log(db, r10, 23, "تأیید کمیته حرفه‌ای مرحله ۲", ReqStatus.TCG_RESULTS, ReqStatus.COMMITTEE_FINAL, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r10, 20, "معرفی نفرات به حراست و گزینش", ReqStatus.COMMITTEE_FINAL, ReqStatus.SECURITY_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r10, 10, "تکمیل بررسی حراستی و انتقال به گزینش", ReqStatus.SECURITY_IN_PROGRESS, ReqStatus.SELECTION_IN_PROGRESS, Role.SECURITY, "کارشناس حراست")
    _log(db, r10, 4, "ارسال مستندات نهایی به منابع انسانی ستاد", ReqStatus.SELECTION_IN_PROGRESS, ReqStatus.DOCS_SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _applicant(db, r10, r10.positions[0], "محمدحسین موسوی", ApplicantStatus.SELECTION_CLEARED, scores=(18.8, 113, 64, 18.2, 80.1),
               sec=("CLEARED", "", 14), sel=("CLEARED", "", 6))
    _applicant(db, r10, r10.positions[0], "بهنام سلطانی", ApplicantStatus.SELECTION_CLEARED, scores=(18.1, 110, 61, 17.4, 77.0),
               sec=("CLEARED", "", 14), sel=("CLEARED", "", 6),
               hired=("RK-1405-0912", "1405/10/15", 2, "PENDING", "", ""))
    db.add(RahkaranExchange(request_id=r10.id, kind="VERIFY", status="FAILED", error_text="مهلت پاسخ سامانه مقصد منقضی شد (connection timeout)",
                            attempts=3, created_at=_days_ago(2), updated_at=_days_ago(1)))

    # RQ-0011: FINALIZED — قرار رسمی صادرشده با تبادل موفق
    r11 = _req(db, company, "RQ-1405-0011", "درخواست جذب کارشناس مالی و حسابداری",
               16, ReqStatus.FINALIZED, [P_ELECTRIC], 75)
    _log(db, r11, 75, "ثبت درخواست جذب توسط شرکت", "", ReqStatus.DRAFT, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r11, 75, "ارسال مکاتبه به کمیته جذب گروه", ReqStatus.DRAFT, ReqStatus.SUBMITTED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r11, 74, "تأیید کمیته جذب مرحله ۱", ReqStatus.SUBMITTED, ReqStatus.HQ_REVIEW, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r11, 73, "صدور مجوز جذب شماره‌دار", ReqStatus.HQ_REVIEW, ReqStatus.PERMITTED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _log(db, r11, 72, "ثبت سفارش خدمات کارمندیابی TCG", ReqStatus.PERMITTED, ReqStatus.TCG_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _permit(db, r11, 73, {r11.positions[0].id: 2})
    _tcg(db, r11, 72)
    _log(db, r11, 40, "اعلام نتایج ارزیابی توسط TCG", ReqStatus.TCG_IN_PROGRESS, ReqStatus.TCG_RESULTS, Role.TCG, "کارشناس کارمندیابی TCG")
    _log(db, r11, 38, "تأیید کمیته حرفه‌ای مرحله ۲", ReqStatus.TCG_RESULTS, ReqStatus.COMMITTEE_FINAL, Role.GROUP, "دبیر کمیته جذب گروه")
    _log(db, r11, 35, "معرفی نفرات به حراست و گزینش", ReqStatus.COMMITTEE_FINAL, ReqStatus.SECURITY_IN_PROGRESS, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r11, 28, "تکمیل بررسی حراستی و انتقال به گزینش", ReqStatus.SECURITY_IN_PROGRESS, ReqStatus.SELECTION_IN_PROGRESS, Role.SECURITY, "کارشناس حراست")
    _log(db, r11, 22, "تکمیل بررسی گزینشی", ReqStatus.SELECTION_IN_PROGRESS, ReqStatus.DOCS_SUBMITTED, Role.SELECTION, "کارشناس گزینش")
    _log(db, r11, 18, "ارسال مستندات نهایی به منابع انسانی ستاد", ReqStatus.DOCS_SUBMITTED, ReqStatus.FINALIZED, Role.COMPANY, "کارشناس جذب شرکت")
    _log(db, r11, 15, "صدور قرار رسمی و مجوز آغاز به کار", ReqStatus.FINALIZED, ReqStatus.FINALIZED, Role.HQ_HR, "کارشناس منابع انسانی ستاد")
    _applicant(db, r11, r11.positions[0], "علی حسینی", ApplicantStatus.HIRED, scores=(19.5, 118, 66, 18.8, 82.4),
               sec=("CLEARED", "", 30), sel=("CLEARED", "", 24), hired=("HR-1405-0031", "1405/09/01", 15, "SUCCESS", "RKH-88120", ""))
    _applicant(db, r11, r11.positions[0], "جواد محمدی", ApplicantStatus.HIRED, scores=(18.7, 111, 62, 17.9, 78.9),
               sec=("CLEARED", "", 30), sel=("CLEARED", "", 24), hired=("HR-1405-0032", "1405/09/01", 15, "SUCCESS", "RKH-88121", ""))
    _applicant(db, r11, r11.positions[0], "مهدی عزیزی", ApplicantStatus.HIRED, scores=(17.9, 108, 59, 17.1, 75.6),
               sec=("CLEARED", "", 30), sel=("CLEARED", "", 24), hired=("HR-1405-0033", "1405/09/05", 14, "FAILED", "", "خطای اعتبارسنجی کد ملی در سامانه مقصد"))

    # ستون‌های زمانی برای گزارش مهلت تعیین‌تکلیف هلدینگ
    for r, sub, dec in [(r2, 9, None), (r3, 6, 5), (r4, 20, 12), (r5, 10, 4), (r6, 30, 29),
                        (r7, 35, 34), (r8, 45, 44), (r9, 50, 49), (r10, 60, 59), (r11, 75, 74)]:
        r.submitted_at = _days_ago(sub)
        r.decided_at = _days_ago(dec) if dec else None
    db.commit()
