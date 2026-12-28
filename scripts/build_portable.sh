#!/usr/bin/env bash
# ساخت نسخه پرتیبل ویندوزی v1.0.1 — ضدخطا:
#  - launcher پایتونی با sys.path صریح + smoke-test استارتاپ با پیام فارسی
#  - افزودن colorama (وابستگی شرطی ویندوز که pip روی لینوکس نمی‌بیند)
#  - حذف __pycache__ / bin / *.pyc (کاهش سطح خطای استخراج)
#  - اعتبارسنجی چندلایه: ممیزی وابستگی + استخراج آزمایشی zip + ممیزی مجدد روی نسخه استخراج‌شده
# خروجی: /home/z/my-project/download/SazmandehiSetad-Portable-v1.0.9.zip
set -e
ROOT=/home/z/my-project/download/recruitment-system
OUT=/tmp/portable/SazmandehiSetad-Portable
PYVER=3.12.8
VER=1.0.9

rm -rf /tmp/portable && mkdir -p "$OUT"

echo "== 1) دانلود Python embeddable $PYVER (Windows amd64)"
curl -sL -o /tmp/py-embed.zip "https://www.python.org/ftp/python/$PYVER/python-$PYVER-embed-amd64.zip"
mkdir -p "$OUT/python"
unzip -q /tmp/py-embed.zip -d "$OUT/python"

echo "== 2) نصب wheels ویندوزی (استخراج‌شده) + colorama برای ویندوز"
mkdir -p "$OUT/python/Lib/site-packages"
pip install --target "$OUT/python/Lib/site-packages" \
  --platform win_amd64 --python-version 3.12 --implementation cp --only-binary=:all: \
  "fastapi==0.128.0" "uvicorn==0.44.0" "sqlalchemy==2.1.10" "pydantic==2.12.5" "colorama" \
  > /tmp/pip-dl.log 2>&1

echo "== 3) پاکسازی زائد (کاهش تعداد فایل برای استخراج مطمئن‌تر)"
find "$OUT/python/Lib/site-packages" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
find "$OUT/python/Lib/site-packages" -name "*.pyc" -delete 2>/dev/null || true
rm -rf "$OUT/python/Lib/site-packages/bin" 2>/dev/null || true

echo "== 4) تنظیم python312._pth"
cat > "$OUT/python/python312._pth" <<'EOF'
python312.zip
.
Lib/site-packages
import site
EOF

echo "== 5) کپی کد سامانه (بک‌اند + فرانت build شده)"
mkdir -p "$OUT/data"
cp -r "$ROOT/backend/app" "$OUT/app"
find "$OUT/app" -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
ls "$OUT/app/static/index.html" >/dev/null && echo "   static OK"

echo "== 5.5) اعتبارسنجی: هر فایلی که index.html ارجاع می‌دهد باید واقعاً موجود باشد"
python3 - "$OUT" <<'PYEOF'
import re, os, sys
out = sys.argv[1]
html = open(os.path.join(out, "app/static/index.html"), encoding="utf-8").read()
refs = re.findall(r'(?:src|href)="(/assets/[^"]+)"', html)
assert refs, "no /assets/ refs found in index.html"
missing = [r for r in refs if not os.path.exists(os.path.join(out, "app/static", r.lstrip("/")))]
assert not missing, f"MISSING static assets referenced by index.html: {missing}"
# باندل زائد = هر فایل assets که ارجاع نشده (از build قبلی مانده)
stale = [f for f in os.listdir(os.path.join(out, "app/static/assets"))
         if ("/assets/" + f) not in refs]
assert not stale, f"STALE bundles not referenced by index.html: {stale}"
print("   static refs OK:", ", ".join(os.path.basename(r) for r in refs), "| no stale bundles")
PYEOF

echo "== 6) launcher خودتشخیص (smoke-test استارتاپ + باز شدن خودکار مرورگر)"
python3 - "$OUT" <<'PYEOF'
import os, sys
out = sys.argv[1]

launcher = '''import os, sys, threading, time, webbrowser

ROOT = os.path.dirname(os.path.abspath(__file__))
SP = os.path.join(ROOT, "python", "Lib", "site-packages")
# درج صریح مسیرها — مستقل از تنظیمات python312._pth
for p in (ROOT, SP):
    if p not in sys.path:
        sys.path.insert(0, p)

REQUIRED = ["fastapi", "uvicorn", "sqlalchemy", "pydantic", "pydantic_core",
            "starlette", "anyio", "click", "h11", "idna", "colorama", "typing_extensions"]

missing = []
for name in REQUIRED:
    try:
        __import__(name)
    except Exception as exc:
        missing.append(f"  - {name}: {exc.__class__.__name__}: {exc}")

try:
    import app.main  # تست import خود برنامه (با ROOT در sys.path)
except Exception as exc:
    missing.append(f"  - app.main: {exc.__class__.__name__}: {exc}")

if missing:
    print("=" * 62)
    print("[X] بارگذاری برخی ماژول‌ها ناموفق بود:")
    print("\\n".join(missing))
    print("=" * 62)
    print("این یعنی استخراج فایل‌ها ناقص بوده است. راهکار:")
    print("  1) پوشه فعلی را کامل حذف کنید.")
    print("  2) فایل zip را دوباره Extract کنید - ترجیحا در مسیر کوتاه مثل C:\\\\Sazmandehi")
    print("  3) اگر آنتی‌ویروس/Defender فایل‌ها را گرفت، پوشه را در استثناها بگذارید.")
    print("=" * 62)
    try:
        input("برای بستن این پنجره Enter بزنید...")
    except EOFError:
        pass
    sys.exit(1)

import uvicorn, socket

URL = "http://127.0.0.1:8069"
# bind روی همه کارت‌های شبکه — دسترسی کلاینت‌ها از LAN/اینترنت (مثلاً http://188.212.96.235:8069)
ips = []
try:
    for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
        ip = info[4][0]
        if ip not in ("127.0.0.1",) and ip not in ips:
            ips.append(ip)
except Exception:
    pass
print("=" * 62)
print("  سامانه هوشمند مدیریت فرآیند جذب کارکنان - نسخه پرتیبل")
print("  این سیستم:", URL)
for ip in ips:
    print("  در شبکه:", f"http://{ip}:8069")
print("  >> دسترسی کلاینت‌ها: http://188.212.96.235:8069 (IP سرور) + پورت 8069 باز در فایروال")
print("  برای خاموش کردن: همین پنجره را ببندید یا Ctrl+C بزنید.")
print("=" * 62)
threading.Timer(2.0, lambda: webbrowser.open(URL)).start()
try:
    uvicorn.run("app.main:app", host="0.0.0.0", port=8069, log_level="info")
except KeyboardInterrupt:
    pass
except Exception as exc:
    print("[X] خطا در اجرای سرور:", exc)
    print("    اگر پیغام مربوط به اشغال بودن پورت 8069 است، آن برنامه را ببندید و دوباره اجرا کنید.")
    try:
        input("برای بستن Enter بزنید...")
    except EOFError:
        pass
'''
with open(os.path.join(out, "run_server.py"), "w", encoding="utf-8", newline="\n") as f:
    f.write(launcher)

start_bat = '''@echo off
chcp 65001 >nul
title SazmandehiSetad - Portable
cd /d "%~dp0"
"python\\python.exe" run_server.py
echo.
pause
'''
with open(os.path.join(out, "start.bat"), "w", encoding="utf-8", newline="\r\n") as f:
    f.write(start_bat)

readme = """سامانه هوشمند مدیریت فرآیند جذب کارکنان — نسخه پرتیبل v1.0.9 (ویندوز)
=====================================================================

بدون نیاز به نصب پایتون، PyCharm یا اینترنت. همه چیز داخل همین پوشه است.

اجرا:
  1) فایل zip را Extract کنید — ترجیحاً در مسیر کوتاه مثل C:\\Sazmandehi
     (استخراج در مسیرهای خیلی عمیق مثل Downloads می‌تواند ناقص انجام شود)
  2) روی start.bat دوبار کلیک کنید.
     اگر ویندوز SmartScreen نشان داد: More info را بزنید و Run anyway را انتخاب کنید.
  3) مرورگر به‌صورت خودکار روی http://127.0.0.1:8069 باز می‌شود.
     اگر باز نشد، دستی http://127.0.0.1:8069 را باز کنید.

حساب‌های نمونه (رمز همه: 123456):
  company  = شرکت              | group     = گروه (کمیته جذب)
  hqhr     = منابع انسانی ستاد | tcg       = مشاوران تدبیر (TCG)
  security = حراست             | selection = گزینش
  admin    = مدیر سامانه

اپلیکیشن موبایل اندروید (داخل همین پکیج):
  • فایل SazmandehiSetad-Mobile-v1.0.1.apk در پوشه app\static\downloads قرار دارد.
  • دانلود از خود سرور (بدون وابستگی به سیستم دیگر):
      http://188.212.96.235:8069/api/mobile/apk
  • صفحه فرود و صفحه ورود سامانه هم دکمه دانلود با QR دارند؛ موبایل با اسکن QR مستقیم دانلود می‌کند.

دسترسی کلاینت‌ها از شبکه (سرور مرکزی):
  • این نسخه روی همه کارت‌های شبکه اجرا می‌شود (0.0.0.0:8069).
  • کلاینت‌ها با آدرس سرور وارد می‌شوند، مثلاً: http://188.212.96.235:8069
  • لازمه: پورت 8069 در فایروال ویندوز باز باشد (PowerShell به‌صورت Administrator):
      New-NetFirewallRule -DisplayName "Allow TCP 8069" -Direction Inbound `
        -Protocol TCP -LocalPort 8069 -Action Allow -Profile Any
  • اپ اندروید نیز به‌صورت پیش‌فرض به همین آدرس وصل می‌شود.
  • اجرای خودکار پس از ری‌استارت سرور (PowerShell به‌صورت Administrator):
      schtasks /create /tn "SazmandehiSetad" /tr "C:\Sazmandehi\start.bat" /sc onstart /ru SYSTEM /rl HIGHEST

عیب‌یابی:
  • اگر پنجره سیاه، پیام «[X] بارگذاری برخی ماژول‌ها ناموفق بود» داد:
    استخراج ناقص بوده — پوشه را کامل حذف و دوباره در مسیر کوتاه Extract کنید.
  • اگر پیغام اشغال بودن پورت 8069 داد: برنامه دیگری از سامانه باز است؛ آن را ببندید.
  • دیتابیس: فایل data/recruitment.db — پشتیبان‌گیری = کپی همان فایل.
    برای شروع دموی تمیز، آن فایل را حذف کنید و start.bat را دوباره اجرا کنید.
  • خروجی API: http://127.0.0.1:8069/api/docs
"""
with open(os.path.join(out, "READ-ME.txt"), "w", encoding="utf-8", newline="\r\n") as f:
    f.write(readme)
print("run_server.py / start.bat / READ-ME.txt written")
PYEOF

echo "== 7) اعتبارسنجی داخل بسته (ممیزی + وجود فایل‌های کلیدی)"
python3 /home/z/my-project/scripts/audit_wheels.py "$OUT/python/Lib/site-packages"
python3 - <<'PYEOF'
import glob, os
sp = "/tmp/portable/SazmandehiSetad-Portable/python/Lib/site-packages"
for n in ("click/__init__.py", "uvicorn/__init__.py", "fastapi/__init__.py", "colorama/__init__.py",
          "pydantic_core/_pydantic_core.cp312-win_amd64.pyd", "sqlalchemy/__init__.py"):
    assert os.path.exists(os.path.join(sp, n)), f"MISSING {n}"
so = glob.glob(sp + "/**/*.so", recursive=True)
assert not so, f"linux binaries: {so[:2]}"
print("key files OK | no linux binaries |", len(glob.glob(sp + "/*")), "entries in site-packages")
PYEOF

echo "== 8) ساخت zip"
cd /tmp/portable && rm -f "/home/z/my-project/download/SazmandehiSetad-Portable-v${VER}.zip"
zip -rq "/home/z/my-project/download/SazmandehiSetad-Portable-v${VER}.zip" SazmandehiSetad-Portable

echo "== 9) اعتبارسنجی نهایی: استخراج آزمایشی zip و ممیزی مجدد روی نسخه استخراج‌شده"
rm -rf /tmp/zipcheck && mkdir /tmp/zipcheck
unzip -q "/home/z/my-project/download/SazmandehiSetad-Portable-v${VER}.zip" -d /tmp/zipcheck
python3 /home/z/my-project/scripts/audit_wheels.py /tmp/zipcheck/SazmandehiSetad-Portable/python/Lib/site-packages
diff <(ls /tmp/zipcheck/SazmandehiSetad-Portable/python/Lib/site-packages) <(ls "$OUT/python/Lib/site-packages") >/dev/null && echo "zip extraction: IDENTICAL to build dir"
ls -lh "/home/z/my-project/download/SazmandehiSetad-Portable-v${VER}.zip"
echo "== DONE v$VER"
