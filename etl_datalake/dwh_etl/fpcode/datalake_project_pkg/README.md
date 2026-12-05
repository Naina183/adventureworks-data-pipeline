# Data Lake — Sales Offline, Sentiment & Interaction (v3, mengikuti Star Schema baru)

## 1. Lingkup pipeline ini

Pipeline ini **hanya** bertugas menghasilkan *gold source* yang sudah bersih,
terintegrasi, dan siap di-insert/mapping ke tabel **Fact Sales** dan
**Fact Review** pada data warehouse. Skema bintang (DimProduct, DimDate,
DimCustomer, DimTerritory, DimPromotion, FactSales, FactReview) **sudah
dibuat terpisah di database oleh tim lain** — pipeline ini **tidak**
membuat tabel dimensi/fakta apa pun (tidak ada `dim_product`, `dim_date`,
`dim_customer`, `dim_territory`, `dim_promotion`, `fact_sales`,
`fact_review`, atau dim seed lain dalam bentuk parquet).

Output akhir folder `gold/`:

```
gold/
├── sales_offline.parquet   <- gold source untuk Fact Sales
├── sentiment.parquet       <- gold source untuk Fact Review
└── interaction.parquet     <- gold source untuk Fact Interaction
```

## 2. Star schema yang diacu

- **DimProduct**: product_key (PK), product_id, product_name, product_number,
  product_subcategory, product_category, color, size
- **DimCustomer**: customer_key (PK), customer_id, customer_type
- **DimPromotion**: promotion_key (PK), special_offer_id, description,
  discount_pct, promotion_type, promotion_category, start_date, end_date,
  min_qty, max_qty
- **DimTerritory**: territory_key (PK), territory_id, territory_name,
  country_region_code, territory_group
- **DimDate**: date_key (PK), full_date, day, day_name, week, month,
  month_name, quarter, year
- **Fact Sales**: FK date_key/product_key/customer_key/territory_key/
  promotion_key, DD sales_order_id/sales_order_detail_id/source_channel,
  measure order_qty/unit_price/unit_price_discount/line_total/
  gross_sales_amount/discount_amount
- **Fact Review**: FK date_key/product_key, DD tweet_id/user_id/sentiment/
  lang/source, measure likes/retweets/replies/review_count/
  sentiment_score/engagement_count
- **Fact Interaction**: FK date_key/product_key, measure search_count/
  product_view_count/click_count/add_to_cart_count/wishlist_count/
  share_count/total_interaction_count

Semua dimensi (`DimProduct`, `DimCustomer`, `DimPromotion`, `DimTerritory`,
`DimDate`) dipopulasikan dari source AdventureWorks asli — **bukan**
tanggung jawab data lake ini. Yang penting, *natural key* untuk setiap FK
(`product_id`, `customer_id`, `territory_id`, `special_offer_id`,
`order_date`/`review_date`) sudah konsisten/valid di gold source, supaya
proses insert tinggal `JOIN`/lookup ke tabel dimensi yang sudah ada.

Catatan penting dibanding versi sebelumnya:
- **DimLanguage** dan **DimSource** sudah dihapus dari skema. `lang` dan
  `source` sekarang jadi degenerate dimension langsung di Fact Review —
  tidak ada lagi `language_name`/`source_type` atau dim seed terpisah.
- **DimReviewer** juga tidak ada — `user_id` jadi degenerate dimension di
  Fact Review.
- Kolom header-level lama pada Fact Sales (`sub_total`, `tax_amt`,
  `freight`, `total_due`) dan `SalesPersonID`/alamat/`ShipMethodID`/
  `Status`/`DueDate`/`ShipDate` **tidak ada lagi** di Fact Sales baru,
  sehingga tidak diproses lagi di pipeline ini.

## 3. Struktur folder & alur

```
datalake/
├── rawdata/{sales_offline, sentiment, interaction}/   <- file .xlsx/.csv/.json/.pdf mentah
├── bronze/{domain}/<tanggal_ingest>/                  <- format asli dipertahankan
├── silver/
│   ├── sales_offline.parquet   (1 file, grain sales_order_detail_id)
│   ├── sentiment.parquet       (1 file, grain tweet_id)
│   └── interaction.parquet     (1 file, grain product_id + interaction_date)
└── gold/
    ├── sales_offline.parquet   <- gold source, siap insert ke Fact Sales
    ├── sentiment.parquet       <- gold source, siap insert ke Fact Review
    └── interaction.parquet     <- gold source, siap insert ke Fact Interaction
```

Alur: `rawdata -> bronze (01) -> silver (02) -> gold (03)`.

Silver tetap menyimpan beberapa kolom audit/konteks tambahan (misalnya
`product_name` hasil product matching, `tweet_text`, `created_at`,
`user_handle`) untuk keperluan QA. Gold menyaring hanya kolom yang benar-
benar dibutuhkan Fact Sales/Fact Review (natural key FK + DD + measure)
sehingga file gold langsung match dengan kolom tabel tujuan.

## 4. Domain `sales_offline`

Sumber: export Excel hasil JOIN `sales.salesorderheader` +
`sales.salesorderdetail` + `production.product`
(lihat `extract_offline.py`), filter `onlineorderflag = FALSE`. Grain =
1 baris per `SalesOrderDetail` (1 item produk dalam 1 order). Kolom
`source_channel` (konstan `"Store"`, karena domain ini transaksi toko)
sudah disertakan langsung di query/rawdata, bukan ditambahkan di tahap
silver/gold.

`silver/sales_offline.parquet`: `sales_order_id`, `sales_order_detail_id`,
`order_date`, `source_channel`, `customer_id`, `territory_id`,
`special_offer_id`, `product_id`, `product_name`, `order_qty`,
`unit_price`, `unit_price_discount`, `gross_sales_amount`,
`discount_amount`, `line_total`.

`gold/sales_offline.parquet`: sama seperti silver, minus `product_name`
(akan ikut otomatis lewat JOIN ke `DimProduct` di database), dengan
`order_date` dinormalisasi jadi tanggal murni (cocok dengan
`DimDate.full_date`).

## 5. Domain `sentiment` (Twitter/X review)

Sumber: `twitter_reviews.json` mentah berisi 10 kolom saja (`tweet_id`,
`created_at`, `user_handle`, `user_id`, `tweet_text`, `likes`, `retweets`,
`replies`, `lang`, `source`) — **tanpa** info produk/sentimen.
`02_silver_sentiment.py` melakukan enrichment:

1. **Product matching** — keyword matching `tweet_text` terhadap katalog
   produk AdventureWorks (`production.product`), hasil: `product_id` /
   `product_name` / `product_category`.
2. **Sentiment scoring** — VADER menghasilkan `sentiment`
   (`positive`/`negative`/`neutral`) dan `sentiment_score` (0–1).

`silver/sentiment.parquet`: `tweet_id`, `created_at`, `review_date`,
`product_id`, `product_name`, `product_category`, `user_id`, `user_handle`,
`tweet_text`, `sentiment`, `sentiment_score`, `likes`, `retweets`,
`replies`, `review_count`, `engagement_count`, `lang`, `source`.

`gold/sentiment.parquet`: `tweet_id`, `review_date`, `product_id`,
`user_id`, `sentiment`, `lang`, `source`, `likes`, `retweets`, `replies`,
`review_count`, `sentiment_score`, `engagement_count` — kolom tepat sesuai
Fact Review (`created_at`, `user_handle`, `tweet_text`, `product_name`,
`product_category` ditinggal di silver, bukan kolom Fact Review).

File rawdata `twitter_reviews.json` **tidak** dan **tidak boleh** memuat
`sentiment`/`sentiment_score`/`product_id` — kolom-kolom itu murni hasil
enrichment di tahap silver, bukan bagian dari data mentah.

## 6. Domain `interaction`

Domain baru untuk menangani data interaksi produk dari PDF report.

Sumber: `product_interaction_report.pdf` — file PDF berisi tabel dengan
kolom: `interaction_date`, `product_id`, `product_name`, `search_count`,
`product_view_count`, `click_count`, `add_to_cart_count`, `wishlist_count`,
`share_count`. Setiap halaman PDF memiliki header yang sama.

Pipeline:
1. **Bronze**: PDF dicopy apa adanya ke `bronze/interaction/<tanggal_ingest>/`
   (sama seperti domain lain).
2. **Silver** (`02_silver_interaction.py`): Ekstrak tabel dari semua halaman
   PDF via `pdfplumber`, parse kolom, konversi tipe data, hitung
   `total_interaction_count` (= jumlah 6 kolom count), validasi data.
3. **Gold** (`03_gold_interaction.py`): Ambil kolom Gold Source, buang
   `product_name` (akan diperoleh dari JOIN ke DimProduct).

`silver/interaction.parquet`: `interaction_date`, `product_id`,
`product_name`, `search_count`, `product_view_count`, `click_count`,
`add_to_cart_count`, `wishlist_count`, `share_count`,
`total_interaction_count`.

`gold/interaction.parquet`: sama seperti silver, minus `product_name`
(akan ikut otomatis lewat JOIN ke `DimProduct` di database).

Gold source ini nantinya akan digunakan untuk tabel fakta baru di data
warehouse bernama **Fact Interaction** / `fact_interaction` dengan skema:
- `date_key` sebagai FK ke `DimDate`
- `product_key` sebagai FK ke `DimProduct`
- `search_count`
- `product_view_count`
- `click_count`
- `add_to_cart_count`
- `wishlist_count`
- `share_count`
- `total_interaction_count`

Tidak ada degenerate dimension untuk Fact Interaction (tidak ada
`interaction_id`, `session_id`, `source`, atau kolom DD lain).

## 7. Cara jalan

```
pip install -r requirements.txt
python run_all.py        # rawdata -> bronze -> silver -> gold
```

Untuk data baru: taruh file export di `datalake/rawdata/<domain>/`, lalu
jalankan ulang `python run_all.py`.

Output gold:

```
gold/
├── sales_offline.parquet   <- Fact Sales
├── sentiment.parquet       <- Fact Review
└── interaction.parquet     <- Fact Interaction
```
