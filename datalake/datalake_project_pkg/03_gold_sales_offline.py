"""
03_gold_sales_offline.py
==================================================================
SILVER -> GOLD (domain: sales_offline)

Grain FactSales kita adalah 1 baris = 1 produk dalam 1 order (sudah pas
dari silver), jadi gold di sini BUKAN bikin ringkasan/agregat -- tapi:
  1. Menghitung fakta turunan:
       gross_sales_amount = order_qty * unit_price
       discount_amount    = gross_sales_amount - line_total
     (Referensi: salesorderdetail.linetotal di AdventureWorks adalah
     computed column = OrderQty * UnitPrice * (1 - UnitPriceDiscount),
     sehingga rumus di atas konsisten dengan definisi resmi database.)
  2. Merapikan nama kolom ke snake_case + nama final FactSales --
     supaya identik dengan kolom yang nanti dihasilkan pipeline ETL
     sales ONLINE. Tujuannya: proses load ke data warehouse bisa pakai
     SATU struktur kolom yang sama untuk online & offline, tinggal
     pd.concat() atau insert ke fact table yang sama.

Output: gold/sales_offline_gold.parquet
"""
import pandas as pd
from config import SILVER_DIR, GOLD_DIR

RENAME_TO_FACT_SCHEMA = {
    "SalesOrderID":       "sales_order_id",
    "SalesOrderDetailID": "sales_order_detail_id",
    "OrderDate":          "order_date",
    "CustomerID":         "customer_id",
    "TerritoryID":        "territory_id",
    "SpecialOfferID":     "special_offer_id",
    "ProductID":          "product_id",
    "OrderQty":           "order_qty",
    "UnitPrice":          "unit_price",
    "UnitPriceDiscount":  "unit_price_discount",
    "LineTotal":          "line_total",
}

# Catatan: product_name SENGAJA tidak dibawa ke gold -- itu atribut
# DimProduct, bukan kolom FactSales. Kalau perlu verifikasi manual,
# cek di silver/sales_offline.parquet.
FACT_COLUMN_ORDER = [
    "sales_order_id", "sales_order_detail_id", "order_date",
    "product_id", "customer_id", "territory_id", "special_offer_id",
    "source_channel",
    "order_qty", "unit_price", "unit_price_discount", "line_total",
    "gross_sales_amount", "discount_amount",
]


def run():
    in_path = SILVER_DIR / "sales_offline.parquet"
    if not in_path.exists():
        raise SystemExit(f"{in_path} tidak ditemukan -- jalankan 02_silver_sales_offline.py dulu")

    df = pd.read_parquet(in_path)
    df = df.rename(columns=RENAME_TO_FACT_SCHEMA)

    # --- Fakta turunan ---
    df["gross_sales_amount"] = df["order_qty"] * df["unit_price"]
    df["discount_amount"]    = df["gross_sales_amount"] - df["line_total"]

    # --- Degenerate dimension: channel (domain ini selalu offline/store) ---
    df["source_channel"] = "Store"

    df = df[[c for c in FACT_COLUMN_ORDER if c in df.columns]]

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    out_path = GOLD_DIR / "sales_offline_gold.parquet"
    df.to_parquet(out_path, index=False)

    print(f"[OK] -> {out_path}")
    print(f"     baris            : {len(df)}")
    print(f"     kolom            : {list(df.columns)}")
    print(f"     total gross      : {df['gross_sales_amount'].sum():,.2f}")
    print(f"     total discount   : {df['discount_amount'].sum():,.2f}")
    print(f"     total net (line) : {df['line_total'].sum():,.2f}")


if __name__ == "__main__":
    run()
