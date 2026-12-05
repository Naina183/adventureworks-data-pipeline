"""
02_silver_sentiment.py
==============================================================
BRONZE -> SILVER  (domain: sentiment / Twitter review)

Sumber  : bronze/sentiment/**/*.json  (atau *.csv)
          Format mentah: 10 kolom saja -- TANPA product/sentiment info
          (tweet_id, created_at, user_handle, user_id, tweet_text,
           likes, retweets, replies, lang, source)

Output  : silver/sentiment.parquet

Catatan skema terbaru: DimLanguage dan DimSource SUDAH TIDAK ADA.
Pada star schema baru, `lang` dan `source` adalah degenerate dimension
langsung di Fact Review (kolom DD), bukan FK ke tabel dimensi terpisah.
Jadi tidak ada lagi enrichment language_name/source_type di sini.

Enrichment yang dilakukan di tahap silver ini:
  1. PRODUCT MATCHING
     Nama produk diekstrak dari tweet_text dengan keyword matching.
     product_id / product_name / product_category diambil dari referensi
     production schema AdventureWorks (tabel production.product +
     production.productsubcategory + production.productcategory).

  2. SENTIMENT SCORING  (via VADER)
     VADER (Valence Aware Dictionary and sEntiment Reasoner) menganalisis
     tweet_text dan menghasilkan compound score [-1.0 , +1.0].

     Cara VADER menentukan skor:
     ┌─────────────────────────────────────────────────────────────────────┐
     │ a. Lexicon  : ~7.500 kata/frasa dinilai valence -4 s.d. +4          │
     │    Contoh:  "great" = +3.1 , "terrible" = -3.4                     │
     │    Emoji sudah dimasukkan: 😍 positif, 😡 negatif                  │
     │ b. Heuristics yang memperkuat/memperlemah skor:                     │
     │    - HURUF KAPITAL → intensitas naik  ("GREAT" > "great")          │
     │    - Tanda seru    → intensitas naik  ("great!!!" > "great")       │
     │    - Degree mod.   → "very good" > "good" > "barely good"          │
     │    - Negasi        → "not good" membalik polaritas                  │
     │    - Konjungsi "but" → bagian setelah "but" lebih berbobot         │
     │ c. Compound score = weighted sum semua valence, dinormalisasi       │
     │    ke rentang [-1 , +1] menggunakan fungsi normalisasi VADER        │
     │ d. Label:                                                           │
     │    compound >= +0.05  →  "positive"                                │
     │    compound <= -0.05  →  "negative"                                │
     │    -0.05 < compound < +0.05  →  "neutral"                          │
     │ e. sentiment_score (0–1) = (compound + 1) / 2                      │
     │    Pemetaan: -1.0 → 0.0 (sangat negatif)                           │
     │              0.0  → 0.5 (netral)                                   │
     │              +1.0 → 1.0 (sangat positif)                           │
     └─────────────────────────────────────────────────────────────────────┘

Transformasi lain:
  - Filter kolom noise
  - Buang tweet < 3 kata (outlier)
  - Konversi tipe data
  - Tambah measure: review_count, engagement_count
  - Dedup per tweet_id
"""
import pandas as pd
from config import BRONZE_DIR, SILVER_DIR
from utils import load_any, word_count

MIN_WORDS = 3

# --------------------------------------------------------------------------
# REFERENSI PRODUK ADVENTUREWORKS
# production.product JOIN production.productsubcategory
#                    JOIN production.productcategory
#
# ProductID diambil dari database AdventureWorks standar.
# Setiap entri: product_name -> (product_id, product_category)
# --------------------------------------------------------------------------
PRODUCT_CATALOG = {
    "Sport-100 Helmet, Red":   (707, "Sport-100 Helmet, Red",   "Accessories"),
    "Sport-100 Helmet, Black": (708, "Sport-100 Helmet, Black", "Accessories"),
    "Sport-100 Helmet, Blue":  (711, "Sport-100 Helmet, Blue",  "Accessories"),
    "AWC Logo Cap":            (712, "AWC Logo Cap",            "Clothing"),
    "Water Bottle - 30 oz.":   (870, "Water Bottle - 30 oz.",   "Accessories"),
    "Mountain Bottle Cage":    (871, "Mountain Bottle Cage",    "Accessories"),
    "Patch Kit/8 Patches":     (873, "Patch Kit/8 Patches",     "Accessories"),
    "Fender Set - Mountain":   (876, "Fender Set - Mountain",   "Accessories"),
    "Mountain Tire Tube":      (921, "Mountain Tire Tube",      "Accessories"),
    "Road Tire Tube":          (922, "Road Tire Tube",          "Accessories"),
}

# Diurutkan dari nama terpanjang ke terpendek agar "Sport-100 Helmet, Red"
# tidak salah match ke "Sport-100 Helmet" kalau ada substring yang lebih pendek
_SORTED_PRODUCTS = sorted(PRODUCT_CATALOG.keys(), key=len, reverse=True)


def _match_product(text: str):
    """
    Cari nama produk pertama yang ditemukan di tweet_text.
    Return (product_id, product_name, product_category) atau (None, None, None).
    """
    for name in _SORTED_PRODUCTS:
        if name in text:
            return PRODUCT_CATALOG[name]
    return (None, None, None)


def _add_sentiment(df: pd.DataFrame) -> pd.DataFrame:
    """
    Hitung sentiment dan sentiment_score dari kolom tweet_text
    menggunakan VADER.

    compound  >= +0.05  -> "positive"
    compound  <= -0.05  -> "negative"
    otherwise           -> "neutral"

    sentiment_score = (compound + 1) / 2   # normalisasi ke [0, 1]
    """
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
    df["sentiment"] = results.apply(lambda x: x[0])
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

    # --- Baca & gabungkan semua file bronze ---
    dfs = []
    for f in files:
        df = load_any(f)
        dfs.append(df)
        print(f"[READ] {f.relative_to(BRONZE_DIR)}: {len(df)} baris")

    df_all = pd.concat(dfs, ignore_index=True)
    n_raw = len(df_all)

    # --- Pastikan kolom minimal ada ---
    required = {"tweet_id", "tweet_text"}
    missing = required - set(df_all.columns)
    if missing:
        raise SystemExit(f"Kolom wajib tidak ditemukan: {missing}")

    # --- Buang tweet < 3 kata ---
    wc = word_count(df_all["tweet_text"])
    df_all = df_all[wc >= MIN_WORDS].copy()
    n_after_outlier = len(df_all)

    # ---------------------------------------------------------------
    # ENRICHMENT 1: Product matching dari tweet_text
    # Sumber referensi: production schema AdventureWorks
    # ---------------------------------------------------------------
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

    # ---------------------------------------------------------------
    # ENRICHMENT 2: Sentiment scoring via VADER
    # ---------------------------------------------------------------
    print("[INFO] Menghitung sentiment via VADER ...")
    df_all = _add_sentiment(df_all)

    # --- Konversi tipe data ---
    df_all["created_at"] = pd.to_datetime(df_all["created_at"])
    df_all["review_date"] = df_all["created_at"].dt.date
    df_all["user_id"]    = pd.to_numeric(df_all["user_id"]).astype("int64")
    for c in ["likes", "retweets", "replies"]:
        if c in df_all.columns:
            df_all[c] = pd.to_numeric(df_all[c]).astype("int64")

    # --- Measure tambahan ---
    df_all["review_count"]     = 1
    df_all["engagement_count"] = (
        df_all.get("likes", 0) +
        df_all.get("retweets", 0) +
        df_all.get("replies", 0)
    )

    # --- Dedup ---
    df_all = df_all.drop_duplicates(subset="tweet_id")
    n_final = len(df_all)

    # --- Susun urutan kolom silver ---
    col_order = [
        "tweet_id", "created_at", "review_date",
        "product_id", "product_name", "product_category",
        "user_id", "user_handle",
        "tweet_text",
        "sentiment", "sentiment_score",
        "likes", "retweets", "replies",
        "review_count", "engagement_count",
        "lang", "source",
    ]
    df_all = df_all[[c for c in col_order if c in df_all.columns]]

    # --- Output ---
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SILVER_DIR / "sentiment.parquet"
    df_all.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris mentah (bronze)            : {n_raw}")
    print(f"     dibuang (tweet < {MIN_WORDS} kata)       : {n_raw - n_after_outlier}")
    print(f"     dibuang (duplikat tweet_id)       : {n_after_outlier - n_final}")
    print(f"     baris final                       : {n_final}")
    print(f"     kolom final                       : {list(df_all.columns)}")
    print(f"\n     === Sample Sentiment (5 baris) ===")
    sample = df_all[["tweet_text", "sentiment", "sentiment_score"]].head().copy()
    sample["tweet_text"] = sample["tweet_text"].str.encode("ascii", errors="replace").str.decode("ascii")
    print(sample.to_string(index=False))


if __name__ == "__main__":
    run()
