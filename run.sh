#!/usr/bin/env bash
# اجرای یک‌مرحله‌ای سامانه — آدرس عمومی: http://188.212.96.235:8069
# اتصال روی همه اینترفیس‌ها (0.0.0.0) تا کلاینت‌های شبکه به سامانه دسترسی داشته باشند
set -e
cd "$(dirname "$0")/backend"

if [ ! -f app/static/index.html ]; then
  echo "فرانت build شده یافت نشد؛ در حال build..."
  cd ../frontend
  npm install
  npm run build
  cd ../backend
  rm -rf app/static && mkdir -p app/static
  cp -r ../frontend/dist/* app/static/
fi

python -m uvicorn app.main:app --host 0.0.0.0 --port 8069
