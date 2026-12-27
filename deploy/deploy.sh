#!/usr/bin/env bash
# ==================================================================
# استقرار سامانه هوشمند مدیریت فرآیند جذب کارکنان روی سرور لینوکس
# آدرس نهایی: http://188.212.96.235:8069
# اجرا روی خود سرور:  sudo bash deploy.sh
# ==================================================================
set -e
INSTALL_DIR=/opt/sazmandehi
SRC_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "== 1) نصب پیش‌نیازها (Python 3.10+ / pip / curl)"
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y && sudo apt-get install -y python3 python3-venv python3-pip curl
elif command -v yum >/dev/null 2>&1; then
  sudo yum install -y python3 python3-pip curl
fi

echo "== 2) کپی پروژه به $INSTALL_DIR"
sudo mkdir -p "$INSTALL_DIR"
sudo cp -r "$SRC_DIR/backend" "$SRC_DIR/deploy" "$INSTALL_DIR/"
# اگر فرانت روی سیستم دیگری build شده، app/static از قبل داخل backend وجود دارد.

echo "== 3) محیط مجازی و نصب بسته‌های پایتون"
cd "$INSTALL_DIR/backend"
python3 -m venv venv 2>/dev/null || sudo python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

echo "== 4) نصب سرویس systemd (اجرای خودکار پس از ری‌استارت سرور)"
sudo sed "s|ExecStart=.*|ExecStart=$INSTALL_DIR/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8069|" \
  "$INSTALL_DIR/deploy/sazmandehi.service" > /tmp/sazmandehi.service
sudo cp /tmp/sazmandehi.service /etc/systemd/system/sazmandehi.service
sudo systemctl daemon-reload
sudo systemctl enable sazmandehi
sudo systemctl restart sazmandehi

echo "== 5) باز کردن پورت 8069 در فایروال (در صورت فعال بودن)"
if command -v firewall-cmd >/dev/null 2>&1 && firewall-cmd --state >/dev/null 2>&1; then
  sudo firewall-cmd --permanent --add-port=8069/tcp && sudo firewall-cmd --reload
elif command -v ufw >/dev/null 2>&1 && sudo ufw status 2>/dev/null | grep -q "active"; then
  sudo ufw allow 8069/tcp
fi

sleep 2
echo "== وضعیت سرویس:"
systemctl --no-pager status sazmandehi | head -8 || true
echo ""
echo "✅ استقرار انجام شد. آدرس سامانه: http://188.212.96.235:8069"
echo "   اگر باز نشد، پورت 8069 را در Security Group / فایروال ارائه‌دهنده سرور نیز باز کنید."
echo "   لاگ سرویس:  journalctl -u sazmandehi -f"
