"""
03_gold_interaction.py
==================================================================
SILVER -> GOLD SOURCE (domain: interaction)

PENTING: gold di sini BUKAN data warehouse dimensional (tidak ada
dim_product/dim_date/fact_interaction yang dibuat di sini). Skema bintang
& tabelnya sudah dibuat terpisah oleh tim lain langsung di database --
tugas pipeline ini cuma menghasilkan 1 file parquet bersih, berisi:
  - natural key untuk setiap FK Fact Interaction (interaction_date ->
    DimDate, product_id -> DimProduct)
  - measure (search_count, product_view_count, click_count,
    add_to_cart_count, wishlist_count, share_count,
    total_interaction_count)

Kolom yang hanya berguna untuk audit di silver (product_name) TIDAK
disertakan di sini karena bukan kolom Fact Interaction -- product_name
akan ikut otomatis lewat JOIN ke DimProduct yang sudah ada di database.

Output: gold/interaction.parquet
"""
import pandas as pd
from config import SILVER_DIR, GOLD_DIR

GOLD_COLS = [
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

COUNT_COLS = [
    "search_count",
    "product_view_count",
    "click_count",
    "add_to_cart_count",
    "wishlist_count",
    "share_count",
]


def run():
    src = SILVER_DIR / "interaction.parquet"
    if not src.exists():
        raise SystemExit(
            f"{src} tidak ditemukan -- jalankan 02_silver_interaction.py dulu"
        )

    df = pd.read_parquet(src)

    # --- Validasi kolom Gold Source tersedia ---
    missing = [c for c in GOLD_COLS if c not in df.columns]
    if missing:
        raise SystemExit(f"Kolom Gold Source tidak ditemukan: {missing}")

    # --- Ambil hanya kolom Gold Source ---
    df = df[GOLD_COLS]

    # --- Validasi jumlah baris ---
    n_rows = len(df)
    if n_rows == 0:
        raise SystemExit("[GAGAL] Gold Source memiliki 0 baris")

    # --- Validasi total_interaction_count ---
    calc_total = df[COUNT_COLS].sum(axis=1)
    mismatch = (df["total_interaction_count"] != calc_total).sum()
    if mismatch > 0:
        raise SystemExit(
            f"[GAGAL] {mismatch} baris memiliki total_interaction_count tidak sesuai "
            f"dengan hasil penjumlahan kolom count"
        )

    print(f"[INFO] total_interaction_count valid untuk semua baris")

    # --- Output ---
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GOLD_DIR / "interaction.parquet"
    df.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris   : {len(df)}")
    print(f"     kolom   : {list(df.columns)}")


if __name__ == "__main__":
    run()
