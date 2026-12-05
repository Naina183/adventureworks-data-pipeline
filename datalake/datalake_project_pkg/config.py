"""
config.py
==========
Konfigurasi terpusat untuk pipeline data lake.

Struktur folder:
    datalake/
      rawdata/<domain>/   -> file mentah (xlsx/csv/json) apa adanya
      bronze/<domain>/<tanggal_ingest>/ -> hasil ingest, FORMAT DIPERTAHANKAN
      silver/<domain>.parquet -> 1 file parquet, sudah dibersihkan & digabung
      gold/<domain>_summary.parquet -> agregasi/summary siap pakai

Domain yang didukung saat ini:
  - sales_offline : Sumber Data 2 (penjualan toko, export XLSX)
  - sentiment     : Sumber Data 3 (review Twitter/X, JSON)
"""
from pathlib import Path

BASE_DIR   = Path(__file__).resolve().parent / "datalake"

RAW_DIR    = BASE_DIR / "rawdata"
BRONZE_DIR = BASE_DIR / "bronze"
SILVER_DIR = BASE_DIR / "silver"
GOLD_DIR   = BASE_DIR / "gold"

# Domain = sub-folder di setiap layer
DOMAINS = ["sales_offline", "sentiment"]

# Format input minimum yang harus didukung data lake
SUPPORTED_EXT = {".xlsx", ".xls", ".csv", ".json"}
