#!/usr/bin/env python3
"""به‌روزرسانی ریلیز v1.4.0: حذف پرتیبل v1.0.8، بارگذاری v1.0.9 + سورس‌زیپ جدید + اصلاح متن"""
import json, os, urllib.request

TOKEN = open("/tmp/ghtoken").read().strip()
REPO = "hjalilvand2004-coder/SazmandehiSetad"
RELEASE_ID = 500384687
API = f"https://api.github.com/repos/{REPO}"
UP = f"https://uploads.github.com/repos/{REPO}/releases/{RELEASE_ID}/assets"

def req(url, method="GET", data=None, ctype=None):
    h = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/vnd.github+json"}
    if ctype: h["Content-Type"] = ctype
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(r) as resp:
        body = resp.read()
        return json.loads(body) if body else {}

rel = req(f"{API}/releases/{RELEASE_ID}")
old_assets = {a["name"]: a["id"] for a in rel.get("assets", [])}
print("current assets:", list(old_assets))

for name in ("SazmandehiSetad-Portable-v1.0.8.zip", "recruitment-system.zip"):
    if name in old_assets:
        req(f"{API}/releases/assets/{old_assets[name]}", method="DELETE")
        print("deleted:", name)

for path in ("/home/z/my-project/download/SazmandehiSetad-Portable-v1.0.9.zip",
             "/home/z/my-project/download/recruitment-system.zip"):
    name = os.path.basename(path)
    a = req(f"{UP}?name={name}", method="POST",
            data=open(path, "rb").read(), ctype="application/zip")
    print(f"uploaded: {name} -> state={a.get('state')} size={a.get('size')}")

body = rel.get("body", "")
body = body.replace(
    "| `SazmandehiSetad-Portable-v1.0.8.zip` | سرور ویندوزی — هلدینگ + گزارش‌ها + گرافیک جدید (اصلاح فایل CSS) |",
    "| `SazmandehiSetad-Portable-v1.0.9.zip` | سرور ویندوزی — هلدینگ + گزارش‌ها + گرافیک جدید (اصلاح CSS و MIME) |")
body = "\n".join(l for l in body.splitlines() if not l.startswith("> 🔧"))
body += ("\n> 🔧 **v1.0.9 (مهم):** دو علت «بالا آمدن صفحه بدون گرافیک» اصلاح شد — "
         "۱) فایل CSS استایل به static سرور کپی نشده بود؛ ۲) روی ویندوز اگر رجیستری پسوند css را "
         "درست نگنجاند، مرورگر فایل استایل با پاس 200 را هم رد می‌کرد — main.py اکنون نوع MIME "
         "درست را force می‌کند. اگر نسخه قبلی را دارید، همین نسخه را کامل جایگزین کنید و در مرورگر Ctrl+F5 بزنید.\n")
req(f"{API}/releases/{RELEASE_ID}", method="PATCH",
    data=json.dumps({"body": body}, ensure_ascii=False).encode(), ctype="application/json")
print("release body updated")

final = req(f"{API}/releases/{RELEASE_ID}")
for a in final.get("assets", []):
    print(f"  • {a['name']} {a['size']/1048576:.1f}MB [{a['state']}]")
