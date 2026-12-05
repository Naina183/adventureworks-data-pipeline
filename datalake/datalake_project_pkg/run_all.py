"""
run_all.py
===========
Jalankan seluruh pipeline data lake secara berurutan:

    rawdata -> bronze -> silver -> gold (+ dim seeds)

Jalankan script numbered ini SECARA URUT -- silver butuh bronze sudah
terisi, gold & dim seeds butuh silver sudah terisi.
"""
import subprocess
import sys
from pathlib import Path

STEPS = [
    "01_ingest_to_bronze.py",
    "02_silver_sentiment.py",
    "02_silver_sales_offline.py",
    "03_gold_sentiment.py",
    "03_gold_sales_offline.py",
]

if __name__ == "__main__":
    for step in STEPS:
        print(f"\n===== {step} =====")
        result = subprocess.run([sys.executable, str(Path(__file__).parent / step)])
        if result.returncode != 0:
            sys.exit(f"\n[GAGAL] di {step} (exit code {result.returncode})")

    print("\n=== Pipeline selesai. Lihat folder datalake/silver/ dan datalake/gold/ ===")
