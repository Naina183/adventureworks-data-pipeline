"""
03_gold_sales_offline.py
==================================================================
SILVER -> GOLD SOURCE (domain: sales_offline)

PENTING: gold di sini BUKAN data warehouse dimensional (tidak ada
dim_product/dim_customer/dim_territory/dim_promotion/fact_sales yang
dibuat di sini). Skema bintang & tabelnya sudah dibuat terpisah oleh
tim lain langsung di database -- tugas pipeline ini cuma menghasilkan
1 file parquet bersih, berisi:
  - natural key untuk setiap FK Fact Sales (order_date -> DimDate,
    product_id -> DimProduct, customer_id -> DimCustomer,
    territory_id -> DimTerritory, special_offer_id -> DimPromotion)
  - degenerate dimension (sales_order_id, sales_order_detail_id,
    source_channel)
  - measure line-level (order_qty, unit_price, unit_price_discount,
    line_total, gross_sales_amount, discount_amount)

Kolom yang hanya berguna untuk audit di silver (product_name) TIDAK
disertakan di sini karena bukan kolom Fact Sales -- product_name akan
ikut otomatis lewat JOIN ke DimProduct yang sudah ada di database.

Output: gold/sales_offline.parquet
"""
import pandas as pd
from config import SILVER_DIR, GOLD_DIR

GOLD_COLS = [
    "sales_order_id", "sales_order_detail_id", "order_date", "source_channel",
    "customer_id", "territory_id", "special_offer_id", "product_id",
    "order_qty", "unit_price", "unit_price_discount",
    "gross_sales_amount", "discount_amount", "line_total",
]

FK_COLS = ["product_id", "customer_id", "territory_id", "special_offer_id"]


def run():
    src = SILVER_DIR / "sales_offline.parquet"
    if not src.exists():
        raise SystemExit(f"{src} tidak ditemukan -- jalankan 02_silver_sales_offline.py dulu")

    df = pd.read_parquet(src)

    # --- Normalisasi order_date jadi tanggal murni (cocok dengan DimDate.full_date) ---
    df["order_date"] = pd.to_datetime(df["order_date"]).dt.date

    # --- QC ringan: pastikan grain & FK natural key lengkap ---
    n_dup = df["sales_order_detail_id"].duplicated().sum()
    if n_dup:
        print(f"[WARN] {n_dup} sales_order_detail_id duplikat ditemukan")

    for col in FK_COLS:
        n_null = df[col].isna().sum()
        if n_null:
            print(f"[WARN] {n_null} baris dengan {col} kosong -- tidak akan ter-mapping ke dimensi")

    df = df[GOLD_COLS]

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GOLD_DIR / "sales_offline.parquet"
    df.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     baris   : {len(df)}")
    print(f"     kolom   : {list(df.columns)}")


if __name__ == "__main__":
    run()
