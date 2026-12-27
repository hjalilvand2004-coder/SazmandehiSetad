"""سرو اپلیکیشن اندروید از خود سرور — دانلود مستقل، بدون وابستگی به گیت‌هاب یا سیستم دیگر.

فایل APK در backend/app/static/downloads/ قرار می‌گیرد (در نسخه پرتیبل نیز داخل zip است)
و از آدرس /api/mobile/apk قابل دانلود است.
"""
import glob
import os
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/mobile", tags=["mobile-app"])

APK_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "downloads")


def _apks():
    return sorted(glob.glob(os.path.join(APK_DIR, "*.apk")), key=os.path.getmtime, reverse=True)


@router.get("/latest")
def latest():
    """متادیتای آخرین نسخه اپ برای نمایش نسخه/حجم در UI."""
    files = _apks()
    if not files:
        return {"available": False, "url": "/api/mobile/apk"}
    f = files[0]
    name = os.path.basename(f)
    m = re.search(r"v(\d+\.\d+\.\d+)", name)
    return {
        "available": True,
        "version": m.group(1) if m else "1.0.0",
        "file": name,
        "size": os.path.getsize(f),
        "url": "/api/mobile/apk",
    }


@router.get("/apk")
def download_apk():
    files = _apks()
    if not files:
        raise HTTPException(404, "فایل نصب اپلیکیشن روی سرور یافت نشد — APK را در static/downloads قرار دهید")
    f = files[0]
    return FileResponse(
        f,
        media_type="application/vnd.android.package-archive",
        filename=os.path.basename(f),
    )
