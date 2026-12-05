"""
02_silver_interaction.py
==================================================================
BRONZE -> SILVER (domain: interaction)

Sumber  : bronze/interaction/**/*.pdf
          Format mentah: tabel dengan kolom:
          interaction_date, product_id, product_name,
          search_count, product_view_count, click_count,
          add_to_cart_count, wishlist_count, share_count

Proses:
  1. Baca semua file PDF dari bronze/interaction/
  2. Ekstrak tabel dari setiap halaman PDF via pdfplumber
  3. Gabungkan semua halaman jadi satu DataFrame
  4. Bersihkan nama kolom (snake_case, sudah sesuai dari PDF)
  5. Konversi tipe data:
     - interaction_date -> datetime
     - product_id -> integer
     - kolom count -> integer
  6. Hitung total_interaction_count = jumlah 6 kolom count
  7. Validasi: tidak ada product_id / interaction_date null,
     kolom count tidak negatif
  8. Drop baris tidak valid dengan penjelasan

Output: silver/interaction.parquet
"""
import pdfplumber
import pandas as pd
from config import BRONZE_DIR, SILVER_DIR

COUNT_COLS = [
    "search_count",
    "product_view_count",
    "click_count",
    "add_to_cart_count",
    "wishlist_count",
    "share_count",
]

RAW_COLS = [
    "interaction_date",
    "product_id",
    "product_name",
    *COUNT_COLS,
]


def run():
    bronze_dir = BRONZE_DIR / "interaction"
    files = sorted(list(bronze_dir.rglob("*.pdf")))
    if not files:
        raise SystemExit(
            f"Tidak ada file PDF di {bronze_dir} -- jalankan 01_ingest_to_bronze.py dulu"
        )

    # --- Baca semua halaman dari semua file PDF ---
    rows = []
    for f in files:
        print(f"[READ] {f.relative_to(BRONZE_DIR)}")
        with pdfplumber.open(f) as pdf:
            for page_idx, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                for table in tables:
                    # Lewati header row (kolom pertama = interaction_date)
                    for row in table[1:]:
                        if len(row) == len(RAW_COLS):
                            rows.append(row)
        print(f"       {len(pdf.pages)} halaman diproses")

    if not rows:
        raise SystemExit("[GAGAL] Tidak ada data tabel yang diekstrak dari PDF")

    df_all = pd.DataFrame(rows, columns=RAW_COLS)
    n_raw = len(df_all)
    print(f"\n[INFO] Total baris dari PDF: {n_raw}")

    # --- Bersihkan whitespace ---
    for col in df_all.columns:
        df_all[col] = df_all[col].astype(str).str.strip()

    # --- Konversi tipe data ---
    df_all["interaction_date"] = pd.to_datetime(df_all["interaction_date"], errors="coerce")
    df_all["product_id"] = pd.to_numeric(df_all["product_id"], errors="coerce").astype("Int64")

    for col in COUNT_COLS:
        df_all[col] = pd.to_numeric(df_all[col], errors="coerce").astype("Int64")

    # --- Validasi ---
    n_before = len(df_all)

    # Drop baris dengan product_id kosong
    null_product = df_all["product_id"].isna()
    if null_product.any():
        print(f"[DROP] {null_product.sum()} baris dengan product_id kosong")
        df_all = df_all[~null_product].copy()

    # Drop baris dengan interaction_date kosong
    null_date = df_all["interaction_date"].isna()
    if null_date.any():
        print(f"[DROP] {null_date.sum()} baris dengan interaction_date kosong")
        df_all = df_all[~null_date].copy()

    # Cek kolom count negatif
    for col in COUNT_COLS:
        neg = df_all[col] < 0
        n_neg = neg.sum()
        if n_neg > 0:
            print(f"[DROP] {n_neg} baris dengan {col} negatif")
            df_all = df_all[~neg].copy()

    n_dropped = n_before - len(df_all)
    print(f"[INFO] Baris dibuang: {n_dropped}")
    print(f"[INFO] Baris final silver: {len(df_all)}")

    # --- Hitung total_interaction_count ---
    df_all["total_interaction_count"] = df_all[COUNT_COLS].sum(axis=1)

    # --- Urutkan kolom ---
    col_order = [
        "interaction_date",
        "product_id",
        "product_name",
        *COUNT_COLS,
        "total_interaction_count",
    ]
    df_all = df_all[col_order]

    print(f"[INFO] Kolom final: {list(df_all.columns)}")

    # --- Output ---
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SILVER_DIR / "interaction.parquet"
    df_all.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris   : {len(df_all)}")
    print(f"     kolom   : {list(df_all.columns)}")


if __name__ == "__main__":
    run()
