"""
STEP 5 - Load dwh.fact_interaction dari GOLD parquet data lake.

Membaca file parquet interaksi produk dari data lake (interaction.parquet),
melakukan mapping surrogate key (product_id -> product_key, interaction_date -> date_key),
memvalidasi konsistensi total_interaction_count, lalu memuat ke dwh.fact_interaction.

Gold source expected columns:
    interaction_date, product_id, search_count, product_view_count,
    click_count, add_to_cart_count, wishlist_count, share_count,
    total_interaction_count

Tidak ada degenerate dimension. Tidak mengharapkan product_name.
Hanya terhubung ke dim_date dan dim_product.
"""

import os

import pandas as pd

from config import get_engine, FACT_INTERACTION_GOLD_PATH

SOURCE_COLS = [
    "interaction_date",
    "product_id",
    "search_count",
    "product_view_count",
    "click_count",
    "add_to_cart_count",
    "wishlist_count",
    "share_count",
    "total_interaction_count",
]

TARGET_COLS = [
    "date_key",
    "product_key",
    "search_count",
    "product_view_count",
    "click_count",
    "add_to_cart_count",
    "wishlist_count",
    "share_count",
    "total_interaction_count",
]


def main():
    path = FACT_INTERACTION_GOLD_PATH

    if not os.path.exists(path):
        print(f"[SKIP] gold parquet interaction belum ada di '{path}'.")
        print("       Struktur dwh.fact_interaction sudah siap. Jalankan ulang step ini")
        print("       setelah pipeline data lake menghasilkan gold parquet-nya.")
        return

    df = pd.read_parquet(path)
    if df.empty:
        print("[SKIP] gold parquet interaction kosong, tidak ada yang di-load.")
        return

    engine = get_engine()

    # date_key (YYYYMMDD) dari interaction_date
    df["date_key"] = pd.to_datetime(df["interaction_date"]).dt.strftime("%Y%m%d").astype(int)

    # Validasi total_interaction_count
    calculated_total = (
        df["search_count"].fillna(0)
        + df["product_view_count"].fillna(0)
        + df["click_count"].fillna(0)
        + df["add_to_cart_count"].fillna(0)
        + df["wishlist_count"].fillna(0)
        + df["share_count"].fillna(0)
    )
    mismatches = df["total_interaction_count"].fillna(0) != calculated_total
    n_mismatch = mismatches.sum()
    if n_mismatch > 0:
        print(f"[WARN] {n_mismatch} baris memiliki total_interaction_count tidak sesuai.")
        print("       Melakukan koreksi: total_interaction_count dihitung ulang dari komponen.")
        df["total_interaction_count"] = calculated_total

    # lookup product_key dari dim_product
    dim_product = pd.read_sql(
        "SELECT product_id, product_key FROM dwh.dim_product", engine
    )
    before = len(df)
    df = df.merge(dim_product, on="product_id", how="inner")
    dropped_product = before - len(df)
    if dropped_product:
        print(f"[WARN] {dropped_product} baris di-drop: product_id tidak ada di dim_product.")

    # lookup date_key dari dim_date
    dim_date = pd.read_sql(
        "SELECT date_key FROM dwh.dim_date", engine
    )
    before = len(df)
    df = df.merge(dim_date, on="date_key", how="inner")
    dropped_date = before - len(df)
    if dropped_date:
        print(f"[WARN] {dropped_date} baris di-drop: date_key tidak ada di dim_date.")

    out = df[TARGET_COLS]

    with engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE TABLE dwh.fact_interaction;")
    out.to_sql("fact_interaction", engine, schema="dwh",
               if_exists="append", index=False)

    print(f"OK: dwh.fact_interaction ter-load {len(out):,} baris.")


if __name__ == "__main__":
    main()
