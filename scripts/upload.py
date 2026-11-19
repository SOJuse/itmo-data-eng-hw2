# /// script
# requires-python = ">=3.11"
# dependencies = ["boto3"]
# ///
"""Создаёт бакет hh-lake, кладёт CSV вакансий и 1000 случайных JSON из hh.zip"""
import os
import random
import time
import zipfile
from pathlib import Path

import boto3
from boto3.s3.transfer import TransferConfig

BUCKET = "hh-lake"
CSV_KEY = "raw/it_vacancies_2024.csv"
JSON_PREFIX = "raw/json/"
SEED = 466471

data_dir = Path(os.environ.get("DATA_DIR", "data"))
s3 = boto3.client(
    "s3",
    endpoint_url=os.environ.get("S3_ENDPOINT", "http://127.0.0.1:9000"),
    aws_access_key_id="rustfsadmin",
    aws_secret_access_key="rustfsadmin",
    region_name="us-east-1",
)

if BUCKET not in [b["Name"] for b in s3.list_buckets()["Buckets"]]:
    s3.create_bucket(Bucket=BUCKET)
    print(f"bucket {BUCKET} created")

csv_path = data_dir / "it_vacancies_2024.csv"
t0 = time.perf_counter()
# 64 МБ части: у объекта будет понятное число part-файлов на каждом диске
cfg = TransferConfig(multipart_threshold=64 * 2**20, multipart_chunksize=64 * 2**20)
s3.upload_file(str(csv_path), BUCKET, CSV_KEY, Config=cfg)
dt = time.perf_counter() - t0
size = csv_path.stat().st_size
print(f"put {CSV_KEY} {size} bytes in {dt:.1f} s ({size / dt / 1e6:.1f} MB/s)")

with zipfile.ZipFile(data_dir / "hh.zip") as z:
    names = sorted(n for n in z.namelist() if n.endswith(".json"))
    sample = random.Random(SEED).sample(names, 1000)
    total = 0
    t0 = time.perf_counter()
    for name in sample:
        body = z.read(name)
        total += len(body)
        s3.put_object(Bucket=BUCKET, Key=JSON_PREFIX + Path(name).name, Body=body,
                      ContentType="application/json")
    dt = time.perf_counter() - t0
print(f"put {len(sample)} json from {len(names)}, {total} bytes in {dt:.1f} s")
