#!/usr/bin/env bash
# весь ДЗ2 одним прогоном: развёртывание, загрузка, разбор EC, скриншоты, три сценария отказа
# внимание: docker compose down -v - тома RustFS пересоздаются с нуля
set -euo pipefail
export MSYS_NO_PATHCONV=1 NO_PROXY='*' PYTHONUTF8=1

{
  echo "\$ date -Iseconds"; date -Iseconds
  echo "\$ docker compose down -v && docker compose up -d"
  docker compose down -v 2>&1 | tail -1
  docker compose up -d 2>&1 | tail -1
  until curl -s -m 2 http://127.0.0.1:9000/health >/dev/null; do sleep 1; done
  sleep 3
  echo "\$ docker compose ps"; docker compose ps
  echo "\$ docker volume ls --filter name=dz2"; docker volume ls --filter name=dz2
  echo "\$ uv run scripts/download_data.py"; uv run -q scripts/download_data.py
  echo "\$ uv run scripts/upload.py"; uv run -q scripts/upload.py
} 2>&1 | tee logs/01_upload.log

{
  echo "\$ date -Iseconds"; date -Iseconds
  echo '$ bash scripts/du.sh'; bash scripts/du.sh
  echo '$ uv run scripts/xlmeta.py'; uv run -q scripts/xlmeta.py
  echo '$ uv run scripts/xlmeta.py hh-lake/raw/json/100087922.json'; uv run -q scripts/xlmeta.py hh-lake/raw/json/100087922.json
  echo '$ uv run scripts/shards.py'; uv run -q scripts/shards.py
  echo '$ uv run scripts/check.py'; uv run -q scripts/check.py
} 2>&1 | tee logs/02_layout.log

# сканер консоли досчитывает объекты не сразу, ждём, чтобы скриншот был с итоговыми числами
sleep 60
uv run -q scripts/screenshots.py 00_ok status raw json

bash scripts/fail.sh 1 > logs/03_fail_1disk.log 2>&1
bash scripts/fail.sh 2 > logs/04_fail_2disks.log 2>&1
bash scripts/fail.sh 3 > logs/05_fail_3disks.log 2>&1
