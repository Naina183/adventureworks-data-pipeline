"""
run_all.py
===========
Jalankan seluruh pipeline data lake secara berurutan:

    rawdata -> bronze -> silver -> gold (gold source, siap insert ke
    data warehouse yang skemanya sudah dibuat terpisah)

Domain yang diproses:
  - sales_offline  (XLSX)
  - sentiment      (JSON)
  - interaction    (PDF)

Jalankan script numbered ini SECARA URUT -- silver butuh bronze sudah
terisi, gold butuh silver sudah terisi.
"""
import subprocess
import sys
from pathlib import Path

STEPS = [
    "01_ingest_to_bronze.py",
    "02_silver_sentiment.py",
    "02_silver_sales_offline.py",
    "02_silver_interaction.py",
    "03_gold_sentiment.py",
    "03_gold_sales_offline.py",
    "03_gold_interaction.py",
]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n===== {step} =====")
        result = subprocess.run([sys.executable, str(Path(__file__).parent / step)])
        if result.returncode != 0:
            sys.exit(f"\n[GAGAL] di {step} (exit code {result.returncode})")

    print("\n=== Pipeline selesai. Lihat folder datalake/silver/ dan datalake/gold/ ===")
