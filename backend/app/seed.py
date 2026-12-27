"""Demo seed data: role users + a sample draft request from the company."""
from sqlalchemy.orm import Session

from .auth import hash_password
from .models import PositionItem, RecruitmentRequest, User
from .workflow import ReqStatus, Role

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


def seed_if_empty(db: Session) -> None:
    if db.query(User).count() > 0:
        return
    for username, full_name, role, org in DEMO_USERS:
        salt, password_hash = hash_password(DEMO_PASSWORD)
        db.add(
            User(
                username=username,
                password_hash=password_hash,
                salt=salt,
                full_name=full_name,
                role=role,
                org_name=org,
            )
        )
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
    )
    for p in SAMPLE_POSITIONS:
        r.positions.append(PositionItem(**p))
    db.add(r)
    db.commit()
