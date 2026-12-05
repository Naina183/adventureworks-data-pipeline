"""
01_ingest_to_bronze.py
========================
RAWDATA -> BRONZE

Prinsip (konsisten dengan project medallion sebelumnya):
- Bronze TIDAK mengubah format. File xlsx tetap xlsx, json tetap json,
  pdf tetap pdf, dst.
- Bronze hanya "menerima" file apapun (xlsx/csv/json/pdf -- ketentuan
  minimum) dan mengorganisirnya per domain + tanggal ingest, supaya:
    a. ada audit trail kapan data masuk
    b. kalau ada file baru besok, tidak menimpa file hari ini
    c. langkah silver bisa membaca SEMUA file historis (rglob) sekaligus
       -> ini yang dipakai untuk "Integrasi: menggabungkan beberapa file"
"""
import shutil
from datetime import date
from config import RAW_DIR, BRONZE_DIR, DOMAINS, SUPPORTED_EXT


def ingest():
    today = date.today().isoformat()
    total = 0

    for domain in DOMAINS:
        src_dir = RAW_DIR / domain
        if not src_dir.exists():
            print(f"[SKIP] {src_dir} tidak ditemukan")
            continue

        dst_dir = BRONZE_DIR / domain / today
        dst_dir.mkdir(parents=True, exist_ok=True)

        for f in sorted(src_dir.iterdir()):
            if not f.is_file():
                continue
            if f.suffix.lower() not in SUPPORTED_EXT:
                print(f"[SKIP] format tidak didukung: {f.name}")
                continue

            shutil.copy2(f, dst_dir / f.name)
            print(f"[OK] {domain}/{f.name} -> bronze/{domain}/{today}/")
            total += 1

    print(f"\nTotal {total} file di-ingest ke bronze.")


if __name__ == "__main__":
    ingest()
