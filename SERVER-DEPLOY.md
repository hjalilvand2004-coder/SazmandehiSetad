# راهنمای استقرار سرور مرکزی — سامانه جذب کارکنان ستاد

سرور هدف: **http://188.212.96.235:8069** — همه کلاینت‌ها (مرورگر + اپ اندروید) از این آدرس وارد سامانه می‌شوند.

---

## ۱) اجرای سرور با نسخه پرتیبل (پیشنهادی)

1. `SazmandehiSetad-Portable-v1.0.5.zip` را روی سرور ویندوزی **Extract** کنید (مسیر کوتاه مثل `C:\Sazmandehi`).
2. `start.bat` را اجرا کنید. سامانه روی **0.0.0.0:8069** بالا می‌آید؛ یعنی از همه کارت‌های شبکه سرور قابل دسترسی است.
3. پنجره اجرا آدرس‌های در دسترس را نمایش می‌دهد:

```
  این سیستم:    http://127.0.0.1:8069
  در شبکه:      http://188.212.96.235:8069
```

## ۲) فایروال ویندوز (یک‌بار — قبلاً انجام شده ✓)

در PowerShell با دسترسی Administrator (همان دستوری که اجرا کرده‌اید و با پیام `Status: The rule was parsed successfully` تأیید شد):

```powershell
New-NetFirewallRule `
    -DisplayName "Allow TCP 8069" `
    -Direction Inbound `
    -Protocol TCP `
    -LocalPort 8069 `
    -Action Allow `
    -Profile Any
```

برای بررسی وضعیت قانون: `Get-NetFirewallRule -DisplayName "Allow TCP 8069"`

## ۳) اجرای خودکار پس از ری‌استارت سرور

در PowerShell با دسترسی Administrator:

```powershell
schtasks /create /tn "SazmandehiSetad" /tr "C:\Sazmandehi\start.bat" /sc onstart /ru SYSTEM /rl HIGHEST
```

> نکته: چون `SYSTEM` پنجره مرورگر باز نمی‌کند، برنامه به‌صورت سرویس‌گونه اجرا می‌شود و فقط از شبکه پاسخ می‌دهد.
> برای حذف تسک: `schtasks /delete /tn "SazmandehiSetad" /f`

## ۴) تست دسترسی از کلاینت

- مرورگر هر کامپیوتری در شبکه/اینترنت: `http://188.212.96.235:8069`
- تست اتصال بدون مرورگر: `Test-NetConnection 188.212.96.235 -Port 8069`
- اگر متصل نشد: فایروال اینترنت‌گِیت‌وی/روتر بین کلاینت و سرور هم باید پورت 8069 را از بیرون به این سرور فوروارد کند (اگر IP سرور در پشت NAT است؛ با توجه به IP عمومی بودن `188.212.96.235` احتمالاً مستقیم است).

## ۵) اپلیکیشن اندروید

- فایل `SazmandehiSetad-Mobile-v1.0.0.apk` را روی موبایل نصب کنید (نصب از منابع ناشناس را برای این فایل تأیید کنید).
- **آدرس سرور به‌صورت پیش‌فرض `http://188.212.96.235:8069` تنظیم شده** و برای تغییر، از صفحه ورود → «⚙️ تنظیمات سرور» یا تب «بیشتر» → تنظیمات سرور قابل ویرایش است.
- ورود سریع با نقش‌های نمونه (company/group/hqhr/tcg/security/selection/admin — رمز همه: `123456`).

## ۶) به‌روزرسانی نسخه‌های بعدی

1. سرویس فعلی را ببندید (پنجره start.bat یا `taskkill /f /im python.exe` — با احتیاط).
2. پوشه `data\recruitment.db` را نگه دارید (دیتابیس همان‌جا می‌ماند؛ Extract نسخه جدید را روی پوشه قبلی انجام ندهید).
3. نسخه جدید را در مسیر جدا Extract و `data` قبلی را داخل آن کپی کنید، سپس `start.bat` جدید را اجرا کنید.

## ۷) پشتیبان‌گیری

- کل پشتیبان = فایل `data/recruitment.db` + پوشه `static/uploads` (در صورت وجود).
- زمان‌بندی پیشنهادی: `schtasks /create /tn "SazBackup" /tr "cmd /c copy C:\Sazmandehi\data\recruitment.db D:\Backup\recruitment-%date:~0,4%%date:~5,2%%date:~8,2%.db" /sc daily /st 02:00`
