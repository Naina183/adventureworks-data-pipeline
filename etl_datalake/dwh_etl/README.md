# ETL Pipeline — Data Warehouse AdventureWorks (Online Sales + Review)

Pipeline batch **full-reload** untuk membangun data warehouse galaxy schema
dari source AdventureWorks (PostgreSQL).

## Arsitektur

```
AdventureWorks (source)              STAGING                 DATA WAREHOUSE
  sales.salesorderheader  ─┐
  sales.salesorderdetail  ─┴─► staging.online_sales ──────► dwh.fact_sales
                                                              ▲ ▲ ▲ ▲ ▲
  production.product       ──────────────────────────► dwh.dim_product
  sales.customer           ──────────────────────────► dwh.dim_customer
  sales.salesterritory     ──────────────────────────► dwh.dim_territory
  sales.specialoffer       ──────────────────────────► dwh.dim_promotion
  (generate_series)        ──────────────────────────► dwh.dim_date

  data lake gold parquet   ──(pandas)──────────────────► dwh.fact_review
  (sentiment_gold.parquet)                                 ▲ (date + product)
```

- **Online sales** → lewat staging PostgreSQL (sesuai skenario "ETL langsung").
- **Dimensi** → di-load langsung source→DWH (reference data, tidak perlu staging),
  dan di-load **lengkap** supaya FactReview & (nanti) offline sales tetap ketemu key-nya.
- **FactReview** → datang dari data lake (file parquet), jadi dibaca via pandas.
  Belum ada datanya sekarang → step-nya **auto-skip**, struktur tabel tetap siap.

## Scope saat ini
- FactSales **ONLINE only** (`onlineorderflag = 1`). Offline belum termasuk.
- Semua 5 dimensi.
- FactReview: struktur + load script siap, data menyusul dari data lake.

## Prasyarat
- PostgreSQL berisi AdventureWorks (schema `production`, `sales`).
- Source, staging, dan DWH berada di **satu database yang sama** (beda schema).
- Python 3.9+

```bash
pip install -r requirements.txt
```

## Konfigurasi (environment variable)
```bash
export PGHOST=host-kampus
export PGPORT=5432
export PGDATABASE=adventureworks
export PGUSER=namauser
export PGPASSWORD=passwordmu

# opsional
export DIM_DATE_START=2011-01-01
export DIM_DATE_END=2027-12-31
export FACT_REVIEW_GOLD_PATH=/path/ke/gold/sentiment_gold.parquet
```
Kalau tidak di-set, dipakai default di `config.py`.

## Cara menjalankan
```bash
# semua sekaligus
python run_all.py

# atau per langkah
python 00_create_schema.py
python 01_extract_online_to_staging.py
python 02_load_dimensions.py
python 03_load_fact_sales.py
python 04_load_fact_review.py        # auto-skip kalau gold parquet belum ada
```

## Keputusan desain (bahan defend)
- **date_key = YYYYMMDD (smart key)** → load fact tidak perlu lookup tanggal,
  cukup format `order_date`. Human-readable, standar di DWH.
- **PK fact = natural key** (`sales_order_detail_id` / `tweet_id`) → tidak bikin
  surrogate sales_key/review_key yang redundant.
- **Kolom turunan dihitung saat load**, bukan disimpan di staging
  (`gross_sales_amount = order_qty*unit_price`, `discount_amount = gross - line_total`).
- **`unit_price_discount` & `sentiment_score` non-additive** → di Power BI pakai
  AVERAGE, bukan SUM.
- **Full-reload**: tiap run schema dibangun ulang → hasil deterministik & mudah
  dijelaskan. (Catatan: `TRUNCATE ... CASCADE` di step dimensi ikut mengosongkan
  fact; `run_all.py` selalu reload fact setelahnya, jadi konsisten.)

## Catatan kompatibilitas
- Nama schema/kolom mengikuti **AdventureWorks port PostgreSQL** (lowercase,
  `salesterritory."group"` di-quote karena reserved word). Kalau port-mu beda,
  sesuaikan nama di file SQL & `02_load_dimensions.py`.
- `DIM_DATE_END` harus mencakup tanggal tweet dummy; default 2027 sudah aman
  untuk data "masa kini". Kalau tweet bertanggal di luar range, FK akan gagal —
  lebarkan range-nya.
