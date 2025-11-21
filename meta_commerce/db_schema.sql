-- Meta Commerce Database Schema
-- For syncing Meta API products and catalogs

-- Products Table
CREATE TABLE IF NOT EXISTS meta_products (
    id SERIAL PRIMARY KEY,
    meta_product_id VARCHAR(255) UNIQUE NOT NULL,
    catalog_id VARCHAR(255) NOT NULL,
    name VARCHAR(500) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2),
    currency VARCHAR(3),
    image_url TEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_synced_at TIMESTAMP,
    INDEX idx_catalog (catalog_id),
    INDEX idx_status (status),
    INDEX idx_meta_id (meta_product_id)
);

-- Product Attributes Table (Basic Attributes)
CREATE TABLE IF NOT EXISTS meta_product_attributes (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,
    attribute_name VARCHAR(255) NOT NULL,
    attribute_value TEXT,
    attribute_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_attribute (attribute_name)
);

-- Product Variants (Advanced: Size, Color, etc)
CREATE TABLE IF NOT EXISTS meta_product_variants (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,
    variant_sku VARCHAR(255) UNIQUE,
    variant_name VARCHAR(255),
    variant_type VARCHAR(50),
    variant_value VARCHAR(255),
    price DECIMAL(10, 2),
    quantity_in_stock INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_sku (variant_sku)
);

-- Product Categories (Advanced: Category mapping)
CREATE TABLE IF NOT EXISTS meta_product_categories (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,
    category_name VARCHAR(255),
    category_level INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id)
);

-- Catalogs Table
CREATE TABLE IF NOT EXISTS meta_catalogs (
    id SERIAL PRIMARY KEY,
    meta_catalog_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(500) NOT NULL,
    description TEXT,
    product_count INTEGER DEFAULT 0,
    last_synced_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_meta_id (meta_catalog_id)
);

-- Product Search Cache (For AI search optimization)
CREATE TABLE IF NOT EXISTS meta_product_search_cache (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL,
    search_text TEXT,
    keywords TEXT,
    ai_embeddings_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    FULLTEXT INDEX ft_search (search_text, keywords)
);

-- Sync Logs (Track sync operations)
CREATE TABLE IF NOT EXISTS meta_sync_logs (
    id SERIAL PRIMARY KEY,
    sync_type VARCHAR(50),
    status VARCHAR(50),
    products_synced INTEGER DEFAULT 0,
    products_updated INTEGER DEFAULT 0,
    products_failed INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Product Configuration (Basic/Advanced Settings)
CREATE TABLE IF NOT EXISTS meta_product_config (
    id SERIAL PRIMARY KEY,
    product_id INTEGER,
    config_key VARCHAR(255) NOT NULL,
    config_value TEXT,
    config_type VARCHAR(50),
    is_advanced BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_key (config_key)
);

-- Sync Configuration (Global settings)
CREATE TABLE IF NOT EXISTS meta_sync_config (
    id SERIAL PRIMARY KEY,
    config_key VARCHAR(255) UNIQUE NOT NULL,
    config_value TEXT,
    description VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
