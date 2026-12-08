-- Schema for MWG Video Recap order & customer database
-- Tables: customers, products, orders, order_details

CREATE TABLE IF NOT EXISTS customers (
    customer_id      BIGINT PRIMARY KEY,
    full_name        VARCHAR(255) NOT NULL,
    gender           SMALLINT,
    mobile           VARCHAR(20),
    birthday         DATE,
    country_id       INTEGER,
    ship_province_id INTEGER,
    ship_district_id INTEGER,
    ship_ward_id     INTEGER,
    ship_address     TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS products (
    product_code          VARCHAR(32) PRIMARY KEY,
    product_name          TEXT NOT NULL,
    category_code         VARCHAR(32),
    -- Filled from data/api_crawl_infor_new.json by db/import_catalog.py
    url_image             TEXT,
    brand                 VARCHAR(255),
    catalog_category_id   VARCHAR(32),
    catalog_category_name VARCHAR(255),
    created_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS orders (
    order_code             VARCHAR(50) PRIMARY KEY,
    customer_id            BIGINT NOT NULL REFERENCES customers(customer_id)
                           ON UPDATE CASCADE ON DELETE RESTRICT,
    mobile                 VARCHAR(20),
    order_date             TIMESTAMP NOT NULL,
    chain_name             VARCHAR(100),
    store_code             VARCHAR(32),
    store_name             VARCHAR(255),
    purchase_method        VARCHAR(100),
    status                 VARCHAR(100),
    subtotal               NUMERIC(15, 2) NOT NULL DEFAULT 0,
    discount_amount        NUMERIC(15, 2) NOT NULL DEFAULT 0,
    shipping_fee           NUMERIC(15, 2) NOT NULL DEFAULT 0,
    total_amount           NUMERIC(15, 2) NOT NULL DEFAULT 0,
    paid_amount            NUMERIC(15, 2),
    loyalty_points         NUMERIC(15, 2) NOT NULL DEFAULT 0,
    payment_method         VARCHAR(150),
    customer_name_on_order VARCHAR(255),
    shipping_address       TEXT,
    shipping_ward          VARCHAR(150),
    shipping_province      VARCHAR(150),
    order_type             INTEGER,
    note                   TEXT,
    matched_by             VARCHAR(50),
    is_revenue_counted     BOOLEAN NOT NULL DEFAULT FALSE,
    order_sequence         INTEGER,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS order_details (
    id              BIGSERIAL PRIMARY KEY,
    order_code      VARCHAR(50) NOT NULL REFERENCES orders(order_code)
                    ON UPDATE CASCADE ON DELETE CASCADE,
    product_code    VARCHAR(32) NOT NULL REFERENCES products(product_code)
                    ON UPDATE CASCADE ON DELETE RESTRICT,
    line_no         INTEGER NOT NULL,
    quantity        INTEGER NOT NULL DEFAULT 1,
    unit_price      NUMERIC(15, 2) NOT NULL DEFAULT 0,
    discount_amount NUMERIC(15, 2) NOT NULL DEFAULT 0,
    line_total      NUMERIC(15, 2) NOT NULL DEFAULT 0,
    imei            VARCHAR(100),
    promotion_note  TEXT,
    source_path     VARCHAR(150),
    is_promotion    BOOLEAN NOT NULL DEFAULT FALSE,
    detail_type     VARCHAR(20),
    order_date      TIMESTAMP,
    chain_name      VARCHAR(100),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_order_details_order_line UNIQUE (order_code, line_no)
);

CREATE INDEX IF NOT EXISTS idx_customers_mobile ON customers(mobile);
CREATE INDEX IF NOT EXISTS idx_products_category_code ON products(category_code);
CREATE INDEX IF NOT EXISTS idx_orders_customer_id ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_order_date ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_order_details_order_code ON order_details(order_code);
CREATE INDEX IF NOT EXISTS idx_order_details_product_code ON order_details(product_code);
CREATE INDEX IF NOT EXISTS idx_order_details_is_promotion ON order_details(is_promotion);
