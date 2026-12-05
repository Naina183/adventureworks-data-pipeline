-- =============================================================================
-- STAGING SCHEMA
-- Hanya menampung extract mentah ONLINE SALES (faithful copy dari source,
-- belum ada kolom turunan). Kolom turunan dihitung saat load ke FactSales.
-- =============================================================================

DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;

CREATE TABLE staging.online_sales (
    sales_order_id        INTEGER       NOT NULL,
    sales_order_detail_id INTEGER       NOT NULL,
    order_date            DATE          NOT NULL,
    customer_id           INTEGER,
    territory_id          INTEGER,
    product_id            INTEGER       NOT NULL,
    special_offer_id      INTEGER,
    order_qty             INTEGER,
    unit_price            NUMERIC(19, 4),
    unit_price_discount   NUMERIC(19, 4),
    line_total            NUMERIC(38, 6),
    PRIMARY KEY (sales_order_detail_id)   -- 1 baris = 1 salesorderdetail
);
