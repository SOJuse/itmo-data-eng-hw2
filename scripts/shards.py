# /// script
# requires-python = ">=3.11"
# ///
"""Показывает, как первый блок CSV (1 МиБ) лежит на 4 дисках

Шард-файл part.N = последовательность [32 байта хэша HighwayHash][512 КиБ шарда]
Данные-шарды 1 и 2 подряд дают исходный блок, 3 и 4 - чётность Reed-Solomon
"""
import os
import subprocess
import sys
from pathlib import Path

BLOCK = 1024 * 1024
SHARD = BLOCK // 2
HASH = 32

csv = Path(os.environ.get("DATA_DIR", "data")) / "it_vacancies_2024.csv"
obj = "/data/disk{}/hh-lake/raw/it_vacancies_2024.csv"
data_dir = subprocess.run(["docker", "exec", "rustfs", "sh", "-c", f"ls -d {obj.format(1)}/*/"],
                          capture_output=True, text=True).stdout.strip()
part = f"{Path(data_dir).name}/part.1"

shards = {}
for disk in range(1, 5):
    raw = subprocess.run(["docker", "exec", "rustfs", "head", "-c", str(HASH + SHARD),
                          f"{obj.format(disk)}/{part}"], capture_output=True).stdout
    shards[disk] = raw[HASH:]
    print(f"disk{disk} {part}: hash {raw[:HASH].hex()[:16]}..., shard starts {raw[HASH:HASH + 24]!r}")

original = csv.open("rb").read(BLOCK)
print(f"original[0:512K] == disk1 shard: {original[:SHARD] == shards[1]}")
print(f"original[512K:1M] == disk2 shard: {original[SHARD:] == shards[2]}")
print(f"disk3 shard is copy of data: {shards[3] in (shards[1], shards[2])}")
print(f"disk4 shard is copy of data: {shards[4] in (shards[1], shards[2])}")
sys.exit(0 if original == shards[1] + shards[2] else 1)
