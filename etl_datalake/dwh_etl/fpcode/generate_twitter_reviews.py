"""
generate_twitter_reviews.py
============================
Generator data dummy review Twitter/X untuk Review Datamart (Sumber Data 3).

Ketentuan tugas:
- Minimal 10 produk
- ~100 tweet per produk (~1000 tweet total)
- Tiap tweet punya sentimen: positif / negatif
- Mengacu ke produk AdventureWorks supaya bisa join ke DimProduct

Output: twitter_reviews.csv (di direktori tempat script dijalankan)

Catatan: product_id, product_name, product_category, sentiment, sentiment_score
TIDAK disertakan di output CSV/JSON mentah. Kolom-kolom tersebut ditambahkan
secara otomatis oleh 02_silver_sentiment.py pada tahap silver (product matching
dari teks tweet + sentiment scoring via VADER).
"""

import csv
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# ----------------------------------------------------------------------------
# KONFIGURASI
# ----------------------------------------------------------------------------
N_PRODUCTS         = 12             # minimal 10 (ketentuan tugas)
TWEETS_PER_PRODUCT = 100            # ~100 per produk
DATE_START         = datetime(2025, 1, 1)
DATE_END           = datetime(2026, 6, 1)
RANDOM_SEED        = 42

OUTPUT_CSV = "twitter_reviews.csv"

random.seed(RANDOM_SEED)

# ----------------------------------------------------------------------------
# DAFTAR PRODUK -- nama saja, tanpa ID (ID akan di-resolve di silver)
# ----------------------------------------------------------------------------
PRODUCT_NAMES = [
    ("Fender Set - Mountain",   "Accessories"),
    ("AWC Logo Cap",            "Clothing"),
    ("Road Tire Tube",          "Accessories"),
    ("Mountain Bottle Cage",    "Accessories"),
    ("Sport-100 Helmet, Red",   "Accessories"),
    ("Sport-100 Helmet, Blue",  "Accessories"),
    ("Patch Kit/8 Patches",     "Accessories"),
    ("Sport-100 Helmet, Black", "Accessories"),
    ("Water Bottle - 30 oz.",   "Accessories"),
    ("Mountain Tire Tube",      "Accessories"),
    ("AWC Logo Cap",            "Clothing"),
    ("Road Tire Tube",          "Accessories"),
]

# ----------------------------------------------------------------------------
# TEMPLATE TWEET
# ----------------------------------------------------------------------------
POSITIVE_TEMPLATES = [
    "Just got my {p} and honestly it's worth every penny. So happy with this purchase!",
    "Riding with the {p} for a week now, build quality is top notch. Highly recommend.",
    "Can't believe how good the {p} feels. Best decision this year.",
    "Shoutout to AdventureWorks, the {p} exceeded my expectations. 10/10",
    "The {p} arrived early and looks even better in person. Loving it!",
    "If you're on the fence about the {p}, just buy it. Absolutely brilliant.",
    "Upgraded to the {p} and the difference is night and day. Smooth and reliable.",
    "Customer service was great and the {p} itself is fantastic. Will buy again.",
    "Akhirnya beli {p} dan nggak nyesel, kualitasnya mantap banget!",
    "Baru nyoba {p}, nyaman dan awet. Recommended buat yang nyari yang bagus.",
    "{p} ini value for money banget, harga sebanding kualitas. Suka!",
    "Two thumbs up for the {p}. Solid, durable, and stylish.",
    "My {p} survived a brutal trail today without a scratch. Impressed!",
    "Been telling all my friends to get the {p}. Such great quality.",
    "The {p} is comfortable, well made, and looks amazing. No complaints at all.",
    "Five stars for the {p}. Fast shipping and great packaging too.",
    "Honestly the {p} changed my rides for the better. Pure quality.",
    "Pengiriman cepat, packing rapi, dan {p}-nya berfungsi sempurna. Top!",
    "Love love love my new {p}. Already planning to buy another one.",
    "The {p} feels premium and performs even better. Money well spent.",
]

NEGATIVE_TEMPLATES = [
    "Really disappointed with the {p}. Broke after just two weeks. Not worth it.",
    "The {p} arrived damaged and support has been useless. Avoid.",
    "Overpriced and underwhelming. The {p} is not what I expected at all.",
    "My {p} started falling apart almost immediately. Poor quality control.",
    "Waited ages for the {p} and it doesn't even fit properly. Frustrating.",
    "The {p} looks nice but feels cheap. Regret buying it honestly.",
    "Worst purchase this year. The {p} stopped working in days.",
    "Kecewa banget sama {p}, baru dipakai sebentar udah rusak. Nggak recommend.",
    "Kualitas {p} jauh dari ekspektasi, harga mahal tapi gampang rusak.",
    "Barang {p} datang cacat, komplain malah dicuekin. Parah pelayanannya.",
    "The {p} has terrible build quality. Returning it first thing tomorrow.",
    "Do not buy the {p}. Mine failed on the very first ride.",
    "So much hype for nothing. The {p} is mediocre at best.",
    "The {p} is uncomfortable and the materials feel flimsy. Big letdown.",
    "Shipping took forever and the {p} came scratched. Very unhappy.",
    "I expected better from AdventureWorks. The {p} is a total dud.",
    "Pengiriman lama banget dan {p}-nya nggak sesuai deskripsi. Mengecewakan.",
    "The {p} squeaks and rattles constantly. Cannot recommend this.",
    "Saved up for the {p} and it's been nothing but problems. Waste of money.",
    "The {p} stopped functioning after one month. Quality is awful.",
]

HASHTAGS = [
    "#AdventureWorks", "#cycling", "#bikelife", "#mtb", "#roadbike",
    "#bikecommunity", "#review", "#productreview", "#sepeda", "#gowes",
]

USER_PREFIX = ["rider", "bike", "trail", "speed", "gowes", "pedal", "wheel",
               "cycle", "mtb", "road", "urban", "adventure", "fast", "epic"]
USER_SUFFIX = ["jake", "92", "official", "id", "_life", "mania", "diary",
               "_x", "21", "_pro", "addict", "kid", "_88", "guy", "girl"]

ID_WORDS = ["banget", "nggak", "mantap", "kecewa", "pengiriman",
            "barang", "harga", "kualitas", "recommend buat"]


def _make_handle():
    suffix = str(random.randint(1, 999)) if random.random() < 0.4 else ""
    return "@" + random.choice(USER_PREFIX) + random.choice(USER_SUFFIX) + suffix


def _random_dt(start, end):
    delta = end - start
    secs = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=secs)


def _build_tweet(product_name, sentiment):
    if sentiment == "positive":
        text = random.choice(POSITIVE_TEMPLATES).format(p=product_name)
    else:
        text = random.choice(NEGATIVE_TEMPLATES).format(p=product_name)
    parts = [text]
    if random.random() < 0.6:
        tags = random.sample(HASHTAGS, k=random.randint(1, 3))
        parts.append(" ".join(tags))
    return " ".join(parts).strip()


def generate():
    products = list(dict.fromkeys(PRODUCT_NAMES))  # unique, preserve order
    products = products[:N_PRODUCTS]

    if len(products) < 10:
        raise SystemExit("Produk kurang dari 10 -- tidak memenuhi ketentuan tugas.")

    rows = []
    for pname, _ in products:
        # Tentukan orientasi sentimen acak per produk supaya analisis lebih kaya
        pos_ratio = random.uniform(0.35, 0.80)
        for _ in range(TWEETS_PER_PRODUCT):
            sentiment_hint = "positive" if random.random() < pos_ratio else "negative"
            likes = random.randint(0, 500) if sentiment_hint == "positive" \
                    else random.randint(0, 120)

            text = _build_tweet(pname, sentiment_hint)
            lang = "id" if any(w in text.lower() for w in ID_WORDS) else "en"

            # Output TIDAK menyertakan product_id/category/sentiment/score --
            # kolom-kolom tersebut ditambahkan di silver oleh 02_silver_sentiment.py
            rows.append({
                "tweet_id":    uuid.uuid4().hex[:18],
                "created_at":  _random_dt(DATE_START, DATE_END)
                                   .strftime("%Y-%m-%d %H:%M:%S"),
                "user_handle": _make_handle(),
                "user_id":     random.randint(10_000_000, 99_999_999),
                "tweet_text":  text,
                "likes":       likes,
                "retweets":    random.randint(0, likes // 3 + 1),
                "replies":     random.randint(0, 50),
                "lang":        lang,
                "source":      "Twitter/X",
            })

    random.shuffle(rows)
    return rows


def main():
    rows = generate()
    fields = list(rows[0].keys())
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"[OK] {len(rows)} tweet -> {OUTPUT_CSV}")
    print(f"     kolom: {fields}")
    print("     (product_id, product_name, product_category, sentiment, sentiment_score")
    print("      akan ditambahkan di silver oleh 02_silver_sentiment.py)")


if __name__ == "__main__":
    main()
