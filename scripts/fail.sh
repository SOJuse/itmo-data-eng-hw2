#!/usr/bin/env bash
# сценарий отказа: стираем N папок-дисков целиком на работающем сервере и проверяем чтение/запись
# usage: bash scripts/fail.sh N   (N = 1, 2 или 3 из 4)
# внимание: начинает с docker compose down -v - все данные RustFS удаляются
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

# вывод check.py и в лог, и в картинку-скриншот терминала
check() {
  local tag=$1 tmp
  tmp="report/img/.check_${N}_${tag}.txt"
  { echo "\$ uv run scripts/check.py   # lost $N of 4 disks, $tag, $(date +%T)"; uv run -q scripts/check.py; } > "$tmp" 2>&1
  cat "$tmp"
  uv run -q scripts/term_shot.py "$tmp" "report/img/term_fail${N}_${tag}.png" >/dev/null
  rm -f "$tmp"
}

errors() {
  echo "\$ docker exec rustfs grep -E 'write quorum|read quorum|Heal task failed|format quorum' /logs/rustfs.log | tail -4"
  docker exec rustfs sh -c 'grep -E "Set disk write quorum unavailable|erasure read quorum|Heal task failed|format_quorum_failed" /logs/rustfs.log | tail -4' | cut -c1-420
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
check wiped
ready
errors
if [ "$N" = 1 ]; then
  uv run -q scripts/screenshots.py "fail1_wiped" raw >/dev/null 2>&1 || echo "console: screenshot failed"
fi

echo "\$ docker compose restart rustfs"
docker compose restart rustfs 2>&1 | tail -1
wait_health
sleep 30
echo "\$ du (after restart + 30 s)"
sizes
check restart
ready
errors
