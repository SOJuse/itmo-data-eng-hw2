# ДЗ2 - RustFS и Erasure Coding

Ларкин Григорий, ИИИ-3-ИнжДан-1-5, вариант 8 (Frontend)

Отчёт: `report/DZ2_Larkin.pdf` (исходник `report/DZ2_Larkin.html`, сборка `uv run report/build.py report/DZ2_Larkin.html`)

## Запуск

```bash
docker compose up -d                        # RustFS 1.0.6, 4 папки-диска, S3 :9000, консоль :9001
DATA_DIR=data uv run scripts/download_data.py   # CSV вакансий и hh.zip с Google Drive в data/
DATA_DIR=data uv run scripts/upload.py          # бакет hh-lake: CSV + 1000 случайных JSON
bash scripts/du.sh                          # размеры папок-дисков и part-файлов CSV
uv run scripts/xlmeta.py                    # параметры EC из xl.meta на каждом диске
DATA_DIR=data uv run scripts/shards.py          # шарды первого блока против исходных байтов
uv run scripts/check.py                     # список, чтение CSV со сверкой sha256, чтение JSON, запись
bash scripts/fail.sh 1                      # сценарии отказа: 1, 2 или 3 стёртые папки из 4
```

Доступ к S3 - учебные `rustfsadmin` / `rustfsadmin`, только localhost

## Журналы

- `logs/01_upload.log` - загрузка
- `logs/02_layout.log` - размеры дисков, xl.meta, шарды
- `logs/03_fail_1disk.log`, `logs/04_fail_2disks.log`, `logs/05_fail_3disks.log` - отказы
- `report/img/` - скриншоты консоли RustFS
