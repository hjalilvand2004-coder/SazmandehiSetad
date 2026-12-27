#!/usr/bin/env bash
# اجرای یک‌مرحله‌ای سامانه (بک‌اند + فرانت build شده) روی http://127.0.0.1:8000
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

python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
