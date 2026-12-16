BEGIN;

-- Foreign key indexes
CREATE INDEX IF NOT EXISTS idx_orders_customer
    ON ecommerce.orders(customer_id);

CREATE INDEX IF NOT EXISTS idx_items_order
    ON ecommerce.order_items(order_id);

CREATE INDEX IF NOT EXISTS idx_items_product
    ON ecommerce.order_items(product_id);

-- Composite indexes for incremental extraction
CREATE INDEX IF NOT EXISTS idx_customers_watermark
    ON ecommerce.customers(updated_at, customer_id);

CREATE INDEX IF NOT EXISTS idx_products_watermark
    ON ecommerce.products(updated_at, product_id);

CREATE INDEX IF NOT EXISTS idx_orders_watermark
    ON ecommerce.orders(updated_at, order_id);

CREATE INDEX IF NOT EXISTS idx_items_watermark
    ON ecommerce.order_items(updated_at, order_item_id);

CREATE INDEX IF NOT EXISTS idx_payments_watermark
    ON ecommerce.payments(updated_at, payment_id);

COMMIT;
