"""
Orchestrator: jalankan seluruh pipeline ETL DWH AdventureWorks berurutan.

Urutan penting (FK dependency):
    0. create schema (staging + dwh)
    1. extract online sales -> staging
    2. load dimensi
    3. load fact_sales (butuh staging + dimensi)
    4. load fact_review (butuh dimensi + gold parquet; auto-skip kalau belum ada)
    5. load fact_interaction (butuh dimensi + gold parquet; auto-skip kalau belum ada)

Cara pakai:
    python run_all.py
"""

import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

STEPS = [
    "00_create_schema.py",
    "01_extract_online_to_staging.py",
    "02_load_dimensions.py",
    "03_load_fact_sales.py",
    "04_load_fact_review.py",
    "04b_load_fact_sales_offline.py",
    "05_load_fact_interaction.py",
]


def main():
    for step in STEPS:
        print(f"\n=== {step} " + "=" * (60 - len(step)))
        result = subprocess.run(
            [sys.executable, str(BASE_DIR / step)],
            cwd=str(BASE_DIR),
        )
        if result.returncode != 0:
            print(f"\nGAGAL di {step} (exit code {result.returncode}). Pipeline dihentikan.")
            sys.exit(result.returncode)
    print("\n=== SELESAI: semua step pipeline sukses. ===")


if __name__ == "__main__":
    main()
