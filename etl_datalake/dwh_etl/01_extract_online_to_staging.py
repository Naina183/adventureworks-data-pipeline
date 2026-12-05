"""
STEP 1 - Extract ONLINE SALES dari AdventureWorks -> staging.online_sales.

Filter: onlineorderflag = 1 (online saja).
Join header + detail supaya dapat grain per salesorderdetail.
Dilakukan in-database (INSERT ... SELECT) karena source & staging satu DB.

CATATAN PENTING: port AdventureWorks di DB ini TIDAK punya computed column
`linetotal` di sales.salesorderdetail (sudah dikonfirmasi lewat
information_schema, bukan asumsi). Jadi line_total dihitung manual di sini
memakai rumus resmi AdventureWorks:
    LineTotal = OrderQty * UnitPrice * (1 - UnitPriceDiscount)
"""

from config import get_engine

EXTRACT_SQL = """
TRUNCATE TABLE staging.online_sales;

INSERT INTO staging.online_sales (
    sales_order_id, sales_order_detail_id, order_date,
    customer_id, territory_id, product_id, special_offer_id,
    order_qty, unit_price, unit_price_discount, line_total
)
SELECT
    h.salesorderid,
    d.salesorderdetailid,
    h.orderdate::date,
    h.customerid,
    h.territoryid,
    d.productid,
    d.specialofferid,
    d.orderqty,
    d.unitprice,
    d.unitpricediscount,
    (d.orderqty * d.unitprice * (1 - d.unitpricediscount))  AS line_total
FROM sales.salesorderheader h
JOIN sales.salesorderdetail d
      ON d.salesorderid = h.salesorderid
WHERE h.onlineorderflag = true;
"""


def main():
    engine = get_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql(EXTRACT_SQL)
        n = conn.exec_driver_sql(
            "SELECT COUNT(*) FROM staging.online_sales"
        ).scalar()
    print(f"OK: staging.online_sales ter-load {n:,} baris (online only).")


if __name__ == "__main__":
    main()
