"""
STEP 4 - Load dwh.fact_review dari GOLD parquet data lake (sentiment.parquet).

Skema gold parquet yang aktual (dikonfirmasi dari output parquet pipeline datalake):
    tweet_id (str), review_date (object/date), product_id (int64), user_id (int64),
    sentiment (str), lang (str), source (str), likes (int64), retweets (int64),
    replies (int64), review_count (int64), sentiment_score (float64),
    engagement_count (int64)

CATATAN: kolom tanggal di parquet ini bernama 'review_date' (bukan 'date').
Sudah dikonfirmasi dari inspeksi langsung file gold.

Kalau file gold belum ada / kosong, step ini di-SKIP dengan rapi.
"""

import os

import pandas as pd

from config import get_engine, FACT_REVIEW_GOLD_PATH

TARGET_COLS = [
    "tweet_id", "date_key", "product_key", "user_id", "sentiment",
    "lang", "source", "likes", "retweets", "replies",
    "review_count", "sentiment_score", "engagement_count",
]


def main():
    path = FACT_REVIEW_GOLD_PATH

    if not os.path.exists(path):
        print(f"[SKIP] gold parquet review belum ada di '{path}'.")
        print("       Struktur dwh.fact_review sudah siap. Jalankan ulang step ini")
        print("       setelah pipeline data lake menghasilkan gold parquet-nya.")
        return

    df = pd.read_parquet(path)
    if df.empty:
        print("[SKIP] gold parquet review kosong, tidak ada yang di-load.")
        return

    engine = get_engine()

    # date_key (YYYYMMDD) dari kolom 'review_date' (nama aktual di parquet ini)
    df["date_key"] = pd.to_datetime(df["review_date"]).dt.strftime("%Y%m%d").astype(int)

    # lookup product_key dari dim_product (by natural key product_id)
    dim_product = pd.read_sql(
        "SELECT product_id, product_key FROM dwh.dim_product", engine
    )
    before = len(df)
    df = df.merge(dim_product, on="product_id", how="inner")
    dropped = before - len(df)
    if dropped:
        print(f"[WARN] {dropped} baris di-drop: product_id tidak ada di dim_product.")

    out = df[TARGET_COLS]

    with engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE TABLE dwh.fact_review;")
    out.to_sql("fact_review", engine, schema="dwh",
               if_exists="append", index=False)

    print(f"OK: dwh.fact_review ter-load {len(out):,} baris.")


if __name__ == "__main__":
    main()
