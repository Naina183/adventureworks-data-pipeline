"""
EXPORT DWH -> CSV untuk Tableau Public.

Tableau Public tidak bisa connect langsung ke PostgreSQL, jadi tabel-tabel
data warehouse (star schema) di-extract ke CSV. CSV ini adalah extract DARI
tabel DWH (bukan dari gold parquet data lake) -> layer visualisasi tetap
mengonsumsi model DWH (star schema, surrogate key, conformed dimension).

Output: folder tableau_export/ berisi 1 CSV per tabel.
Jalankan:  python export_dwh_to_csv.py
"""

import os

import pandas as pd

from config import get_engine, BASE_DIR

OUT_DIR = os.path.join(BASE_DIR, "tableau_export")

# Tabel yang diekspor. fact_interaction opsional (scenario tambahan) -> di-skip
# kalau tabelnya belum ada.
TABLES = [
    ("dwh.dim_date",      "dim_date.csv"),
    ("dwh.dim_product",   "dim_product.csv"),
    ("dwh.dim_customer",  "dim_customer.csv"),
    ("dwh.dim_territory", "dim_territory.csv"),
    ("dwh.dim_promotion", "dim_promotion.csv"),
    ("dwh.fact_sales",    "fact_sales.csv"),
    ("dwh.fact_review",   "fact_review.csv"),
    ("dwh.fact_interaction", "fact_interaction.csv"),  # auto-skip kalau belum ada
]


def table_exists(engine, qualified_name: str) -> bool:
    schema, table = qualified_name.split(".")
    q = """
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = %(s)s AND table_name = %(t)s
    """
    return pd.read_sql(q, engine, params={"s": schema, "t": table}).shape[0] > 0


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    engine = get_engine()

    for qualified, fname in TABLES:
        if not table_exists(engine, qualified):
            print(f"[SKIP] {qualified} belum ada, dilewati.")
            continue
        df = pd.read_sql(f"SELECT * FROM {qualified}", engine)
        path = os.path.join(OUT_DIR, fname)
        df.to_csv(path, index=False)
        print(f"OK  {qualified:24s} -> {fname:22s} ({len(df):,} baris)")

    print(f"\nSelesai. File CSV ada di: {OUT_DIR}")
    print("Upload semua CSV ini ke Tableau Public (Connect -> Text File).")


if __name__ == "__main__":
    main()
