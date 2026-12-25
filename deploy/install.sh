#!/usr/bin/env bash
# First install and safe re-run. Touches only its own folder, service and nginx site.
set -euo pipefail
DIR=/opt/ttcb; HOST=${TTCB_HOST:-ttcb.89-208-113-147.sslip.io}; OWNERS=${OWNERS:-maxsim_kolesnikov}
[ "$(id -u)" = 0 ] || { echo "Запустите от root"; exit 1; }
export DEBIAN_FRONTEND=noninteractive
command -v git >/dev/null && command -v nginx >/dev/null && command -v certbot >/dev/null && python3 -c 'import ensurepip' 2>/dev/null || { apt-get update -qq; apt-get install -y -qq git nginx certbot python3-certbot-nginx python3-venv >/dev/null; }
id ttcb >/dev/null 2>&1 || useradd --system --home "$DIR" --shell /usr/sbin/nologin ttcb
[ -d $DIR/.git ] && git -C $DIR pull -q --ff-only || git clone -q https://github.com/Masonq/ttcb "$DIR"
cd "$DIR"; mkdir -p data
[ -d venv ] || python3 -m venv venv
venv/bin/pip install -q -r requirements.txt
if ! grep -q '^BOT_TOKEN=.' .env 2>/dev/null; then
  while :; do
    read -rsp "Вставьте токен бота и нажмите Enter (на экране он не появится): " TOKEN </dev/tty; echo
    NAME=$(TOKEN="$TOKEN" venv/bin/python -c 'import os,httpx;r=httpx.get("https://api.telegram.org/bot"+os.environ["TOKEN"].strip()+"/getMe",timeout=20).json();print(r["result"]["username"] if r.get("ok") else "")' 2>/dev/null || true)
    [ -n "$NAME" ] && break; echo "Telegram не принял токен, попробуйте ещё раз"
  done
  PORT=8140; while ss -ltn | grep -q ":$PORT "; do PORT=$((PORT+1)); done
  ( umask 077; printf 'BOT_TOKEN=%s\nAPP_URL=https://%s\nOWNERS=%s\nPORT=%s\n' "$(echo "$TOKEN" | tr -d '[:space:]')" "$HOST" "$OWNERS" "$PORT" > .env )
fi
PORT=$(sed -n 's/^PORT=//p' .env)
chown -R ttcb:ttcb data; chmod 700 data
cat > /etc/systemd/system/ttcb.service <<S
[Unit]
Description=TTCB booking bot and mini app
After=network-online.target
Wants=network-online.target
[Service]
User=ttcb
WorkingDirectory=$DIR
EnvironmentFile=$DIR/.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=$DIR/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port $PORT --no-access-log
Restart=always
RestartSec=3
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$DIR/data
[Install]
WantedBy=multi-user.target
S
cat > /etc/systemd/system/ttcb-update.service <<S
[Unit]
Description=TTCB update from GitHub
[Service]
Type=oneshot
ExecStart=/bin/bash $DIR/deploy/update.sh
S
cat > /etc/systemd/system/ttcb-update.timer <<S
[Unit]
Description=TTCB update check
[Timer]
OnBootSec=1min
OnUnitActiveSec=1min
[Install]
WantedBy=timers.target
S
systemctl daemon-reload; systemctl enable -q ttcb ttcb-update.timer; systemctl restart ttcb; systemctl start ttcb-update.timer
if [ ! -f /etc/nginx/sites-available/ttcb ]; then
  cat > /etc/nginx/sites-available/ttcb <<S
server {
    listen 80;
    server_name $HOST;
    client_max_body_size 1m;
    gzip on; gzip_types text/css application/javascript application/json;
    location / {
        proxy_pass http://127.0.0.1:$PORT;
        proxy_set_header Host \$host;
        proxy_set_header X-Forwarded-For \$remote_addr;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
S
  ln -sf /etc/nginx/sites-available/ttcb /etc/nginx/sites-enabled/ttcb
fi
nginx -t 2>/dev/null || { rm -f /etc/nginx/sites-enabled/ttcb; echo "Конфигурация nginx не прошла проверку, сайт TTCB отключён, остальные сайты не тронуты"; exit 1; }
systemctl reload nginx
[ -d /etc/letsencrypt/live/$HOST ] && grep -q ssl_certificate /etc/nginx/sites-available/ttcb || certbot --nginx -d "$HOST" --non-interactive --agree-tos --register-unsafely-without-email --redirect -q || echo "Сертификат не выпустился, запустите команду ещё раз через несколько минут"
for i in 1 2 3 4 5 6 7 8 9 10; do curl -fsS -m 5 "https://$HOST/api/version" >/dev/null 2>&1 && { echo "ГОТОВО. Откройте бота в Telegram и нажмите Старт. Адрес: https://$HOST"; exit 0; }; sleep 2; done
echo "Приложение пока не отвечает. Последние строки журнала:"; journalctl -u ttcb -n 15 --no-pager
