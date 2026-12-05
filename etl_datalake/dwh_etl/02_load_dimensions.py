"""
STEP 2 - Load semua dimensi (langsung source -> dwh, tanpa staging).

Dimensi = reference data / conformed dimension, jadi di-load langsung.
Di-load LENGKAP (semua produk, semua customer, dst), bukan cuma yang muncul
di online sales, supaya:
  - FactReview (10 produk dummy) tetap ketemu product_key-nya
  - dimensi konsisten kalau nanti offline sales ditambahkan

CATATAN: TRUNCATE ... CASCADE pada dimensi akan ikut mengosongkan fact yang
mereferensikannya. Karena run_all.py memuat dimensi DULU lalu fact SETELAHNYA,
ini aman. Kalau step ini dijalankan sendirian, fact harus di-reload lagi.
"""

from config import get_engine, DIM_DATE_START, DIM_DATE_END

# DimDate digenerate penuh (calendar) pakai generate_series.
DIM_DATE_SQL = f"""
TRUNCATE TABLE dwh.dim_date CASCADE;
INSERT INTO dwh.dim_date
    (date_key, full_date, day, day_name, week, month, month_name, quarter, year)
SELECT
    CAST(to_char(g.d, 'YYYYMMDD') AS INTEGER),
    g.d::date,
    EXTRACT(DAY     FROM g.d)::smallint,
    trim(to_char(g.d, 'Day')),
    EXTRACT(WEEK    FROM g.d)::smallint,
    EXTRACT(MONTH   FROM g.d)::smallint,
    trim(to_char(g.d, 'Month')),
    EXTRACT(QUARTER FROM g.d)::smallint,
    EXTRACT(YEAR    FROM g.d)::smallint
FROM generate_series(DATE '{DIM_DATE_START}', DATE '{DIM_DATE_END}', INTERVAL '1 day') AS g(d);
"""

DIM_PRODUCT_SQL = """
TRUNCATE TABLE dwh.dim_product CASCADE;
INSERT INTO dwh.dim_product
    (product_id, product_name, product_number, product_subcategory,
     product_category, color, size)
SELECT
    p.productid,
    p.name,
    p.productnumber,
    sc.name,
    cat.name,
    p.color,
    p.size
FROM production.product p
LEFT JOIN production.productsubcategory sc
       ON sc.productsubcategoryid = p.productsubcategoryid
LEFT JOIN production.productcategory cat
       ON cat.productcategoryid = sc.productcategoryid;
"""

DIM_CUSTOMER_SQL = """
TRUNCATE TABLE dwh.dim_customer CASCADE;
INSERT INTO dwh.dim_customer (customer_id, customer_type)
SELECT
    c.customerid,
    CASE
        WHEN c.personid IS NOT NULL THEN 'Individual'
        WHEN c.storeid  IS NOT NULL THEN 'Store'
        ELSE 'Unknown'
    END
FROM sales.customer c;
"""

DIM_TERRITORY_SQL = """
TRUNCATE TABLE dwh.dim_territory CASCADE;
INSERT INTO dwh.dim_territory
    (territory_id, territory_name, country_region_code, territory_group)
SELECT
    t.territoryid,
    t.name,
    t.countryregioncode,
    t."group"            -- "group" reserved word -> wajib di-quote
FROM sales.salesterritory t;
"""

DIM_PROMOTION_SQL = """
TRUNCATE TABLE dwh.dim_promotion CASCADE;
INSERT INTO dwh.dim_promotion
    (special_offer_id, description, discount_pct, promotion_type,
     promotion_category, start_date, end_date, min_qty, max_qty)
SELECT
    s.specialofferid,
    s.description,
    s.discountpct,
    s.type,
    s.category,
    s.startdate::date,
    s.enddate::date,
    s.minqty,
    s.maxqty
FROM sales.specialoffer s;
"""

STEPS = [
    ("dim_date", DIM_DATE_SQL),
    ("dim_product", DIM_PRODUCT_SQL),
    ("dim_customer", DIM_CUSTOMER_SQL),
    ("dim_territory", DIM_TERRITORY_SQL),
    ("dim_promotion", DIM_PROMOTION_SQL),
]


def main():
    engine = get_engine()
    with engine.begin() as conn:
        for name, sql in STEPS:
            conn.exec_driver_sql(sql)
            n = conn.exec_driver_sql(f"SELECT COUNT(*) FROM dwh.{name}").scalar()
            print(f"  OK dwh.{name}: {n:,} baris")
    print("OK: semua dimensi ter-load.")


if __name__ == "__main__":
    main()
