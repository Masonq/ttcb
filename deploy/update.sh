#!/usr/bin/env bash
# Runs every minute: pulls main, restarts on a new version, rolls back if it does not start. Daily database backup.
set -euo pipefail
cd /opt/ttcb
D=$(date +%F); mkdir -p data/backup
if [ -f data/ttcb.db ] && [ ! -f data/backup/$D.db ]; then
  python3 -c "import sqlite3,sys;a=sqlite3.connect('data/ttcb.db');b=sqlite3.connect(sys.argv[1]);a.backup(b)" data/backup/$D.db
  ls -1t data/backup/*.db | tail -n +15 | xargs -r rm --
  chown -R ttcb:ttcb data
fi
git fetch -q origin main
OLD=$(git rev-parse HEAD); NEW=$(git rev-parse origin/main)
[ "$OLD" = "$NEW" ] && exit 0
[ "$(cat data/.bad 2>/dev/null || true)" = "$NEW" ] && exit 0
up() { git show "$1:requirements.txt" > data/.req; cmp -s data/.req requirements.txt || venv/bin/pip install -q -r data/.req; rm -f data/.req; git reset -q --hard "$1"; systemctl restart ttcb; P=$(sed -n 's/^PORT=//p' .env); for i in 1 2 3 4 5 6 7 8 9 10; do sleep 1; curl -fsS -m 3 "http://127.0.0.1:$P/api/version" >/dev/null 2>&1 && return 0; done; return 1; }
if up "$NEW"; then echo "updated to $NEW"; else echo "$NEW" > data/.bad; echo "$NEW does not start, back to $OLD"; up "$OLD"; fi; exit 0
