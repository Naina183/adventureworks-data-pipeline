"""
02_silver_sales_offline.py
==================================================================
BRONZE -> SILVER (domain: sales_offline)

Grain: 1 baris = 1 sales order detail line (SalesOrderID +
SalesOrderDetailID sebagai degenerate dimension), sesuai Fact Sales
pada star schema terbaru.

Star schema terbaru TIDAK punya kolom header-level (SubTotal, TaxAmt,
Freight, TotalDue, SalesPersonID, BillToAddressID, ShipToAddressID,
ShipMethodID, Status, DueDate, ShipDate, DimSalesperson) -- semua itu
dibuang. Yang dipertahankan hanya kolom yang dipakai Fact Sales (FK
natural key + degenerate dim + measure line-level).

`source_channel` (nilai "Store") sudah disertakan langsung dari sumber
(rawdata/extract_offline.py), bukan di-hardcode di tahap silver ini --
silver tinggal meneruskannya apa adanya.

Output: silver/sales_offline.parquet
"""
import pandas as pd
from config import BRONZE_DIR, SILVER_DIR
from utils import load_any

KEEP_COLS = [
    "SalesOrderID", "SalesOrderDetailID", "OrderDate", "OnlineOrderFlag",
    "CustomerID", "TerritoryID", "SpecialOfferID",
    "ProductID", "ProductName",
    "OrderQty", "UnitPrice", "UnitPriceDiscount",
    "gross_sales_amount", "discount_amount", "line_total",
    "source_channel",
]

NUMERIC_COLS = ["UnitPrice", "UnitPriceDiscount",
                "gross_sales_amount", "discount_amount", "line_total"]

ID_INT_COLS = [
    "SalesOrderID", "SalesOrderDetailID", "CustomerID", "TerritoryID",
    "SpecialOfferID", "ProductID", "OrderQty",
]

# Rename ke snake_case sesuai nama kolom natural key/measure di Fact Sales
RENAME_TO_SCHEMA = {
    "SalesOrderID": "sales_order_id",
    "SalesOrderDetailID": "sales_order_detail_id",
    "OrderDate": "order_date",
    "CustomerID": "customer_id",
    "TerritoryID": "territory_id",
    "SpecialOfferID": "special_offer_id",
    "ProductID": "product_id",
    "ProductName": "product_name",
    "OrderQty": "order_qty",
    "UnitPrice": "unit_price",
    "UnitPriceDiscount": "unit_price_discount",
}


def run():
    bronze_dir = BRONZE_DIR / "sales_offline"
    files = sorted(
        list(bronze_dir.rglob("*.xlsx")) +
        list(bronze_dir.rglob("*.xls")) +
        list(bronze_dir.rglob("*.csv"))
    )
    if not files:
        raise SystemExit(
            f"Tidak ada file di {bronze_dir} -- jalankan 01_ingest_to_bronze.py dulu"
        )

    # --- Baca & gabungkan semua file ---
    dfs = []
    for f in files:
        df = load_any(f)
        dfs.append(df)
        print(f"[READ] {f.relative_to(BRONZE_DIR)}: {len(df)} baris")

    df_all = pd.concat(dfs, ignore_index=True)
    n_raw = len(df_all)

    # --- Filter kolom yang diperlukan Fact Sales (buang noise) ---
    missing_required = [c for c in KEEP_COLS if c not in df_all.columns
                         and c != "OnlineOrderFlag"]
    if missing_required:
        raise SystemExit(f"Kolom wajib tidak ditemukan di sumber: {missing_required}")

    keep = [c for c in KEEP_COLS if c in df_all.columns]
    df_all = df_all[keep]

    # --- Buang baris tanpa SalesOrderID; filter offline saja ---
    df_all = df_all.dropna(subset=["SalesOrderID"])
    if "OnlineOrderFlag" in df_all.columns:
        df_all = df_all[df_all["OnlineOrderFlag"] == False].copy()
        df_all = df_all.drop(columns=["OnlineOrderFlag"])

    # --- Konversi tipe data ---
    df_all["OrderDate"] = pd.to_datetime(df_all["OrderDate"])

    for col in NUMERIC_COLS:
        if col in df_all.columns:
            df_all[col] = pd.to_numeric(df_all[col])

    for col in ID_INT_COLS:
        if col in df_all.columns:
            df_all[col] = pd.to_numeric(df_all[col], errors="coerce").astype("Int64")

    # --- Dedup (grain = SalesOrderDetailID) ---
    df_all = df_all.drop_duplicates(subset=["SalesOrderDetailID"])
    n_final = len(df_all)

    # --- Rename ke snake_case sesuai Fact Sales ---
    df_all = df_all.rename(columns=RENAME_TO_SCHEMA)

    # --- Susun urutan kolom silver ---
    col_order = [
        "sales_order_id", "sales_order_detail_id", "order_date", "source_channel",
        "customer_id", "territory_id", "special_offer_id",
        "product_id", "product_name",
        "order_qty", "unit_price", "unit_price_discount",
        "gross_sales_amount", "discount_amount", "line_total",
    ]
    df_all = df_all[[c for c in col_order if c in df_all.columns]]

    # --- Output ---
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SILVER_DIR / "sales_offline.parquet"
    df_all.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     grain          : sales_order_detail_id (detail level)")
    print(f"     baris mentah   : {n_raw}")
    print(f"     baris final    : {n_final}")
    print(f"     kolom final    : {list(df_all.columns)}")


if __name__ == "__main__":
    run()
