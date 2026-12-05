"""
config.py
==========
Konfigurasi terpusat untuk pipeline data lake.

Struktur folder:
    datalake/
      rawdata/<domain>/   -> file mentah (xlsx/csv/json) apa adanya
      bronze/<domain>/<tanggal_ingest>/ -> hasil ingest, FORMAT DIPERTAHANKAN
      silver/<domain>.parquet -> 1 file parquet, sudah dibersihkan & digabung
      gold/<domain>.parquet   -> "gold source": 1 file parquet final, berisi
                                  natural key untuk setiap FK + degenerate
                                  dimension + measure, SIAP di-insert/mapping
                                  ke tabel Fact Sales / Fact Review yang
                                  skemanya sudah dibuat terpisah di database.
                                  TIDAK ada dim/fact parquet yang dibuat di
                                  data lake ini.

Domain yang didukung saat ini:
  - sales_offline : Sumber Data 2 (penjualan toko, export XLSX)
  - sentiment     : Sumber Data 3 (review Twitter/X, JSON)
  - interaction   : Sumber Data 4 (product interaction report, PDF)
"""
from pathlib import Path

BASE_DIR   = Path(__file__).resolve().parent / "datalake"

RAW_DIR    = BASE_DIR / "rawdata"
BRONZE_DIR = BASE_DIR / "bronze"
SILVER_DIR = BASE_DIR / "silver"
GOLD_DIR   = BASE_DIR / "gold"

# Domain = sub-folder di setiap layer
DOMAINS = ["sales_offline", "sentiment", "interaction"]

# Format input minimum yang harus didukung data lake
SUPPORTED_EXT = {".xlsx", ".xls", ".csv", ".json", ".pdf"}
