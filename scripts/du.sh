#!/usr/bin/env bash
# размеры папок-дисков и файлов CSV-объекта на каждом диске, считается внутри контейнера
docker exec rustfs sh -c '
echo "== du по дискам"
du -sb /data/disk1 /data/disk2 /data/disk3 /data/disk4
echo "== только бакет hh-lake"
du -sb /data/disk*/hh-lake 2>/dev/null
echo "== файлы объекта raw/it_vacancies_2024.csv"
for d in /data/disk1 /data/disk2 /data/disk3 /data/disk4; do
  echo "-- $d"
  find $d/hh-lake/raw/it_vacancies_2024.csv -type f -exec ls -l {} \; 2>/dev/null | awk "{print \$5, \$9}" | sort -k2
done
'
docker exec rustfs sh -c '
echo "== JSON raw/json/100087922.json (4726 байт): файлы на каждом диске"
for d in /data/disk1 /data/disk2 /data/disk3 /data/disk4; do
  find $d/hh-lake/raw/json/100087922.json -type f -exec ls -l {} \; | awk "{print \$5, \$9}"
done
echo "== все 1000 JSON: файлов part.* нет, только xl.meta"
for d in /data/disk1 /data/disk2 /data/disk3 /data/disk4; do
  echo "$d: xl.meta $(find $d/hh-lake/raw/json -name xl.meta | wc -l), part.* $(find $d/hh-lake/raw/json -name "part.*" | wc -l), du $(du -sb $d/hh-lake/raw/json | cut -f1)"
done
'
