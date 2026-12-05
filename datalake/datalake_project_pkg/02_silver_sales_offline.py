"""
02_silver_sales_offline.py
==================================================================
BRONZE -> SILVER (domain: sales_offline)

PERUBAHAN dari versi sebelumnya:
  1. WAJIB grain SalesOrderDetailID (1 baris = 1 produk dalam 1 order).
     Kalau file di bronze ternyata cuma level header (gak ada ProductID/
     OrderQty), script BERHENTI dengan pesan jelas -- ini untuk mencegah
     kejadian "data kosong tapi gak ketahuan" seperti yang terjadi
     sebelumnya (raw file ternyata hasil extract lama, header-only).
  2. Kolom header yang gak dipakai di star schema kita (BillToAddressID,
     ShipToAddressID, ShipMethodID, DueDate, ShipDate, Status,
     SalesPersonID) dibuang di sini -- biar silver sudah dekat ke
     bentuk FactSales final, gak bawa noise yang gak akan dipakai.
  3. unit_price & unit_price_discount TETAP dipertahankan (keputusan
     final: disimpan untuk traceability/drill-down, walau non-additive
     -- jangan SUM() langsung di Power BI, pakai AVERAGE / weighted avg).
  4. OnlineOrderFlag dibuang setelah dipakai untuk filter -- karena
     domain script ini SELALU offline, gak perlu dibawa ke gold.

PRASYARAT: file di rawdata/bronze harus hasil extract_offline.py versi
JOIN (punya kolom ProductID, OrderQty, UnitPrice, LineTotal). Kalau
masih file lama (header-only), jalankan ulang extract_offline.py dulu.

Output: silver/sales_offline.parquet
"""
import pandas as pd
from config import BRONZE_DIR, SILVER_DIR
from utils import load_any

# Kolom yang dipertahankan -- sudah dipangkas, cuma yang relevan ke FactSales
KEEP_COLS = [
    "SalesOrderID", "OrderDate", "OnlineOrderFlag",
    "CustomerID", "TerritoryID",
    "SalesOrderDetailID", "SpecialOfferID",
    "ProductID", "ProductName",
    "OrderQty", "UnitPrice", "UnitPriceDiscount", "LineTotal",
]

# Normalisasi nama kolom kalau sumbernya pakai alias lowercase (dari
# query extract_offline.py versi tertentu)
RENAME_ALIASES = {
    "sub_total": "SubTotal", "tax_amt": "TaxAmt",
    "total_due": "TotalDue", "freight": "Freight",
}

NUMERIC_COLS = ["UnitPrice", "UnitPriceDiscount", "LineTotal"]

ID_INT_COLS = [
    "SalesOrderID", "SalesOrderDetailID", "CustomerID",
    "TerritoryID", "ProductID", "SpecialOfferID", "OrderQty",
]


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

    dfs = []
    for f in files:
        df = load_any(f)
        dfs.append(df)
        print(f"[READ] {f.relative_to(BRONZE_DIR)}: {len(df)} baris")

    df_all = pd.concat(dfs, ignore_index=True)
    n_raw = len(df_all)

    for old, new in RENAME_ALIASES.items():
        if old in df_all.columns and new not in df_all.columns:
            df_all = df_all.rename(columns={old: new})
        elif old in df_all.columns:
            df_all = df_all.drop(columns=[old])

    # --- GUARD: wajib level detail, supaya gak kejadian kayak kemarin lagi ---
    if "ProductID" not in df_all.columns or "OrderQty" not in df_all.columns:
        raise SystemExit(
            "\n[STOP] File di bronze cuma level header (gak ada kolom "
            "ProductID/OrderQty).\n"
            "       FactSales kita butuh grain SalesOrderDetailID.\n"
            "       Langkah perbaikan:\n"
            "         1. Jalankan ulang extract_offline.py (versi dengan JOIN ke\n"
            "            sales.salesorderdetail & production.product) terhadap database.\n"
            "         2. Jalankan ulang 01_ingest_to_bronze.py.\n"
            "         3. Ulangi step ini.\n"
        )

    keep = [c for c in KEEP_COLS if c in df_all.columns]
    df_all = df_all[keep]

    df_all = df_all.dropna(subset=["SalesOrderID", "SalesOrderDetailID"])

    if "OnlineOrderFlag" in df_all.columns:
        df_all = df_all[df_all["OnlineOrderFlag"] == False].copy()
        df_all = df_all.drop(columns=["OnlineOrderFlag"])

    df_all["OrderDate"] = pd.to_datetime(df_all["OrderDate"])

    for col in NUMERIC_COLS:
        if col in df_all.columns:
            df_all[col] = pd.to_numeric(df_all[col])

    for col in ID_INT_COLS:
        if col in df_all.columns:
            df_all[col] = pd.to_numeric(df_all[col], errors="coerce").astype("Int64")

    df_all = df_all.drop_duplicates(subset=["SalesOrderDetailID"])
    n_final = len(df_all)

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    out_path = SILVER_DIR / "sales_offline.parquet"
    df_all.to_parquet(out_path, index=False)

    print(f"\n[OK] -> {out_path}")
    print(f"     grain          : SalesOrderDetailID (detail level)")
    print(f"     baris mentah   : {n_raw}")
    print(f"     baris final    : {n_final}")
    print(f"     kolom final    : {list(df_all.columns)}")


if __name__ == "__main__":
    run()
