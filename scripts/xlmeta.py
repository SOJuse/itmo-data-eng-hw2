# /// script
# requires-python = ">=3.11"
# dependencies = ["msgpack"]
# ///
"""Читает xl.meta объекта с каждого диска и печатает параметры Erasure Coding

Формат: 'XL2 ' + версия, дальше msgpack, где версии объекта лежат как bin с вложенным msgpack
"""
import subprocess
import sys

import msgpack

FIELDS = ("EcAlgo", "EcM", "EcN", "EcBSize", "EcIndex", "EcDist", "PartNums", "PartSizes", "Size")


def find_obj(data):
    unpacker = msgpack.Unpacker(raw=False, strict_map_key=False)
    unpacker.feed(data)
    for item in unpacker:
        yield from walk(item)


def walk(item):
    if isinstance(item, dict):
        if "EcM" in item:
            yield item
        for v in item.values():
            yield from walk(v)
    elif isinstance(item, list):
        for v in item:
            yield from walk(v)
    elif isinstance(item, bytes) and len(item) > 16:
        try:
            yield from find_obj(item)
        except Exception:
            # обычный бинарный payload (хэш, inline-данные), не msgpack
            pass


def ec_info(key):
    """{disk: поля EC из xl.meta объекта на этом диске или None}"""
    res = {}
    for disk in range(1, 5):
        raw = subprocess.run(["docker", "exec", "rustfs", "cat", f"/data/disk{disk}/{key}/xl.meta"],
                             capture_output=True).stdout
        res[disk] = next(find_obj(raw[8:]), None) if raw else None
    return res


if __name__ == "__main__":
    key = sys.argv[1] if len(sys.argv) > 1 else "hh-lake/raw/it_vacancies_2024.csv"
    for disk, obj in ec_info(key).items():
        if obj is None:
            print(f"disk{disk}: xl.meta нет")
            continue
        info = {f: obj.get(f) for f in FIELDS if f in obj}
        if "PartSizes" in info:
            info["PartSizes"] = f"{len(info['PartSizes'])} parts, first {info['PartSizes'][0]}, last {info['PartSizes'][-1]}"
            info["PartNums"] = f"{min(obj['PartNums'])}..{max(obj['PartNums'])}"
        print(f"disk{disk}: {info}")
