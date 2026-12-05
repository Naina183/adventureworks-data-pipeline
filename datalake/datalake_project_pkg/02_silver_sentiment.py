"""
02_silver_sentiment.py
==============================================================
BRONZE -> SILVER  (domain: sentiment / Twitter review)

PERUBAHAN dari versi sebelumnya:
  1. `tweet_text` TIDAK lagi ikut ke parquet final -- teks tetap dipakai
     internal untuk product matching & VADER scoring, tapi dibuang
     sebelum disimpan. Fact table sebaiknya tetap "narrow"; kalau perlu
     trace teks aslinya, query balik via tweet_id ke file mentah di
     rawdata/bronze.
  2. FIX BUG: ProductID 876 di PRODUCT_CATALOG sebelumnya salah di-
     mapping ke "Fender Set - Mountain". ProductID asli AdventureWorks
     untuk produk itu adalah 878 (876 = "Hitch Rack - 4-Bike", produk
     yang berbeda). Sudah diperbaiki di bawah.
     CATATAN: ProductID 921 & 922 (Mountain/Road Tire Tube) belum bisa
     dipastikan 100% lewat referensi publik -- tolong verifikasi langsung
     ke database kamu: SELECT productid, name FROM production.product
     WHERE name LIKE '%Tire Tube%';

Sumber  : bronze/sentiment/**/*.json  (atau *.csv)
Output  : silver/sentiment.parquet
"""
import pandas as pd
from config import BRONZE_DIR, SILVER_DIR
from utils import load_any, word_count

MIN_WORDS = 3

# --------------------------------------------------------------------------
# REFERENSI PRODUK ADVENTUREWORKS
# production.product JOIN production.productsubcategory
#                    JOIN production.productcategory
# --------------------------------------------------------------------------
PRODUCT_CATALOG = {
    "Sport-100 Helmet, Red":   (707, "Sport-100 Helmet, Red",   "Accessories"),
    "Sport-100 Helmet, Black": (708, "Sport-100 Helmet, Black", "Accessories"),
    "Sport-100 Helmet, Blue":  (711, "Sport-100 Helmet, Blue",  "Accessories"),
    "AWC Logo Cap":            (712, "AWC Logo Cap",            "Clothing"),
    "Water Bottle - 30 oz.":   (870, "Water Bottle - 30 oz.",   "Accessories"),
    "Mountain Bottle Cage":    (871, "Mountain Bottle Cage",    "Accessories"),
    "Patch Kit/8 Patches":     (873, "Patch Kit/8 Patches",     "Accessories"),
    "Fender Set - Mountain":   (878, "Fender Set - Mountain",   "Accessories"),  # FIXED: was 876
    "Mountain Tire Tube":      (921, "Mountain Tire Tube",      "Accessories"),  # TODO: verify
    "Road Tire Tube":          (922, "Road Tire Tube",          "Accessories"),  # TODO: verify
}

_SORTED_PRODUCTS = sorted(PRODUCT_CATALOG.keys(), key=len, reverse=True)

LANGUAGE_NAMES = {"en": "English", "id": "Bahasa Indonesia"}
SOURCE_TYPES   = {"Twitter/X": "Social Media"}


def _match_product(text: str):
    for name in _SORTED_PRODUCTS:
        if name in text:
            return PRODUCT_CATALOG[name]
    return (None, None, None)


def _add_sentiment(df: pd.DataFrame) -> pd.DataFrame:
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    except ImportError:
        raise SystemExit(
            "Library vaderSentiment belum terinstal.\n"
            "Jalankan:  pip install vaderSentiment"
        )

    sia = SentimentIntensityAnalyzer()

    def _score(text):
        scores = sia.polarity_scores(str(text))
        compound = scores["compound"]
        if compound >= 0.05:
            label = "positive"
        elif compound <= -0.05:
            label = "negative"
        else:
            label = "neutral"
        score = round((compound + 1) / 2, 3)
        return label, score

    results = df["tweet_text"].apply(_score)
    df["sentiment_label"] = results.apply(lambda x: x[0])
    df["sentiment_score"] = results.apply(lambda x: x[1])
    return df


def run():
    bronze_dir = BRONZE_DIR / "sentiment"
    files = sorted(
        list(bronze_dir.rglob("*.json")) +
        list(bronze_dir.rglob("*.csv"))
    )
    if not files:
        raise SystemExit(
            f"Tidak ada file JSON/CSV di {bronze_dir}\n"
            "Jalankan 01_ingest_to_bronze.py terlebih dahulu."
        )

    dfs = []
    for f in files:
        df = load_any(f)
        dfs.append(df)
        print(f"[READ] {f.relative_to(BRONZE_DIR)}: {len(df)} baris")

    df_all = pd.concat(dfs, ignore_index=True)
    n_raw = len(df_all)

    required = {"tweet_id", "tweet_text"}
    missing = required - set(df_all.columns)
    if missing:
        raise SystemExit(f"Kolom wajib tidak ditemukan: {missing}")

    wc = word_count(df_all["tweet_text"])
    df_all = df_all[wc >= MIN_WORDS].copy()
    n_after_outlier = len(df_all)

    # --- Product matching (masih butuh tweet_text di tahap ini) ---
    matched = df_all["tweet_text"].apply(_match_product)
    df_all["product_id"]       = matched.apply(lambda x: x[0])
    df_all["product_name"]     = matched.apply(lambda x: x[1])
    df_all["product_category"] = matched.apply(lambda x: x[2])

    n_no_product = df_all["product_id"].isna().sum()
    if n_no_product > 0:
        print(f"[WARN] {n_no_product} tweet tidak cocok dengan produk manapun "
              f"-- akan diisi 'Unknown'")
        df_all["product_id"]       = df_all["product_id"].fillna(-1).astype("int64")
        df_all["product_name"]     = df_all["product_name"].fillna("Unknown")
        df_all["product_category"] = df_all["product_category"].fillna("Unknown")
    else:
        df_all["product_id"] = df_all["product_id"].astype("int64")

    # --- Sentiment scoring (masih butuh tweet_text di tahap ini) ---
    print("[INFO] Menghitung sentiment via VADER ...")
    df_all = _add_sentiment(df_all)

    df_all["created_at"]  = pd.to_datetime(df_all["created_at"])
    df_all["review_date"] = df_all["created_at"].dt.date
    df_all["user_id"]     = pd.to_numeric(df_all["user_id"]).astype("int64")
    for c in ["likes", "retweets", "replies"]:
        if c in df_all.columns:
            df_all[c] = pd.to_numeric(df_all[c]).astype("int64")

    df_all["review_count"]     = 1
    df_all["engagement_count"] = (
        df_all.get("likes", 0) +
        df_all.get("retweets", 0) +
        df_all.get("replies", 0)
    )

    df_all["language_name"] = df_all["lang"].map(LANGUAGE_NAMES).fillna("Unknown")
    df_all["source_type"]   = df_all["source"].map(SOURCE_TYPES).fillna("Unknown")

    df_all = df_all.drop_duplicates(subset="tweet_id")
    n_final = len(df_all)

    # --- Susun kolom silver -- tweet_text TIDAK disertakan ---
    col_order = [
        "tweet_id", "created_at", "review_date",
        "product_id", "product_name", "product_category",
        "user_id", "user_handle",
        "sentiment_label", "sentiment_score",
        "likes", "retweets", "replies",
        "review_count", "engagement_count",
        "lang", "language_name",
        "source", "source_type",
    ]
    df_all = df_all[[c for c in col_order if c in df_all.columns]]

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SILVER_DIR / "sentiment.parquet"
    df_all.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris mentah (bronze)            : {n_raw}")
    print(f"     dibuang (tweet < {MIN_WORDS} kata)       : {n_raw - n_after_outlier}")
    print(f"     dibuang (duplikat tweet_id)       : {n_after_outlier - n_final}")
    print(f"     baris final                       : {n_final}")
    print(f"     kolom final                       : {list(df_all.columns)}")


if __name__ == "__main__":
    run()
