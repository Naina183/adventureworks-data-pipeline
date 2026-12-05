# Data Lake — Sales Offline & Sentiment (v2, mengikuti Star Schema baru)

## 1. Analisis Star Schema yang kamu buat

### Granularitas
- **Fact Sales** : 1 baris = 1 sales order detail line (`sales_order_id` +
  `sales_order_detail_id` sebagai degenerate dimension). Benar, ini grain
  standar untuk fact penjualan.
- **Fact Review** : 1 baris = 1 tweet/review (`tweet_id` sebagai degenerate
  dimension). Benar, konsisten dengan diskusi sebelumnya.

### Perbedaan dengan star schema versi sebelumnya

| | v1 (sebelumnya) | v2 (versi kamu sekarang) |
|---|---|---|
| FactSales | Sederhana: qty, unit_price, line_total, `SalesChannel` flag | Lengkap ala AdventureWorks: measure line-level + atribut header (subtotal, tax, freight, total_due) + `DimSalesperson`, `DimPromotion`, `DimChannel`, `DimTerritory`, `DimCustomer` |
| FactReview | Atribut sentimen langsung di fact, dims cuma `DimDate`+`DimProduct` | `DimReviewer`, `DimLanguage`, `DimSource`, + `sentiment_key` (FK ke dim yang tidak digambar) |
| Conformed dims | `DimProduct`, `DimDate` | Sama |

v2 jauh lebih lengkap/textbook — bagus untuk menunjukkan eksplorasi source
AdventureWorks lebih dalam.

### Catatan FactSales (bonus)

`sub_total`, `tax_amt`, `freight`, `total_due` adalah atribut **ORDER
HEADER**, bukan order line — nilainya sama berulang untuk semua line dalam 1
order. **Jangan langsung `SUM()` kolom ini pada grain line** (akan
ter-multiply sebanyak jumlah line per order / "fan trap"). Kalau perlu total
pajak/ongkir, agregasi dulu dengan `drop_duplicates(subset="SalesOrderID")`.

`gross_sales_amount`, `discount_amount`, `net_sales_amount`, `OrderQty`,
`LineTotal` aman untuk `SUM()` langsung — ini measure line-level yang
additive. `03_gold_sales_offline.py` hanya mengagregasi kolom-kolom ini.

## 2. Analisis Fact Review + dimensi pendukung (fokus utama)

Sentimen di skema kamu direpresentasikan di **3 tempat**:
1. `sentiment_score` (numeric) — measure
2. `positive_flag` / `negative_flag` (boolean) — atribut
3. `sentiment_key` (FK) → `DimSentiment` yang **tidak digambar** di diagram

Ketiganya redundan. **v2: disederhanakan jadi `sentiment_label` +
`sentiment_score` saja** (`positive_flag`/`negative_flag`/`sentiment_key`/
`DimSentiment` dihapus). `sentiment_score` cukup untuk Average (gold #1),
`sentiment_label` cukup untuk hitung positive/negative (gold #2).

| Dimensi | Penilaian | Keputusan di v2 |
|---|---|---|
| `DimLanguage` (code, name) | Legit — cardinality rendah (en/id), reusable | **Keep** → `gold/dim_language_seed.parquet` |
| `DimSource` (name, type) | Sumber data project ini cuma Twitter/X (cardinality=1). Tidak salah, tapi nilai analitis kecil sekarang — worth it kalau nanti nambah platform lain | **Keep** sebagai seed 1 baris (future-proofing) → `gold/dim_source_seed.parquet` |
| `DimReviewer` (user_id, user_handle) | Cuma 2 kolom identifier, tanpa atribut deskriptif reviewer → ini degenerate dimension yang "dinaikkan" jadi tabel | **Simplify**: `user_id`/`user_handle` disimpan sebagai degenerate dim di `silver/sentiment.parquet`. Tabel `DimReviewer` terpisah opsional — `04_dim_seeds.py` punya flag `SKIP_DIM_REVIEWER` kalau lecturer mewajibkannya, tinggal `SELECT DISTINCT`, biaya implementasi minim |
| `engagement_count` | = likes+retweets+replies, derivable | Tetap disimpan sebagai convenience measure (murah, berguna untuk ranking by engagement) |

**Jawaban "apakah perlu sampai segitunya":** redundansi sentimen 3x itu yang
*wajib* diperbaiki (bukan soal jumlah tabel, tapi model yang tidak
konsisten). `DimSource` & `DimReviewer` boleh-boleh saja dipertahankan kalau
mau menunjukkan kelengkapan model — biayanya kecil (lihat `04_dim_seeds.py`)
— tapi kalau ingin lebih ringkas, keduanya aman untuk disederhanakan jadi
atribut/degenerate dimension seperti di v2 ini.

## 3. Struktur folder & ketentuan (tidak berubah)

```
datalake/
├── rawdata/{sales_offline, sentiment}/   <- file .xlsx/.csv/.json mentah
├── bronze/{domain}/<tanggal_ingest>/     <- format asli dipertahankan
├── silver/
│   ├── sales_offline.parquet   (1 file)
│   └── sentiment.parquet       (1 file)
└── gold/
    ├── sales_offline_summary.parquet
    ├── sentiment_summary.parquet      (Average / Sentimen / Ranking)
    ├── dim_language_seed.parquet
    └── dim_source_seed.parquet
```

Ketentuan domain `sentiment` (catatan "Sosial media") tetap dipenuhi:
RAW (JSON) → filter kolom tak perlu → buang tweet <3 kata → parquet →
integrasi multi-file → SILVER 1 file parquet → GOLD: Average, Sentimen,
Ranking, Parquet.

## 4. Kolom hasil silver (v2)

**`silver/sentiment.parquet`** — fact-ready untuk `Fact Review` (simplified):
`tweet_id` (DD), `created_at`, `review_date`, `product_id` (FK DimProduct),
`user_id`/`user_handle` (degenerate dim), `tweet_text`, `sentiment_label`,
`sentiment_score`, `likes`, `retweets`, `replies`, `review_count`,
`engagement_count`, `lang`/`language_name` (FK DimLanguage),
`source`/`source_type` (FK DimSource).

**`silver/sales_offline.parquet`** — fact-ready untuk `Fact Sales`:
`SalesOrderID`/`SalesOrderDetailID` (DD), `OrderDate`, `Channel` (FK
DimChannel = 'Store'), `CustomerID` (FK DimCustomer, pool customer toko),
`SalesPersonID` (FK DimSalesperson), `TerritoryID` (FK DimTerritory),
`SpecialOfferID`/`SpecialOfferName` (FK DimPromotion), `ProductID` (FK
DimProduct), `OrderQty`, `UnitPrice`, `UnitPriceDiscount`, `LineTotal`,
`gross_sales_amount`, `discount_amount`, `net_sales_amount` (semua
additive), `sub_total`/`tax_amt`/`freight`/`total_due` (header-level, lihat
catatan additivity).

## 5. Cara jalan

```
pip install -r requirements.txt
python 00_generate_dummy_sales_offline.py   # opsional, data dummy testing
python run_all.py                           # rawdata -> bronze -> silver -> gold
```

Untuk data asli: taruh export di `datalake/rawdata/<domain>/`, lalu
`python run_all.py`. `DimProduct`/`DimDate`/`DimSalesperson`/`DimTerritory`/
`DimCustomer`/`DimPromotion`/`DimChannel` dipopulasikan dari source
AdventureWorks asli (`production.product`, `sales.salesperson`,
`sales.salesterritory`, `sales.customer`, `sales.specialoffer`) via ETL —
bukan tanggung jawab data lake ini, yang penting kolom FK-nya (`ProductID`,
`SalesPersonID`, dst.) sudah konsisten/valid di silver.
