"""
03_gold_sentiment.py
==================================================================
SILVER -> GOLD SOURCE (domain: sentiment / Twitter review)

PENTING: gold di sini BUKAN data warehouse dimensional (tidak ada
dim_product/dim_date/fact_review yang dibuat di sini). Skema bintang &
tabelnya sudah dibuat terpisah oleh tim lain langsung di database --
tugas pipeline ini cuma menghasilkan 1 file parquet bersih, berisi:
  - natural key untuk setiap FK Fact Review (review_date -> DimDate,
    product_id -> DimProduct)
  - degenerate dimension (tweet_id, user_id, sentiment, lang, source)
  - measure (likes, retweets, replies, review_count, sentiment_score,
    engagement_count)

Kolom yang hanya berguna untuk audit di silver (created_at, user_handle,
tweet_text, product_name, product_category) TIDAK disertakan di sini
karena bukan kolom Fact Review -- atribut produk akan ikut otomatis
lewat JOIN ke DimProduct yang sudah ada di database.

Output: gold/sentiment.parquet
"""
import pandas as pd
from config import SILVER_DIR, GOLD_DIR

GOLD_COLS = [
    "tweet_id", "review_date", "product_id",
    "user_id", "sentiment", "lang", "source",
    "likes", "retweets", "replies",
    "review_count", "sentiment_score", "engagement_count",
]


def run():
    src = SILVER_DIR / "sentiment.parquet"
    if not src.exists():
        raise SystemExit(f"{src} tidak ditemukan -- jalankan 02_silver_sentiment.py dulu")

    df = pd.read_parquet(src)

    # --- QC ringan: pastikan grain & FK natural key lengkap ---
    n_dup = df["tweet_id"].duplicated().sum()
    if n_dup:
        print(f"[WARN] {n_dup} tweet_id duplikat ditemukan")

    n_unmatched = (df["product_id"] == -1).sum()
    if n_unmatched:
        print(f"[WARN] {n_unmatched} baris product_id = -1 (tidak cocok produk manapun) "
              f"-- tidak akan ter-mapping ke DimProduct")

    df = df[GOLD_COLS]

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GOLD_DIR / "sentiment.parquet"
    df.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris   : {len(df)}")
    print(f"     kolom   : {list(df.columns)}")


if __name__ == "__main__":
    run()
