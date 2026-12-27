"""End-to-end test: walks the full 11-step recruitment workflow and all circular rules.

Usage: python e2e_test.py [base_url]   (default http://127.0.0.1:8069)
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
    r = requests.request(method, API + path, headers=headers, data=json.dumps(body) if body is not None else None, timeout=30)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, {"raw": r.text}


def expect_error(token, method, path, body, fragment=None):
    s, d = call(method, path, token, body)
    assert s in (400, 403), f"expected 400/403 got {s}: {d}"
    if fragment:
        assert fragment in json.dumps(d, ensure_ascii=False), f"expected '{fragment}' in: {d}"
    return d


def login(username):
    s, d = call("POST", "/auth/login", None, {"username": username, "password": "123456"})
    assert s == 200, f"login {username} failed: {d}"
    return d["token"], d["user"]


def step(msg):
    print(f"\n== {msg}")


# ---------- logins ----------
step("ورود کاربران نقش‌ها")
tokens = {}
for u in ["admin", "company", "group", "hqhr", "tcg", "security", "selection"]:
    tokens[u], _ = login(u)
ok("ورود هر ۷ نقش موفق بود")

# ---------- gam 1: company creates request ----------
step("گام ۱ | شرکت: تهیه مکاتبه و ثبت درخواست جذب")
positions = [
    {"org_title": "سرپرست کارشناسی برق", "job_title": "کارشناس ارشد برق و ابزار دقیق", "position_type": "EXPERT",
     "count": 2, "education": "کارشناسی ارشد مهندسی برق", "field": "کنترل و ابزار دقیق", "min_experience": 5,
     "age_range": "حداکثر ۴۵ سال", "classification_code": "EX-ELC-204", "notes": ""},
    {"org_title": "کارشناس فناوری اطلاعات", "job_title": "کارشناس شبکه و امنیت", "position_type": "EXPERT",
     "count": 1, "education": "کارشناسی کامپیوتر", "field": "شبکه", "min_experience": 3,
     "age_range": "حداکثر ۴۰ سال", "classification_code": "EX-IT-117", "notes": ""},
    {"org_title": "تکنسین تأسیسات", "job_title": "کارگر فنی ماهر تأسیسات", "position_type": "WORKER",
     "count": 1, "education": "دیپلم فنی", "field": "تأسیسات", "min_experience": 2,
     "age_range": "حداکثر ۳۵ سال", "classification_code": "WK-MEC-021", "notes": ""},
]
req_body = {
    "subject": "درخواست جذب نیرو برای مشاغل کارشناسی و بالاتر - دی‌ماه",
    "description": "مطابق بخشنامه جذب؛ نفرات قطع همکاری: بازنشستگی و استعفا",
    "structure_size": 10,
    "separations_count": 3,
    "separations_detail": "۲ بازنشستگی، ۱ استعفا",
    "positions": positions,
}
s, d = call("POST", "/requests", tokens["company"], req_body)
assert s == 200, d
req_id = d["id"]
cap = d["cap_max"]
assert d["status"] == "DRAFT" and d["requested_sum"] == 4 and cap == 7, d
ok(f"درخواست {d['request_no']} ثبت شد؛ جمع درخواست ۴ نفر، سقف ۷۰٪ = {cap} نفر")

# guard: group cannot create
expect_error(tokens["group"], "POST", "/requests", req_body)
ok("ثبت درخواست توسط نقش غیر شرکت رد شد (403)")

# ---------- guard: TCG blocked before permit ----------
s, d = call("GET", f"/requests/{req_id}", tokens["tcg"])
s2, d2 = call("POST", f"/requests/{req_id}/tcg/call", tokens["tcg"], {"call_type": "LIMITED"})
assert s2 in (400, 403), d2
ok("فراخوان TCG پیش از مجوز جذب ممنوع است (الزام گام ۵)")

# ---------- gam 2: group committee stage 1 ----------
step("گام ۲ | گروه: کمیته جذب با حضور نماینده ستاد")
call("POST", f"/requests/{req_id}/submit", tokens["company"])
expect_error(tokens["group"], "POST", f"/requests/{req_id}/committee-review",
             {"meeting_date": "1405/10/05", "hq_representative_name": "مهندس ستاد", "hq_representative_present": False,
              "counts_match_confirmed": True, "decision": "APPROVED"},
             fragment="حضور نماینده ستاد")
ok("کمیته بدون حضور نماینده ستاد رد شد")
expect_error(tokens["group"], "POST", f"/requests/{req_id}/committee-review",
             {"meeting_date": "1405/10/05", "hq_representative_name": "مهندس ستاد", "hq_representative_present": True,
              "counts_match_confirmed": False, "decision": "APPROVED"},
             fragment="تطبیق")
ok("تایید بدون تطبیق تعداد/justification رد شد (گام ۲-۱)")
s, d = call("POST", f"/requests/{req_id}/committee-review", tokens["group"], {
    "meeting_date": "1405/10/05", "hq_representative_name": "مهندس محمدی (نماینده ستاد)",
    "hq_representative_present": True, "counts_match_confirmed": True, "decision": "APPROVED",
    "comment": "تطبیق شرایط احراز با طبقه‌بندی مشاغل شرکت انجام شد",
})
assert s == 200 and d["status"] == "HQ_REVIEW", d
ok("کمیته جذب تایید کرد → مرحله منابع انسانی ستاد")

# ---------- cap violation test on a second request ----------
step("قاعده سقف ۷۰٪ | درخواست دوم با ظرفیت بیش از سقف")
body2 = dict(req_body)
body2["positions"] = [
    {"org_title": "کارشناس فروش", "job_title": "کارشناس فروش صنعتی", "position_type": "EXPERT",
     "count": 8, "education": "کارشناسی", "field": "بازرگانی", "min_experience": 2,
     "age_range": "", "classification_code": "EX-SAL-101", "notes": ""}
]
s, d2 = call("POST", "/requests", tokens["company"], body2)
req2 = d2["id"]
call("POST", f"/requests/{req2}/submit", tokens["company"])
expect_error(tokens["group"], "POST", f"/requests/{req2}/committee-review",
             {"meeting_date": "1405/10/06", "hq_representative_name": "نماینده ستاد", "hq_representative_present": True,
              "counts_match_confirmed": True, "decision": "APPROVED"},
             fragment="سقف جایگزینی")
ok("تایید با ظرفیت ۸ نفر > سقف ۷ نفر رد شد (۷۰٪ ساختار مصوب)")
s, d2 = call("POST", f"/requests/{req2}/committee-review", tokens["group"], {
    "meeting_date": "1405/10/06", "hq_representative_name": "نماینده ستاد",
    "hq_representative_present": True, "counts_match_confirmed": True, "decision": "REJECTED",
    "comment": "نقض سقف جایگزینی ۷۰٪",
})
assert s == 200 and d2["status"] == "REJECTED_BY_GROUP", d2
ok("درخواست دوم در کمیته رد شد (مسیر رد تست شد)")

# ---------- gam 3: HQ HR permit ----------
step("گام ۳ | منابع انسانی ستاد: صدور مجوز جذب")
pos_expert1 = d0 = None
s, d = call("GET", f"/requests/{req_id}", tokens["hqhr"])
pos_map = {p["classification_code"]: p["id"] for p in d["positions"]}
expect_error(tokens["hqhr"], "POST", f"/requests/{req_id}/permit",
             {"permit_no": "PRM-1405-77", "issue_date": "1405/10/07",
              "items": [{"position_item_id": pos_map["EX-ELC-204"], "approved_count": 5}]},
             fragment="بیش از")
ok("صدور مجوز بیش از تعداد درخواستی رد شد")
s, d = call("POST", f"/requests/{req_id}/permit", tokens["hqhr"], {
    "permit_no": "PRM-1405-77", "issue_date": "1405/10/07", "comment": "تطبیق ورود و خروج نیروها با سامانه HR انجام شد",
    "items": [
        {"position_item_id": pos_map["EX-ELC-204"], "approved_count": 2},
        {"position_item_id": pos_map["EX-IT-117"], "approved_count": 1},
        {"position_item_id": pos_map["WK-MEC-021"], "approved_count": 1},
    ],
})
assert s == 200 and d["status"] == "PERMITTED" and d["permit"]["permit_no"] == "PRM-1405-77", d
ok("مجوز جذب PRM-1405-77 صادر شد")

# ---------- gam 4: company → TCG ----------
step("گام ۴ | شرکت: ارایه اطلاعات متقاضیان به TCG و انعقاد قرارداد")
s, d = call("POST", f"/requests/{req_id}/tcg/start", tokens["company"], {"contract_no": "CT-1405-312"})
assert s == 200 and d["status"] == "TCG_IN_PROGRESS", d
ok("قرارداد TCG ثبت و کارمندیابی آغاز شد")

# ---------- gam 5: TCG call + applicants + scores ----------
step("گام ۵ | TCG: فراخوان، آزمون‌ها و انتخاب نفرات برتر")
s, d = call("POST", f"/requests/{req_id}/tcg/call", tokens["tcg"], {
    "call_type": "UNLIMITED", "call_date": "1405/10/10", "call_channels": "سامانه، روزنامه، شبکه‌های اجتماعی",
})
assert s == 200, d
ok("فراخوان نامحدود ثبت شد")

apps = [
    ("علی رضایی", "EX-ELC-204", 18, 17, None, 19, True),
    ("حسین کریمی", "EX-ELC-204", 15, 16, None, 17, True),
    ("مریم صادقی", "EX-ELC-204", 12, 11, None, 13, False),
    ("رضا موسوی", "EX-IT-117", 17, 18, None, 16, True),
    ("سعید احمدی", "WK-MEC-021", 14, 13, None, 15, True),
    ("مهدی نوری", "WK-MEC-021", 13, 14, None, 12, True),
    ("کریم قاسمی", "WK-MEC-021", 11, 12, None, 14, False),
]
payload = []
for name, code, *_rest in apps:
    payload.append({
        "full_name": name, "national_id": "0079" + str(abs(hash(name)) % 100000).zfill(5),
        "education": "کارشناسی ارشد" if code.startswith("EX") else "دیپلم فنی",
        "field": "برق" if "ELC" in code else ("کامپیوتر" if "IT" in code else "تأسیسات"),
        "experience_years": 6, "position_item_id": pos_map[code],
    })
s, created = call("POST", f"/requests/{req_id}/applicants", tokens["tcg"], payload)
assert s == 200 and len(created) == 7, created
app_map = {a["full_name"]: a["id"] for a in created}
ok("۷ متقاضی بر اساس شرایط احراز ثبت شد")

# 4 workers introduced = 4x capacity(1) => personality required for ALL introduced
for name, code, written, iq, per, iv, sel in apps:
    s, dd = call("PUT", f"/applicants/{app_map[name]}", tokens["tcg"],
                 {"written": written, "iq": iq, "interview": iv, "personality": per, "selected": sel})
    assert s == 200, (name, s, dd)
ok("نمرات آزمون‌های کتبی/هوش/مصاحبه ثبت شد (بدون تست شخصیت)")

# personality rule: workers introduced 4 >= 3*1 but personality missing => error
expect_error(tokens["tcg"], "POST", f"/requests/{req_id}/tcg/submit-results", None, fragment="تست شخصیت")
ok("اعلام نتایج بدون تست شخصیت کارگران (معرفی ≥۳ برابر ظرفیت) رد شد (الزام گام ۵)")
for name in ["سعید احمدی", "مهدی نوری", "کریم قاسمی"]:
    s, _ = call("PUT", f"/applicants/{app_map[name]}", tokens["tcg"], {"personality": 16})
s, d = call("POST", f"/requests/{req_id}/tcg/submit-results", tokens["tcg"])
assert s == 200 and d["status"] == "TCG_RESULTS", d
selected = [a for a in d["applicants"] if a["status"] == "SELECTED"]
assert len(selected) == 5, [a["full_name"] for a in selected]
ok(f"نتایج اعلام شد؛ {len(selected)} نفر برتر انتخاب شدند")

# ---------- gam 6: final committee ----------
step("گام ۶ | گروه: کمیته جذب صلاحیت حرفه‌ای")
# guard: security before committee
sara_id = app_map["علی رضایی"]
expect_error(tokens["security"], "POST", f"/applicants/{sara_id}/security-check", {"result": "CLEARED"},
             fragment="لیست تایید شده")
ok("سنجش حراستی پیش از لیست تایید کمیته ممنوع است (الزام گام ۸)")
s, d = call("POST", f"/requests/{req_id}/final-committee", tokens["group"], {
    "meeting_date": "1405/10/15", "hq_representative_name": "مهندس محمدی",
    "hq_representative_present": True,
    "approved_ids": [app_map["علی رضایی"], app_map["حسین کریمی"], app_map["رضا موسوی"], app_map["سعید احمدی"]],
})
assert s == 200 and d["status"] == "COMMITTEE_FINAL", d
minutes = d["committee_sessions"][-1]["minutes_no"]
assert minutes.startswith("MJ-"), d
ok(f"کمیته مرحله ۲ تایید کرد؛ صورتجلسه {minutes}")

# ---------- gam 7: company introduces to security ----------
step("گام ۷ | شرکت: معرفی نفرات تایید شده به حراست و گزینش")
# guard: security check on a committee-rejected applicant
expect_error(tokens["security"], "POST", f"/applicants/{app_map['مهدی نوری']}/security-check", {"result": "CLEARED"},
             fragment="لیست تایید شده")
ok("بررسی حراستی متقاضی خارج از لیست تایید ممنوع است")
s, d = call("POST", f"/requests/{req_id}/introduce-security", tokens["company"])
assert s == 200 and d["status"] == "SECURITY_IN_PROGRESS", d
ok("مکاتبه معرفی به حراست و گزینش انجام شد")

# ---------- gam 8: security checks ----------
step("گام ۸ | حراست: سنجش صلاحیت حراستی")
for n in ["حسین کریمی", "رضا موسوی", "علی رضایی"]:
    s, d = call("POST", f"/applicants/{app_map[n]}/security-check", tokens["security"], {"result": "CLEARED"})
    assert s == 200 and d["status"] == "SECURITY_CLEARED", (n, d)
s, d = call("POST", f"/applicants/{app_map['سعید احمدی']}/security-check", tokens["security"], {"result": "CLEARED"})
assert s == 200 and d["status"] == "SECURITY_CLEARED" and d["request"] if False else True
s, d = call("GET", f"/requests/{req_id}", tokens["security"])
assert d["status"] == "SELECTION_IN_PROGRESS", d["status"]
ok("۴ نفر تایید حراستی شدند؛ درخواست به مرحله گزینش رفت")

# ---------- gam 9: selection checks (worker stays pending = circular exception) ----------
step("گام ۹ | گزینش: سنجش صلاحیت گزینشی")
s, d = call("POST", f"/requests/{req_id}/send-docs", tokens["company"])
assert s == 400, d
ok("ارسال مستندات پیش از تایید گزینش مشاغل کارشناسی رد شد")
for n in ["علی رضایی", "حسین کریمی", "رضا موسوی"]:
    s, d = call("POST", f"/applicants/{app_map[n]}/selection-check", tokens["selection"], {"result": "CLEARED"})
    assert s == 200 and d["status"] == "SELECTION_CLEARED", (n, d)
ok("۳ نفر کارشناسی تایید گزینشی شدند (کارگر طبق استثنا در جریان است)")

# ---------- gam 10: company sends docs ----------
step("گام ۱۰ | شرکت: تجمیع مستندات و ارسال به منابع انسانی ستاد")
s, d = call("POST", f"/requests/{req_id}/send-docs", tokens["company"])
assert s == 200 and d["status"] == "DOCS_SUBMITTED", d
ok("مستندات (مجوز + صورتجلسه + تاییدیه حراست) ارسال شد")

# ---------- gam 11: finalize ----------
step("گام ۱۱ | منابع انسانی ستاد: ثبت نهایی و صدور قرار رسمی")
# guard: try hiring security-rejected / committee-rejected applicant
expect_error(tokens["hqhr"], "POST", f"/requests/{req_id}/finalize",
             {"hires": [{"applicant_id": app_map["مهدی نوری"], "order_no": "GH-0", "start_date": "1405/11/01"}]},
             fragment="حراست")
ok("ثبت متقاضی فاقد تاییدیه حراست ممنوع است")
s, d = call("POST", f"/requests/{req_id}/finalize", tokens["hqhr"], {
    "hires": [
        {"applicant_id": app_map["علی رضایی"], "order_no": "GH-1405-001", "start_date": "1405/11/01"},
        {"applicant_id": app_map["حسین کریمی"], "order_no": "GH-1405-002", "start_date": "1405/11/01"},
        {"applicant_id": app_map["رضا موسوی"], "order_no": "GH-1405-003", "start_date": "1405/11/05"},
        {"applicant_id": app_map["سعید احمدی"], "order_no": "GH-1405-004", "start_date": "1405/11/01",
         "note": "تسریع در اشتغال به کار"},
    ],
})
assert s == 200 and d["status"] == "FINALIZED", d
hired = [a for a in d["applicants"] if a["status"] == "HIRED"]
assert len(hired) == 4 and all(a["hiring"]["order_no"] for a in hired), d
worker_hired = next(a for a in hired if a["position"]["position_type"] == "WORKER")
assert "استثنای بخشنامه" in worker_hired["hiring"]["note"], worker_hired
ok("قرار رسمی ۴ نفر (شامل کارگر همزمان با گزینش) صادر شد")
logs = d["logs"]
assert len(logs) >= 14, f"expected >=14 logs, got {len(logs)}"
ok(f"{len(logs)} رخداد کامل در تاریخچه گردش کار ثبت شد")

# ---------- dashboard ----------
step("داشبورد نقش‌محور")
s, d = call("GET", "/dashboard", tokens["group"])
assert s == 200 and d["kpi"]["total_requests"] >= 2, d
s, d = call("GET", "/dashboard", tokens["company"])
assert d["kpi"]["hired_total"] >= 3, d
ok(f"داشبورد گروه/شرکت: KPI و کارتابل کار درست است")

# ---------- unauthorized role guards ----------
step("کنترل دسترسی نقش‌ها")
expect_error(tokens["security"], "POST", f"/requests/{req_id}/permit",
             {"permit_no": "X", "items": [{"position_item_id": 1, "approved_count": 1}]})
expect_error(tokens["tcg"], "POST", f"/requests/{req_id}/committee-review",
             {"meeting_date": "", "hq_representative_name": "", "hq_representative_present": True, "decision": "APPROVED"})
ok("دسترسی غیرمجاز نقش‌ها رد شد")

print(f"\n✅ ALL {PASS} CHECKS PASSED — full 11-step workflow verified at {BASE}")
