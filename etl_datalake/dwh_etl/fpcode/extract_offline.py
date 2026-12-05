import pandas as pd
from sqlalchemy import create_engine
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
import sys
from datetime import datetime

print("=" * 60)
print("  EKSTRAKSI DATA OFFLINE - AdventureWorks")
print("=" * 60)

# ─────────────────────────────────────────────
# STEP 1 — Konfigurasi Koneksi Database
# ─────────────────────────────────────────────
DB_HOST = os.getenv("PGHOST", "localhost")
DB_PORT = os.getenv("PGPORT", "5432")
DB_NAME = os.getenv("PGDATABASE", "adventureworks")
DB_USER = os.getenv("PGUSER", "postgres")
DB_PASS = os.getenv("PGPASSWORD", "")

OUTPUT_DIR  = "FPCODE"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "sales_offline_adventureworks.xlsx")

# ─────────────────────────────────────────────
# STEP 2 — Query Ekstrak Data Offline (Dengan JOIN)
# ─────────────────────────────────────────────
# Perhatikan tanda kutip tiga di bawah ini, ini wajib ada!
QUERY_OFFLINE = """
    SELECT
        soh.salesorderid AS "SalesOrderID",
        sod.salesorderdetailid AS "SalesOrderDetailID",
        soh.orderdate AS "OrderDate",
        soh.onlineorderflag AS "OnlineOrderFlag",
        soh.customerid AS "CustomerID",
        soh.territoryid AS "TerritoryID",
        sod.specialofferid AS "SpecialOfferID",
        sod.productid AS "ProductID",
        p.name AS "ProductName",
        sod.orderqty AS "OrderQty",
        sod.unitprice AS "UnitPrice",
        sod.unitpricediscount AS "UnitPriceDiscount",
        'Store' AS "source_channel",
        (sod.orderqty * sod.unitprice)
AS "gross_sales_amount",

(
    sod.orderqty *
    sod.unitprice *
    sod.unitpricediscount
)
AS "discount_amount",

(
    sod.orderqty *
    sod.unitprice *
    (1 - sod.unitpricediscount)
)
AS "line_total"

    FROM sales.salesorderheader soh
    JOIN sales.salesorderdetail sod
        ON soh.salesorderid = sod.salesorderid
    LEFT JOIN production.product p
        ON sod.productid = p.productid
    WHERE soh.onlineorderflag = FALSE
    ORDER BY soh.orderdate ASC;
"""

# ─────────────────────────────────────────────
# STEP 3 — Eksekusi & Simpan
# ─────────────────────────────────────────────
print("\n[STEP 1] Menghubungkan ke database PostgreSQL...")
try:
    conn_string = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    engine = create_engine(conn_string)
    print(f"  ✅ Berhasil membuat koneksi ke {DB_HOST}:{DB_PORT}")
except Exception as e:
    print(f"  ❌ Gagal membuat koneksi: {e}")
    sys.exit(1)

print("\n[STEP 2] Mengeksekusi query data offline...")
try:
    df = pd.read_sql_query(QUERY_OFFLINE, engine)
    print(f"  ✅ Query berhasil ditarik! Total: {len(df):,} baris.")
except Exception as e:
    print(f"  ❌ Query gagal: {e}")
    sys.exit(1)

print("\n[STEP 3] Validasi & Preprocessing data...")
if df.empty:
    print("  ❌ Tidak ada data ditemukan.")
    sys.exit(1)

if 'OrderDate' in df.columns:
    df['OrderDate'] = pd.to_datetime(df['OrderDate']).dt.strftime('%Y-%m-%d')

print("\n[STEP 4] Menyimpan ke Excel...")
os.makedirs(OUTPUT_DIR, exist_ok=True)
try:
    df.to_excel(OUTPUT_FILE, index=False, sheet_name="Sales Offline")
    print(f"  ✅ File disimpan: {OUTPUT_FILE}")
except Exception as e:
    print(f"  ❌ Gagal menyimpan Excel: {e}")
    sys.exit(1)

print("\n[STEP 5] Memformat tampilan Excel...")
try:
    wb = load_workbook(OUTPUT_FILE)
    ws = wb["Sales Offline"]

    HEADER_FILL  = PatternFill("solid", start_color="1F4E79")
    HEADER_FONT  = Font(name="Arial", bold=True, color="FFFFFF", size=10)
    CENTER_ALIGN = Alignment(horizontal="center", vertical="center")
    THIN_BORDER  = Border(left=Side(style="thin", color="BFBFBF"), right=Side(style="thin", color="BFBFBF"), top=Side(style="thin", color="BFBFBF"), bottom=Side(style="thin", color="BFBFBF"))

    for cell in ws[1]:
        cell.font      = HEADER_FONT
        cell.fill      = HEADER_FILL
        cell.alignment = CENTER_ALIGN
        cell.border    = THIN_BORDER

    for col in ws.columns:
        max_len = max((len(str(cell.value)) if cell.value is not None else 0) for cell in col)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 35)

    ws.freeze_panes = "A2"
    wb.save(OUTPUT_FILE)
    print(f"  ✅ Formatting selesai!")
except Exception as e:
    print(f"  ⚠️ Formatting dilewati: {e}")

print("\n" + "=" * 60)
print("  ✅ EKSTRAKSI SELESAI!")
print("=" * 60)