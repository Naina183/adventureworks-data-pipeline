-- =============================================================================
-- VALIDATION QUERIES
-- Jalankan satu-satu (psql / DBeaver / dbshell apapun yang kamu pakai).
-- Tujuan: (A) pastikan pipeline jalan & angka masuk akal,
--         (B) pastikan staging.online_sales BENAR-BENAR cuma online,
--             tidak ada data offline/store yang kebawa.
-- =============================================================================


-- =========================
-- A. CEK VOLUME DASAR
-- =========================

-- A1. Row count tiap tabel -> harus semua > 0 (kecuali fact_review yang
--     boleh 0 karena gold parquet belum ada)
SELECT 'staging.online_sales' AS tbl, COUNT(*) FROM staging.online_sales
UNION ALL SELECT 'dwh.dim_date',     COUNT(*) FROM dwh.dim_date
UNION ALL SELECT 'dwh.dim_product',  COUNT(*) FROM dwh.dim_product
UNION ALL SELECT 'dwh.dim_customer', COUNT(*) FROM dwh.dim_customer
UNION ALL SELECT 'dwh.dim_territory',COUNT(*) FROM dwh.dim_territory
UNION ALL SELECT 'dwh.dim_promotion',COUNT(*) FROM dwh.dim_promotion
UNION ALL SELECT 'dwh.fact_sales',   COUNT(*) FROM dwh.fact_sales
UNION ALL SELECT 'dwh.fact_review',  COUNT(*) FROM dwh.fact_review;

-- A2. staging vs fact_sales harus PERSIS SAMA jumlahnya
--     (kalau staging > fact_sales -> ada baris yang ke-drop pas JOIN ke dim_product,
--      cek productid yang gak match)
SELECT
    (SELECT COUNT(*) FROM staging.online_sales) AS staging_rows,
    (SELECT COUNT(*) FROM dwh.fact_sales)        AS fact_sales_rows;


-- =========================
-- B. BUKTIKAN INI BENAR-BENAR "ONLINE ONLY"
-- =========================

-- B1. Bandingkan count staging.online_sales vs hitung manual di source
--     pakai filter yang sama persis -> HARUS SAMA ANGKANYA
SELECT
    (SELECT COUNT(*) FROM staging.online_sales) AS staging_count,
    (SELECT COUNT(*)
       FROM sales.salesorderheader h
       JOIN sales.salesorderdetail d ON d.salesorderid = h.salesorderid
      WHERE h.onlineorderflag = 1) AS source_online_count;

-- B2. PEMBUKTIAN UTAMA: cek balik tiap sales_order_id yang ada di staging,
--     apakah semuanya memang onlineorderflag = 1 di source.
--     Query ini HARUS mengembalikan 0 baris. Kalau ada hasil -> ada kebocoran data offline.
SELECT s.sales_order_id, h.onlineorderflag
FROM staging.online_sales s
JOIN sales.salesorderheader h ON h.salesorderid = s.sales_order_id
WHERE h.onlineorderflag <> 1;

-- B3. Cross-check dari arah sebaliknya: ambil semua order offline (flag=0) di source,
--     pastikan TIDAK SATUPUN sales_order_id-nya nongol di staging.
--     Query ini HARUS mengembalikan 0 baris juga.
SELECT h.salesorderid
FROM sales.salesorderheader h
WHERE h.onlineorderflag = 0
  AND h.salesorderid IN (SELECT DISTINCT sales_order_id FROM staging.online_sales);

-- B4. Sekaligus liat proporsi online vs offline di SOURCE
--     (buat sanity check: AdventureWorks asli biasanya online jauh lebih sedikit dari offline)
SELECT
    onlineorderflag,
    COUNT(DISTINCT salesorderid) AS jumlah_order
FROM sales.salesorderheader
GROUP BY onlineorderflag;

-- B5. fact_sales: pastikan source_channel SEMUA-nya 'Online' (gak ada nilai lain nyelip)
SELECT source_channel, COUNT(*) FROM dwh.fact_sales GROUP BY source_channel;


-- =========================
-- C. SANITY CHECK ANGKA TURUNAN
-- =========================

-- C1. Cek beberapa baris fact_sales, verifikasi gross/discount/line_total konsisten
--     gross_sales_amount harus = order_qty * unit_price
--     discount_amount     harus = gross_sales_amount - line_total
SELECT
    sales_order_detail_id, order_qty, unit_price, unit_price_discount,
    line_total, gross_sales_amount, discount_amount,
    (order_qty * unit_price)                    AS expected_gross,
    (order_qty * unit_price) - line_total        AS expected_discount
FROM dwh.fact_sales
LIMIT 10;

-- C2. Cek apakah ada baris dengan customer_key / territory_key / promotion_key NULL
--     (wajar untuk promotion_key kalau order gak pakai special offer biasa = id 1
--      "No Discount" -- tapi kalau customer_key banyak NULL, berarti ada customer_id
--      di staging yang gak ketemu di dim_customer -> perlu investigasi)
SELECT
    COUNT(*) FILTER (WHERE customer_key  IS NULL) AS null_customer,
    COUNT(*) FILTER (WHERE territory_key IS NULL) AS null_territory,
    COUNT(*) FILTER (WHERE promotion_key IS NULL) AS null_promotion
FROM dwh.fact_sales;

-- C3. Total revenue check -- cocokkan total line_total di fact_sales
--     dengan SUM manual langsung dari source (filter online saja)
SELECT
    (SELECT SUM(line_total) FROM dwh.fact_sales) AS dwh_total,
    (SELECT SUM(d.orderqty * d.unitprice * (1 - d.unitpricediscount))
       FROM sales.salesorderheader h
       JOIN sales.salesorderdetail d ON d.salesorderid = h.salesorderid
      WHERE h.onlineorderflag = 1) AS source_total;
