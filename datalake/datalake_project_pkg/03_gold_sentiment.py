"""
03_gold_sentiment.py
==================================================================
SILVER -> GOLD (domain: sentiment)

Grain FactReview kita adalah 1 baris = 1 tweet/review terhadap 1 produk
(sama seperti silver), jadi gold di sini juga TIDAK meringkas/aggregate
-- cukup menambahkan fakta turunan dan merapikan kolom ke struktur
FactReview final.

Fakta turunan yang dihitung di sini:
    positive_flag = 1 kalau sentiment_label == "positive", selain itu 0
    negative_flag = 1 kalau sentiment_label == "negative", selain itu 0

Catatan: product_name & product_category SENGAJA tidak dibawa ke gold --
itu atribut DimProduct, bukan kolom FactReview. DimProduct sebaiknya
tetap disumber dari production.product langsung (lebih otoritatif),
product_id di sini cukup jadi join key.

Output: gold/sentiment_gold.parquet
"""
import pandas as pd
from config import SILVER_DIR, GOLD_DIR

FACT_COLUMN_ORDER = [
    "tweet_id", "review_date", "product_id",
    "user_id", "user_handle",
    "sentiment_label", "sentiment_score",
    "positive_flag", "negative_flag",
    "likes", "retweets", "replies",
    "review_count", "engagement_count",
    "lang", "source",
]


def run():
    in_path = SILVER_DIR / "sentiment.parquet"
    if not in_path.exists():
        raise SystemExit(f"{in_path} tidak ditemukan -- jalankan 02_silver_sentiment.py dulu")

    df = pd.read_parquet(in_path)

    df["positive_flag"] = (df["sentiment_label"] == "positive").astype(int)
    df["negative_flag"] = (df["sentiment_label"] == "negative").astype(int)

    df = df[[c for c in FACT_COLUMN_ORDER if c in df.columns]]

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GOLD_DIR / "sentiment_gold.parquet"
    df.to_parquet(out_path, index=False)

    print(f"[OK] -> {out_path}")
    print(f"     baris           : {len(df)}")
    print(f"     kolom           : {list(df.columns)}")
    print(f"     positive        : {df['positive_flag'].sum()}")
    print(f"     negative        : {df['negative_flag'].sum()}")
    print(f"     avg sentiment   : {df['sentiment_score'].mean():.3f}")


if __name__ == "__main__":
    run()
