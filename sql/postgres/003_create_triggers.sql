BEGIN;

CREATE OR REPLACE FUNCTION ecommerce.set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = clock_timestamp();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DO $$
DECLARE
    table_name TEXT;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'customers',
        'products',
        'orders',
        'order_items',
        'payments'
    ]
    LOOP
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_set_updated_at
             ON ecommerce.%I',
            table_name
        );

        EXECUTE format(
            'CREATE TRIGGER trg_set_updated_at
             BEFORE UPDATE ON ecommerce.%I
             FOR EACH ROW
             EXECUTE FUNCTION ecommerce.set_updated_at()',
            table_name
        );
    END LOOP;
END;
$$;

COMMIT;
