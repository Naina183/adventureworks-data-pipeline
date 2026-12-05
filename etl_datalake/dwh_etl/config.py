"""
Konfigurasi koneksi & setting bersama untuk pipeline ETL DWH AdventureWorks.

Source (AdventureWorks OLTP), staging, dan DWH diasumsikan berada di SATU
database PostgreSQL yang sama, hanya beda schema:
    - source : production.*, sales.*  (sudah ada / hasil restore AdventureWorks)
    - staging: staging.online_sales   (dibuat oleh pipeline ini)
    - dwh    : dwh.dim_*, dwh.fact_*   (dibuat oleh pipeline ini)

Semua nilai bisa di-override lewat environment variable supaya kredensial
tidak perlu di-hardcode. Cara set (Linux/Mac):

    export PGHOST=host-kampus
    export PGDATABASE=adventureworks
    export PGUSER=namauser
    export PGPASSWORD=passwordmu
"""

import os
from pathlib import Path

from sqlalchemy import create_engine

BASE_DIR = Path(__file__).resolve().parent

# --- Koneksi PostgreSQL (source = staging = dwh, satu database) ---------------
PGHOST = os.getenv("PGHOST", "localhost")
PGPORT = os.getenv("PGPORT", "5432")
PGDATABASE = os.getenv("PGDATABASE", "adventureworks")
PGUSER = os.getenv("PGUSER", "postgres")
PGPASSWORD = os.getenv("PGPASSWORD", "")

# --- Cakupan DimDate ----------------------------------------------------------
# Harus mencakup SEMUA order_date (FactSales) dan tanggal tweet (FactReview).
# Default sengaja lebar: AdventureWorks ~2011-2014, tweet dummy bisa "masa kini".
DIM_DATE_START = os.getenv("DIM_DATE_START", "2011-01-01")
DIM_DATE_END = os.getenv("DIM_DATE_END", "2027-12-31")

# --- Lokasi GOLD parquet dari data lake ---------------------------------------
# Dihasilkan oleh pipeline data lake (03_gold_*.py).
# Kalau file belum ada, step yang bersangkutan otomatis di-skip.

# Nama file aktual dikonfirmasi dari ls: gold/sentiment.parquet
FACT_REVIEW_GOLD_PATH = os.getenv(
    "FACT_REVIEW_GOLD_PATH",
    str(BASE_DIR / "gold" / "sentiment.parquet"),
)

# Nama file aktual dikonfirmasi dari ls: gold/sales_offline.parquet
FACT_SALES_OFFLINE_GOLD_PATH = os.getenv(
    "FACT_SALES_OFFLINE_GOLD_PATH",
    str(BASE_DIR / "gold" / "sales_offline.parquet"),
)

# --- Lokasi GOLD parquet interaction dari data lake (scenario tambahan teman) --
# Dihasilkan oleh pipeline data lake (interaction.parquet).
# Kalau file ini belum ada, step fact_interaction otomatis di-skip.
FACT_INTERACTION_GOLD_PATH = os.getenv(
    "FACT_INTERACTION_GOLD_PATH",
    str(BASE_DIR / "gold" / "interaction.parquet"),
)


def get_engine():
    """Bikin SQLAlchemy engine ke PostgreSQL."""
    url = (
        f"postgresql+psycopg2://{PGUSER}:{PGPASSWORD}"
        f"@{PGHOST}:{PGPORT}/{PGDATABASE}"
    )
    return create_engine(url, future=True)