"""Validate analytical warehouse integrity."""

import argparse

import duckdb

PRIMARY_KEYS = {
    "customers": "customer_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
    "events": "event_id",
}


def validate_warehouse(database):
    with duckdb.connect(database, read_only=True) as db:
        for table, key in PRIMARY_KEYS.items():
            count, unique = db.execute(f"""
                SELECT COUNT(*), COUNT(DISTINCT {key})
                FROM silver.{table}
            """).fetchone()

            assert count == unique, f"Invalid primary keys: {table}"

            print(f"[PASS] Silver {table}: {count}")

        orphan_orders = db.execute("""
            SELECT COUNT(*)
            FROM silver.orders o
            LEFT JOIN silver.customers c
                ON o.customer_id = c.customer_id
            WHERE c.customer_id IS NULL
        """).fetchone()[0]

        assert orphan_orders == 0

        print("[PASS] Customer-order relationships")

        orphan_items = db.execute("""
            SELECT COUNT(*)
            FROM silver.order_items i
            LEFT JOIN silver.orders o
                ON i.order_id = o.order_id
            LEFT JOIN silver.products p
                ON i.product_id = p.product_id
            WHERE o.order_id IS NULL
               OR p.product_id IS NULL
        """).fetchone()[0]

        assert orphan_items == 0

        print("[PASS] Order-item relationships")

        duplicate_payments = db.execute("""
            SELECT COUNT(*) - COUNT(DISTINCT order_id)
            FROM silver.payments
        """).fetchone()[0]

        assert duplicate_payments == 0

        print("[PASS] Unique payment order IDs")

        invalid_payment_links = db.execute("""
            SELECT COUNT(*)
            FROM silver.orders o
            FULL OUTER JOIN silver.payments p
                ON o.order_id = p.order_id
            WHERE o.order_id IS NULL
               OR p.order_id IS NULL
        """).fetchone()[0]

        assert invalid_payment_links == 0

        print("[PASS] One payment per order")

        revenue_queries = [
            "SELECT SUM(revenue) FROM gold.fact_orders",
            "SELECT SUM(revenue) FROM gold.fact_sales",
            "SELECT SUM(total_revenue) FROM gold.daily_revenue",
            "SELECT SUM(total_revenue) FROM gold.product_performance",
            "SELECT SUM(lifetime_revenue) FROM gold.customer_summary",
        ]

        totals = [db.execute(query).fetchone()[0] for query in revenue_queries]

        assert len(set(totals)) == 1, f"Revenue reconciliation failed: {totals}"

        print("[PASS] Revenue reconciliation:", totals[0])

        funnel = db.execute("""
            SELECT
                total_sessions,
                page_view_sessions,
                product_view_sessions,
                cart_sessions,
                checkout_sessions
            FROM gold.conversion_funnel
        """).fetchone()

        assert all(a >= b for a, b in zip(funnel, funnel[1:]))

        print("[PASS] Conversion funnel count consistency")

        sales = db.execute("""
            SELECT COUNT(*) FROM gold.fact_sales
        """).fetchone()[0]

        items = db.execute("""
            SELECT COUNT(*) FROM silver.order_items
        """).fetchone()[0]

        assert sales == items

        print("[PASS] Fact sales reconciliation")
        print("[PASS] Warehouse validation complete")


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--database",
        default="data/warehouse/ecommerce.duckdb",
    )

    args = parser.parse_args()

    validate_warehouse(args.database)


if __name__ == "__main__":
    main()
