"""E2E test: گزارش‌های مدیریتی، مدیریت کاربران، تشکیلات و کنترل دسترسی نقش‌ها.

Usage: python e2e_v12.py [base_url]   (default http://127.0.0.1:8069)
"""
import json
import sys

import requests

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8069"
API = BASE + "/api"
PASS = 0


def ok(msg):
    global PASS
    PASS += 1
    print(f"  OK {PASS:02d} | {msg}")


def call(method, path, token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = requests.request(method, API + path, headers=headers,
                         data=json.dumps(body) if body is not None else None, timeout=30)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, {"raw": r.text}


def login(u, p="123456"):
    s, d = call("POST", "/auth/login", None, {"username": u, "password": p})
    assert s == 200, f"login {u}: {d}"
    return d["token"], d["user"]


print("== ورود نقش‌ها")
tok = {}
for u in ["admin", "company", "group", "hqhr", "tcg", "security", "selection"]:
    tok[u], users = login(u)
ok("ورود ۷ نقش اصلی")

print("== کاتالوگ گزارش‌ها و کنترل دسترسی")
for role, expected in [("hqhr", 6), ("company", 6), ("group", 6), ("admin", 6), ("tcg", 2), ("security", 2), ("selection", 2)]:
    s, d = call("GET", "/reports", tok[role])
    assert s == 200 and len(d) == expected, f"{role}: {d}"
ok("کاتالوگ گزارش هر نقش دقیقاً مطابق سطح دسترسی است")

s, _ = call("GET", "/reports/integrations", tok["tcg"])
assert s == 403
s, _ = call("GET", "/reports/stage_dwell", tok["security"])
assert s == 403
ok("گزارش‌های محرمانه برای TCG/حراست/گزینش مسدود است (۴۰۳)")

print("== گزارش ۱: توقف پرونده‌ها")
s, d = call("GET", "/reports/stage_dwell", tok["hqhr"])
data = d["data"]
assert s == 200 and data["total_requests"] >= 11, data["total_requests"]
open_stages = [x for x in data["stages"] if x["open_count"] > 0]
assert len(open_stages) >= 6
assert any(x["open_avg_days"] > 0 for x in open_stages)
assert len(data["companies"]) >= 1 and data["companies"][0]["open_total"] > 0
ok(f"{len(open_stages)} مرحله باز با میانگین توقف + تفکیک شرکت ({len(data['companies'])} شرکت)")

print("== گزارش ۲: مهلت تعیین‌تکلیف")
s, d = call("GET", "/reports/decision_deadline", tok["hqhr"])
data = d["data"]
assert data["decided_total"] == data["on_time"] + data["late"], "on_time + late = decided"
assert data["on_time_pct"] == round(data["on_time"] * 100 / data["decided_total"])
assert data["returned_total"] >= 1 and len(data["pending_overdue"]) >= 1
ok(f"on_time {data['on_time']}/{data['decided_total']} ({data['on_time_pct']}٪) + عودت {data['returned_total']} + معوق {len(data['pending_overdue'])}")

print("== گزارش ۳: ظرفیت ردیف شغلی")
s, d = call("GET", "/reports/capacity", tok["hqhr"])
data = d["data"]
t = data["totals"]
assert t["approved"] >= 13 and t["hired"] >= 3 and t["remaining"] >= 10
over = [r for r in data["rows"] if r["hired"] > r["approved"]]
assert len(over) == 1 and over[0]["remaining"] == 0, "ردیف تجاوز از ظرفیت: remaining صفر می‌شود"
ok(f"approved {t['approved']} | hired {t['hired']} | remaining {t['remaining']} ({len(data['rows'])} ردیف + 1 مورد تجاوز ظرفیت)")

print("== گزارش ۴: قیف جذب")
s, d = call("GET", "/reports/funnel", tok["hqhr"])
data = d["data"]
assert data["total_applicants"] == 22
assert [x["count"] for x in data["steps"]] == [7, 3, 2, 3, 3, 3]
assert data["conversion_pct"] > 0
ok(f"قیف ۶ پله + نرخ تبدیل {data['conversion_pct']}٪ + {data['total_applicants']} متقاضی")

s, d = call("GET", "/reports/funnel", tok["tcg"])
assert s == 200 and d["data"]["total_applicants"] == 22
ok("TCG به گزارش غیرمحرمانه قیف جذب دسترسی دارد")

print("== گزارش ۵: منتظر حراست/گزینش")
s, d = call("GET", "/reports/pending_checks", tok["hqhr"])
data = d["data"]
assert data["awaiting_security"] >= 2 and data["awaiting_selection"] >= 3
ok(f"منتظر حراست {data['awaiting_security']} | منتظر گزینش {data['awaiting_selection']} — بدون جزئیات محرمانه")

print("== گزارش ۶: مغایرت‌ها و تبادل راهکاران")
s, d = call("GET", "/reports/integrations", tok["hqhr"])
data = d["data"]
ex = data["exchange_summary"]
assert ex["FAILED"] >= 2 and ex["SUCCESS"] >= 2 and ex["PENDING"] >= 1
disc = {x["code"]: x["count"] for x in data["discrepancies"]}
assert disc["D-02"] >= 1 and disc["D-03"] >= 1
assert len(data["failed_exchanges"]) >= 2
ok(f"تبادل‌ها {ex} + مغایرت‌ها {disc} + {len(data['failed_exchanges'])} تبادل ناموفق")

print("== فیلترهای گزارش (بازه + شرکت)")
from urllib.parse import quote
s, d = call("GET", "/reports/stage_dwell?org=" + quote("شرکت زیرمجموعه نمونه"), tok["hqhr"])
assert s == 200 and all(c["company"] == "شرکت زیرمجموعه نمونه" for c in d["data"]["companies"])
s, d = call("GET", "/reports/decision_deadline?from_date=2020-01-01&to_date=2030-01-01", tok["hqhr"])
assert s == 200 and d["period"]["label"].startswith("از 2020-01-01")
ok("فیلتر شرکت + بازه زمانی اعمال و در پوشه گزارش منعکس می‌شود")

s, d = call("GET", "/reports/stage_dwell", tok["company"])
assert len(d["data"]["companies"]) == 1 and d["data"]["companies"][0]["company"] == "شرکت زیرمجموعه نمونه"
ok("شرکت فقط داده سازمان خودش را می‌بیند")

print("== مدیریت کاربران (فقط ADMIN)")
s, _ = call("GET", "/admin/users", tok["company"])
assert s == 403
s, d = call("GET", "/admin/users", tok["admin"])
assert s == 200 and len(d) >= 7
ok("دسترسی مدیریت کاربران فقط برای مدیر سامانه")

s, d = call("POST", "/admin/users", tok["admin"], {
    "username": "company2", "password": "secret123", "full_name": "کارشناس جذب شرکت دوم",
    "role": "COMPANY", "org_name": "شرکت پتروشیمی زیرمجموعه",
})
assert s == 200 and d["role"] == "COMPANY", d
uid = d["id"]
ok("ایجاد کاربر جدید در نقش «شرکت» با سازمان مشخص")

s, d = call("POST", "/auth/login", None, {"username": "company2", "password": "secret123"})
assert s == 200
tok2 = d["token"]
ok("کاربر جدید می‌تواند وارد شود")

s, d = call("GET", "/reports/stage_dwell", tok2)
assert s == 200
s, d = call("GET", "/org/summary", tok2)
assert all(o["org_name"] == "شرکت پتروشیمی زیرمجموعه" for o in d["orgs"])
ok("کاربر جدید فقط تشکیلات سازمان خودش را می‌بیند (سطح دسترسی سازمانی)")

s, d = call("POST", "/admin/users", tok["admin"], {"username": "company2", "password": "x12345", "full_name": "تکراری", "role": "TCG"})
assert s in (400, 422)
s, d = call("POST", "/admin/users", tok["admin"], {"username": "weak1", "password": "123", "full_name": "x", "role": "TCG"})
assert s in (400, 422)
ok("نام کاربری تکراری و رمز ضعیف رد می‌شود")

s, d = call("PATCH", f"/admin/users/{uid}", tok["admin"], {"is_active": False})
assert s == 200 and d["is_active"] is False
s, d = call("POST", "/auth/login", None, {"username": "company2", "password": "secret123"})
assert s == 401
ok("غیرفعال‌سازی کاربر → ورود بلاک می‌شود")

me = [u for u in call("GET", "/admin/users", tok["admin"])[1] if u["username"] == "admin"][0]
s, d = call("PATCH", f"/admin/users/{me['id']}", tok["admin"], {"is_active": False})
assert s in (400, 422)
s, d = call("PATCH", f"/admin/users/{me['id']}", tok["admin"], {"role": "TCG"})
assert s in (400, 422)
ok("غیرفعال‌سازی/تنزل نقش خود توسط مدیر مسدود است (جلوگیری از قفل شدن)")

print("== تشکیلات: درخت، ویرایش، نیروها")
s, d = call("GET", "/org/tree", tok["hqhr"])
assert s == 200 and len(d["roots"]) >= 2 and d["can_edit"] is True
root1 = [r for r in d["roots"] if r["name"] == "شرکت زیرمجموعه نمونه"][0]
dep = [c for c in root1["children"] if c["name"] == "معاونت تولید"][0]
assert dep["children"], "معاونت تولید باید زیرمجموعه داشته باشد"
ok(f"درخت تشکیلاتی {len(d['roots'])} ریشه با زیرمجموعه‌های واقعی")

s, d = call("GET", "/org/tree", tok["tcg"])
assert s == 200 and d["employees_visible"] is False and d["can_edit"] is False
s, d = call("GET", "/org/employees", tok["tcg"])
assert s == 403
ok("TCG/حراست/گزینش: نمای ساختاری بدون اطلاعات شخصی نیروها")

s, d = call("POST", "/org/units", tok["company"], {
    "parent_id": dep["id"], "name": "اداره آزمایشی تست", "code": "ORG-TST", "unit_type": "UNIT", "authorized_headcount": 3})
assert s == 200, d
new_unit = d["id"]
s, d = call("POST", "/org/units", tok["tcg"], {"parent_id": dep["id"], "name": "x", "unit_type": "UNIT"})
assert s == 403
ok("شرکت زیرمجموعه تعریف کرد؛ TCG ویرایش تشکیلات را ندارد")

s, d = call("POST", "/org/employees", tok["company"], {
    "full_name": "کارمند تست واحد", "personnel_code": "99999", "org_unit_id": new_unit,
    "employment_type": "OFFICIAL", "status": "ACTIVE", "hire_date": "1404/05/01"})
assert s == 200, d
emp_id = d["id"]
s, d = call("GET", "/org/units/" + str(new_unit), tok["company"])
assert d["stats"]["employees_active"] == 1 and d["stats"]["authorized"] == 3
ok("ثبت نیرو در واحد جدید + محاسبه صحیح ظرفیت/خلص")

s, d = call("DELETE", "/org/units/" + str(new_unit), tok["company"])
assert s == 400, "حذف واحد دارای نیرو باید رد شود"
s, d = call("DELETE", "/org/employees/" + str(emp_id), tok["company"])
assert s == 200
s, d = call("DELETE", "/org/units/" + str(new_unit), tok["company"])
assert s == 200
ok("قواعد حذف: واحد دارای نیرو قابل حذف نیست؛ پس از خالی شدن حذف می‌شود")

s, d = call("GET", "/org/summary", tok["hqhr"])
orgs = {o["org_name"]: o for o in d["orgs"]}
assert orgs["شرکت زیرمجموعه نمونه"]["vacancy"] > 0
assert orgs["شرکت زیرمجموعه نمونه"]["fill_pct"] >= 90, orgs["شرکت زیرمجموعه نمونه"]
assert orgs["شرکت پتروشیمی زیرمجموعه"]["fill_pct"] >= 90, orgs["شرکت پتروشیمی زیرمجموعه"]
assert len(d["top_vacancy_units"]) > 0 and d["hire_trend"]
ok(f"تحلیل منابع انسانی: پرشدن ≥۹۰٪ هر دو شرکت + کمبود جزئی واقع‌نما + روند جذب")

print("== واکشی کارسنجی")
s, d = call("GET", "/org/karsanji-sync", tok["hqhr"])
assert s == 200 and d["status"] == "ok" and len(d["orgs"]) >= 2
assert all(o["fill_pct"] >= 90 for o in d["orgs"])
s, d = call("GET", "/org/karsanji-sync", tok["security"])
assert s == 403
ok("کارسنجی: واکشی کمبود نیرو با پرشدن ≥۹۰٪ + مسدود برای حراست")

print("== دریل‌دان گزارش‌ها (لایه ۲ و ۳)")
s, d = call("GET", "/reports/stage_dwell/drill?key=stage&value=SUBMITTED", tok["hqhr"])
assert s == 200 and d["rows"], d
row = d["rows"][0]
assert row["request_no"].startswith("RQ-") and "days_in_stage" in row and row["request_id"]
ok(f"لایه ۲ توقف پرونده‌ها: {len(d['rows'])} پرونده در مرحله انتخابی با روزهای توقف")

s, d = call("GET", "/reports/decision_deadline/drill?key=bucket&value=on_time", tok["hqhr"])
assert s == 200 and len(d["rows"]) >= 6 and d["rows"][0]["decided_at"] != "—"
s, d = call("GET", "/reports/decision_deadline/drill?key=bucket&value=returned", tok["hqhr"])
assert s == 200 and len(d["rows"]) >= 1
ok("لایه ۲ مهلت تعیین‌تکلیف: تفکیک در-مهلت و عودت")

s, d = call("GET", "/reports/funnel/drill?key=step&value=HIRED", tok["hqhr"])
assert s == 200 and len(d["rows"]) >= 3 and d["rows"][0]["full_name"]
s, d = call("GET", "/reports/funnel/drill?key=step&value=HIRED", tok["security"])
assert s == 200 and d["rows"] and "full_name" not in d["columns"], "نقش محدود فقط شمارش تجمیعی می‌بیند"
ok("لایه ۲ قیف جذب: فهرست متقاضیان برای دسترسی کامل + فقط شمارش برای نقش محدود")

s, d = call("GET", "/reports/pending_checks/drill?key=queue&value=security", tok["hqhr"])
assert s == 200 and d["rows"] and "full_name" not in d["columns"]
assert all("awaiting_count" in r for r in d["rows"])
ok("لایه ۲ صف حراست: شمارش به تفکیک پرونده بدون اطلاعات شخصی")

s, d = call("GET", "/reports/integrations/drill?key=discrepancy&value=D-02", tok["hqhr"])
assert s == 200 and len(d["rows"]) >= 1
s, d = call("GET", "/reports/integrations/drill?key=discrepancy&value=D-05", tok["hqhr"])
assert s == 200 and len(d["rows"]) >= 2 and d["rows"][0]["error_text"]
ok("لایه ۲ مغایرت‌ها: پرونده‌های D-02 + تراکنش‌های ناموفق D-05")

s, d = call("GET", "/reports/stage_dwell/drill?key=stage&value=SUBMITTED", tok["security"])
assert s == 403
ok("دریل‌دان گزارش‌های محرمانه برای نقش محدود مسدود است")

s, d = call("GET", "/reports/stage_dwell/drill?key=stage&value=SUBMITTED", tok["hqhr"])
rid_ = d["rows"][0].get("request_id") if d.get("rows") else None
assert rid_, "ردیف دریل باید شناسه پرونده برای لایه ۳ داشته باشد"
s, d = call("GET", "/requests/" + str(rid_), tok["hqhr"])
assert s == 200 and d.get("logs"), "لایه ۳: جزئیات و تاریخچه پرونده"
ok("لایه ۳: جزئیات کامل پرونده + تاریخچه گردش کار برای دریل‌دان")

print(f"\n✅ ALL {PASS} CHECKS PASSED — reports/admin/org verified at {BASE}")
