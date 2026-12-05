"""
STEP 04b - Load dwh.fact_sales (OFFLINE) dari GOLD parquet data lake.

Data offline sales berasal dari pipeline data lake (gold/sales_offline.parquet),
bukan dari AdventureWorks DB — jadi dibaca via pandas lalu di-insert.

Skema gold parquet yang aktual (dikonfirmasi dari inspeksi langsung):
    sales_order_id (Int64), sales_order_detail_id (Int64), order_date (object),
    source_channel (str = "Store"), customer_id (Int64), territory_id (Int64),
    special_offer_id (Int64), product_id (Int64), order_qty (Int64),
    unit_price (float64), unit_price_discount (float64),
    gross_sales_amount (float64), discount_amount (float64), line_total (float64)

Kolom turunan (gross_sales_amount, discount_amount, line_total) sudah ada di
gold — tidak perlu dihitung ulang di sini.

Logika load:
    - APPEND ke fact_sales (bukan TRUNCATE) karena online sales sudah ada
      di tabel ini dari step 03. Step ini menambahkan baris offline di atasnya.
    - Lookup surrogate key: product (INNER — produk harus ada),
      customer/territory/promotion (LEFT — boleh NULL).
    - Kalau file gold belum ada / kosong, step ini di-SKIP otomatis.
"""

import os

import pandas as pd

from config import get_engine, FACT_SALES_OFFLINE_GOLD_PATH

TARGET_COLS = [
    "sales_order_detail_id", "sales_order_id", "date_key",
    "product_key", "customer_key", "territory_key", "promotion_key",
    "source_channel", "order_qty", "unit_price", "unit_price_discount",
    "line_total", "gross_sales_amount", "discount_amount",
]


def main():
    path = FACT_SALES_OFFLINE_GOLD_PATH

    if not os.path.exists(path):
        print(f"[SKIP] gold parquet offline sales belum ada di '{path}'.")
        return

    df = pd.read_parquet(path)
    if df.empty:
        print("[SKIP] gold parquet offline sales kosong, tidak ada yang di-load.")
        return

    engine = get_engine()

    # --- date_key: YYYYMMDD integer dari order_date ---
    df["date_key"] = pd.to_datetime(df["order_date"]).dt.strftime("%Y%m%d").astype(int)

    # --- Lookup surrogate keys dari dimensi ---
    dim_product = pd.read_sql(
        "SELECT product_id, product_key FROM dwh.dim_product", engine
    )
    dim_customer = pd.read_sql(
        "SELECT customer_id, customer_key FROM dwh.dim_customer", engine
    )
    dim_territory = pd.read_sql(
        "SELECT territory_id, territory_key FROM dwh.dim_territory", engine
    )
    dim_promotion = pd.read_sql(
        "SELECT special_offer_id, promotion_key FROM dwh.dim_promotion", engine
    )

    # product: INNER (drop kalau tidak ketemu — tidak boleh ada fact tanpa produk)
    before = len(df)
    df = df.merge(dim_product, on="product_id", how="inner")
    dropped = before - len(df)
    if dropped:
        print(f"[WARN] {dropped} baris di-drop: product_id tidak ada di dim_product.")

    # customer, territory, promotion: LEFT (boleh NULL di fact)
    df = df.merge(dim_customer,  on="customer_id",      how="left")
    df = df.merge(dim_territory, on="territory_id",     how="left")
    df = df.merge(
        dim_promotion,
        left_on="special_offer_id",
        right_on="special_offer_id",
        how="left",
    )

    # --- Cek duplikasi sales_order_detail_id dengan online yang sudah ada di DWH ---
    existing_ids = pd.read_sql(
        "SELECT sales_order_detail_id FROM dwh.fact_sales", engine
    )["sales_order_detail_id"]

    dupes = df["sales_order_detail_id"].isin(existing_ids)
    if dupes.any():
        print(
            f"[WARN] {dupes.sum()} baris di-skip: sales_order_detail_id sudah "
            f"ada di fact_sales (mungkin overlap dengan online sales)."
        )
        df = df[~dupes]

    if df.empty:
        print("[SKIP] Tidak ada baris baru offline yang bisa di-insert setelah dedup.")
        return

    out = df[TARGET_COLS]

    # APPEND (bukan TRUNCATE) — online sales sudah ada, offline ditambahkan
    out.to_sql("fact_sales", engine, schema="dwh",
               if_exists="append", index=False)

    print(f"OK: dwh.fact_sales +{len(out):,} baris offline (source_channel='Store').")

    # Summary: verifikasi total per channel
    totals = pd.read_sql(
        "SELECT source_channel, COUNT(*) AS n FROM dwh.fact_sales GROUP BY source_channel",
        engine,
    )
    print("\n  Total fact_sales per channel sekarang:")
    print(totals.to_string(index=False))


if __name__ == "__main__":
    main()
