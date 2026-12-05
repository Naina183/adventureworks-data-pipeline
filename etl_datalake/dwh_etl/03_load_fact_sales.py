"""
STEP 3 - Load dwh.fact_sales dari staging.online_sales.

- date_key  : tidak perlu lookup, cukup format order_date -> YYYYMMDD
- product_key: INNER JOIN (tiap produk pasti ada di dim_product)
- customer / territory / promotion: LEFT JOIN (null-safe)
- Kolom turunan dihitung di sini:
      gross_sales_amount = order_qty * unit_price
      discount_amount    = gross_sales_amount - line_total
  (konsisten dengan definisi LineTotal = OrderQty*UnitPrice*(1-UnitPriceDiscount))
- source_channel di-set 'Online' (offline belum termasuk scope ini).
"""

from config import get_engine

LOAD_SQL = """
TRUNCATE TABLE dwh.fact_sales;

INSERT INTO dwh.fact_sales (
    sales_order_detail_id, sales_order_id, date_key, product_key,
    customer_key, territory_key, promotion_key, source_channel,
    order_qty, unit_price, unit_price_discount, line_total,
    gross_sales_amount, discount_amount
)
SELECT
    s.sales_order_detail_id,
    s.sales_order_id,
    CAST(to_char(s.order_date, 'YYYYMMDD') AS INTEGER)   AS date_key,
    dp.product_key,
    dc.customer_key,
    dt.territory_key,
    dpr.promotion_key,
    'Online'                                             AS source_channel,
    s.order_qty,
    s.unit_price,
    s.unit_price_discount,
    s.line_total,
    (s.order_qty * s.unit_price)                         AS gross_sales_amount,
    (s.order_qty * s.unit_price) - s.line_total          AS discount_amount
FROM staging.online_sales s
JOIN      dwh.dim_product   dp  ON dp.product_id        = s.product_id
LEFT JOIN dwh.dim_customer  dc  ON dc.customer_id       = s.customer_id
LEFT JOIN dwh.dim_territory dt  ON dt.territory_id      = s.territory_id
LEFT JOIN dwh.dim_promotion dpr ON dpr.special_offer_id = s.special_offer_id;
"""


def main():
    engine = get_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql(LOAD_SQL)
        n = conn.exec_driver_sql("SELECT COUNT(*) FROM dwh.fact_sales").scalar()
    print(f"OK: dwh.fact_sales ter-load {n:,} baris.")


if __name__ == "__main__":
    main()
