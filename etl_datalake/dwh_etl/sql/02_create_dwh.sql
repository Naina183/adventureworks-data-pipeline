-- =============================================================================
-- DATA WAREHOUSE SCHEMA (galaxy schema: 3 fact, 5 conformed dimension)
-- =============================================================================

DROP SCHEMA IF EXISTS dwh CASCADE;
CREATE SCHEMA dwh;

-- ---------------------------------------------------------------------------
-- DIMENSIONS
-- ---------------------------------------------------------------------------

-- date_key memakai "smart key" YYYYMMDD (mis. 20120131) -> tidak perlu lookup
-- surrogate saat load fact, cukup format tanggalnya.
CREATE TABLE dwh.dim_date (
    date_key    INTEGER     PRIMARY KEY,    -- YYYYMMDD
    full_date   DATE        NOT NULL,
    day         SMALLINT,
    day_name    VARCHAR(10),
    week        SMALLINT,
    month       SMALLINT,
    month_name  VARCHAR(10),
    quarter     SMALLINT,
    year        SMALLINT
);

CREATE TABLE dwh.dim_product (
    product_key         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id          INTEGER NOT NULL UNIQUE,    -- natural key
    product_name        VARCHAR(100),
    product_number      VARCHAR(50),
    product_subcategory VARCHAR(100),
    product_category    VARCHAR(100),
    color               VARCHAR(30),
    size                VARCHAR(10)
);

CREATE TABLE dwh.dim_customer (
    customer_key  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id   INTEGER NOT NULL UNIQUE,          -- natural key
    customer_type VARCHAR(20)                       -- Individual / Store / Unknown
);

CREATE TABLE dwh.dim_territory (
    territory_key       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    territory_id        INTEGER NOT NULL UNIQUE,    -- natural key
    territory_name      VARCHAR(60),
    country_region_code VARCHAR(5),
    territory_group     VARCHAR(60)
);

CREATE TABLE dwh.dim_promotion (
    promotion_key      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    special_offer_id   INTEGER NOT NULL UNIQUE,     -- natural key
    description        VARCHAR(255),
    discount_pct       NUMERIC(10, 4),
    promotion_type     VARCHAR(60),
    promotion_category VARCHAR(60),
    start_date         DATE,
    end_date           DATE,
    min_qty            INTEGER,
    max_qty            INTEGER
);

-- ---------------------------------------------------------------------------
-- FACTS
-- ---------------------------------------------------------------------------

-- Grain: 1 baris = 1 produk dalam 1 sales order (= 1 baris salesorderdetail).
-- sales_order_detail_id dipakai langsung sebagai PK (degenerate natural key),
-- tidak ada surrogate sales_key terpisah.
CREATE TABLE dwh.fact_sales (
    sales_order_detail_id INTEGER PRIMARY KEY,
    sales_order_id        INTEGER NOT NULL,         -- degenerate dimension
    date_key      INTEGER NOT NULL REFERENCES dwh.dim_date(date_key),
    product_key   INTEGER NOT NULL REFERENCES dwh.dim_product(product_key),
    customer_key  INTEGER          REFERENCES dwh.dim_customer(customer_key),
    territory_key INTEGER          REFERENCES dwh.dim_territory(territory_key),
    promotion_key INTEGER          REFERENCES dwh.dim_promotion(promotion_key),
    source_channel        VARCHAR(10) NOT NULL,     -- "Online" / "Store"
    order_qty             INTEGER,
    unit_price            NUMERIC(19, 4),
    unit_price_discount   NUMERIC(19, 4),           -- non-additive: AVG di BI
    line_total            NUMERIC(38, 6),
    gross_sales_amount    NUMERIC(38, 6),           -- turunan
    discount_amount       NUMERIC(38, 6)            -- turunan
);

-- Grain: 1 baris = 1 tweet terhadap 1 produk.
-- tweet_id sebagai PK (degenerate natural key).
CREATE TABLE dwh.fact_review (
    tweet_id        VARCHAR(255)  PRIMARY KEY,
    date_key        INTEGER NOT NULL REFERENCES dwh.dim_date(date_key),
    product_key     INTEGER NOT NULL REFERENCES dwh.dim_product(product_key),
    user_id         BIGINT,                         -- degenerate dimension
    sentiment       VARCHAR(20),
    lang            VARCHAR(10),
    source          VARCHAR(50),
    likes           INTEGER,
    retweets        INTEGER,
    replies         INTEGER,
    review_count    INTEGER,
    sentiment_score NUMERIC(6, 4),                  -- non-additive: AVG di BI
    engagement_count INTEGER                        -- turunan = likes+retweets+replies
);

-- Grain: 1 baris = agregasi interaksi 1 produk pada 1 tanggal.
-- Tidak memiliki PK (konsisten dengan fact lain jika fact lain juga tanpa PK).
-- Tidak ada degenerate dimension.
CREATE TABLE dwh.fact_interaction (
    date_key               INTEGER NOT NULL REFERENCES dwh.dim_date(date_key),
    product_key            INTEGER NOT NULL REFERENCES dwh.dim_product(product_key),
    search_count           INTEGER,
    product_view_count     INTEGER,
    click_count            INTEGER,
    add_to_cart_count      INTEGER,
    wishlist_count         INTEGER,
    share_count            INTEGER,
    total_interaction_count INTEGER
);

-- Index FK paling sering dipakai untuk join di BI
CREATE INDEX idx_fact_sales_date     ON dwh.fact_sales(date_key);
CREATE INDEX idx_fact_sales_product  ON dwh.fact_sales(product_key);
CREATE INDEX idx_fact_review_date    ON dwh.fact_review(date_key);
CREATE INDEX idx_fact_review_product ON dwh.fact_review(product_key);
CREATE INDEX idx_fact_interaction_date    ON dwh.fact_interaction(date_key);
CREATE INDEX idx_fact_interaction_product ON dwh.fact_interaction(product_key);
