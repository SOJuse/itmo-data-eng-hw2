# /// script
# requires-python = ">=3.11"
# dependencies = ["boto3"]
# ///
"""Проверка доступности: список, чтение CSV целиком со сверкой sha256, чтение JSON, запись"""
import hashlib
import os
import time

import boto3
from botocore.config import Config

BUCKET = "hh-lake"
CSV_KEY = "raw/it_vacancies_2024.csv"
CSV_SHA256 = "303db922b541e4440906f5a7e8be32fb55e8808f950ffddb8c272f1548212a65"

s3 = boto3.client(
    "s3",
    endpoint_url=os.environ.get("S3_ENDPOINT", "http://127.0.0.1:9000"),
    aws_access_key_id="rustfsadmin",
    aws_secret_access_key="rustfsadmin",
    region_name="us-east-1",
    config=Config(retries={"max_attempts": 1}, connect_timeout=5, read_timeout=60),
)


def step(name, fn):
    t0 = time.perf_counter()
    try:
        res = fn()
        print(f"[OK]   {name}: {res} ({time.perf_counter() - t0:.1f} s)")
        return True
    except Exception as e:
        print(f"[FAIL] {name}: {type(e).__name__}: {str(e)[:200]}")
        return False


def count_objects():
    n = 0
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET):
        n += page.get("KeyCount", 0)
    return f"{n} objects"


def read_csv():
    h = hashlib.sha256()
    body = s3.get_object(Bucket=BUCKET, Key=CSV_KEY)["Body"]
    for chunk in body.iter_chunks(8 * 2**20):
        h.update(chunk)
    ok = h.hexdigest() == CSV_SHA256
    if not ok:
        raise ValueError(f"sha256 mismatch {h.hexdigest()}")
    return "sha256 matches original"


def read_json():
    key = s3.list_objects_v2(Bucket=BUCKET, Prefix="raw/json/", MaxKeys=1)["Contents"][0]["Key"]
    body = s3.get_object(Bucket=BUCKET, Key=key)["Body"].read()
    return f"{key} {len(body)} bytes"


def write_object():
    key = f"probe/{int(time.time())}.txt"
    s3.put_object(Bucket=BUCKET, Key=key, Body=b"probe")
    return f"put {key}"


results = [
    step("list", count_objects),
    step("get csv", read_csv),
    step("get json", read_json),
    step("put", write_object),
]
print(f"summary: read={'ok' if all(results[:3]) else 'fail'} write={'ok' if results[3] else 'fail'}")
