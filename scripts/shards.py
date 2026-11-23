# /// script
# requires-python = ">=3.11"
# dependencies = ["msgpack"]
# ///
"""Показывает, как первый блок CSV (1 МиБ) лежит на 4 дисках

Шард-файл part.N = последовательность [32 байта хэша HighwayHash][шард блока]
Какой диск хранит какой шард, берётся из xl.meta: EcIndex 1..EcM - данные, остальные - чётность
"""
import os
import subprocess
import sys
from pathlib import Path

from xlmeta import ec_info

KEY = "hh-lake/raw/it_vacancies_2024.csv"
HASH = 32

csv = Path(os.environ.get("DATA_DIR", "data")) / "it_vacancies_2024.csv"
info = ec_info(KEY)
any_obj = next(o for o in info.values() if o)
data_shards, block = any_obj["EcM"], any_obj["EcBSize"]
shard = block // data_shards
index = {disk: obj["EcIndex"] for disk, obj in info.items()}
print(f"EcM={data_shards}, EcN={any_obj['EcN']}, EcBSize={block}, шард {shard} байт, EcIndex по дискам {index}")

obj_dir = f"/data/disk1/{KEY}"
data_dir = subprocess.run(["docker", "exec", "rustfs", "sh", "-c", f"ls -d {obj_dir}/*/"],
                          capture_output=True, text=True).stdout.strip()
part = f"{Path(data_dir).name}/part.1"

shards = {}
for disk in range(1, 5):
    raw = subprocess.run(["docker", "exec", "rustfs", "head", "-c", str(HASH + shard),
                          f"/data/disk{disk}/{KEY}/{part}"], capture_output=True).stdout
    shards[index[disk]] = raw[HASH:]
    kind = "data" if index[disk] <= data_shards else "parity"
    print(f"disk{disk} EcIndex {index[disk]} ({kind}) {part}: hash {raw[:HASH].hex()[:16]}..., starts {raw[HASH:HASH + 24]!r}")

original = csv.open("rb").read(block)
for i in range(1, data_shards + 1):
    print(f"original[{(i - 1) * shard}:{i * shard}] == shard EcIndex {i}: {original[(i - 1) * shard:i * shard] == shards[i]}")
for i in range(data_shards + 1, len(shards) + 1):
    print(f"shard EcIndex {i} is copy of a data shard: {shards[i] in [shards[j] for j in range(1, data_shards + 1)]}")
sys.exit(0 if original == b"".join(shards[i] for i in range(1, data_shards + 1)) else 1)
