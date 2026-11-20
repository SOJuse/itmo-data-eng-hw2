#!/usr/bin/env bash
# сценарий отказа: стираем N папок-дисков целиком на работающем сервере и проверяем чтение/запись
# usage: bash scripts/fail.sh N   (N = 1, 2 или 3 из 4)
set -u
N=$1
export MSYS_NO_PATHCONV=1 NO_PROXY='*'

wait_health() {
  for _ in $(seq 1 60); do
    curl -s -m 2 http://127.0.0.1:9000/health >/dev/null && return 0
    sleep 1
  done
  echo "health: no answer in 60 s"
}

sizes() {
  docker exec rustfs sh -c 'du -sb /data/disk1 /data/disk2 /data/disk3 /data/disk4'
}

ready() {
  echo "\$ curl http://127.0.0.1:9000/health/ready"
  curl -s -m 3 -w ' HTTP %{http_code}\n' http://127.0.0.1:9000/health/ready | cut -c1-420
}

echo "=== scenario: lost $N of 4 disks, $(date -Iseconds)"
echo "\$ docker compose down -v && docker compose up -d"
docker compose down -v 2>&1 | tail -1
docker compose up -d 2>&1 | tail -1
wait_health
sleep 3
echo "\$ uv run scripts/upload.py"
uv run -q scripts/upload.py
echo "\$ du (before)"
sizes

for i in $(seq 1 "$N"); do
  echo "\$ docker exec rustfs sh -c 'rm -rf /data/disk$i/* /data/disk$i/.rustfs.sys'"
  docker exec rustfs sh -c "rm -rf /data/disk$i/* /data/disk$i/.rustfs.sys"
done
echo "\$ du (after wipe)"
sizes
echo "\$ uv run scripts/check.py"
uv run -q scripts/check.py
ready
echo "\$ rustfs log, last errors"
docker exec rustfs sh -c 'grep "\"level\":\"ERROR\"" /logs/rustfs.log | tail -2' | cut -c1-420
uv run -q scripts/screenshots.py "fail${N}_wiped" status raw >/dev/null 2>&1 || echo "console: login page did not load"

echo "\$ docker compose restart rustfs"
docker compose restart rustfs 2>&1 | tail -1
wait_health
sleep 30
echo "\$ du (after restart + 30 s)"
sizes
echo "\$ uv run scripts/check.py"
uv run -q scripts/check.py
ready
echo "\$ rustfs log, format quorum"
docker exec rustfs sh -c 'grep format_quorum_failed /logs/rustfs.log | tail -1' | cut -c1-420
uv run -q scripts/screenshots.py "fail${N}_restart" status raw >/dev/null 2>&1 || echo "console: login page did not load"
