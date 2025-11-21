-- Meta Commerce Database Schema for MySQL
-- For syncing Meta API products and catalogs

-- Create Database
CREATE DATABASE IF NOT EXISTS meta_commerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE meta_commerce;

-- Products Table
CREATE TABLE IF NOT EXISTS meta_products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meta_product_id VARCHAR(255) UNIQUE NOT NULL,
    catalog_id VARCHAR(255) NOT NULL,
    name VARCHAR(500) NOT NULL,
    description LONGTEXT,
    price DECIMAL(10, 2),
    currency VARCHAR(3),
    image_url LONGTEXT,
    status VARCHAR(50) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_synced_at TIMESTAMP NULL,
    INDEX idx_catalog (catalog_id),
    INDEX idx_status (status),
    INDEX idx_meta_id (meta_product_id),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Product Attributes Table (Basic Attributes)
CREATE TABLE IF NOT EXISTS meta_product_attributes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    attribute_name VARCHAR(255) NOT NULL,
    attribute_value LONGTEXT,
    attribute_type VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_attribute (attribute_name),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Product Variants (Advanced: Size, Color, etc)
CREATE TABLE IF NOT EXISTS meta_product_variants (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    variant_sku VARCHAR(255) UNIQUE,
    variant_name VARCHAR(255),
    variant_type VARCHAR(50),
    variant_value VARCHAR(255),
    price DECIMAL(10, 2),
    quantity_in_stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_sku (variant_sku),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Product Categories (Advanced: Category mapping)
CREATE TABLE IF NOT EXISTS meta_product_categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    category_name VARCHAR(255),
    category_level INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Catalogs Table
CREATE TABLE IF NOT EXISTS meta_catalogs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    meta_catalog_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(500) NOT NULL,
    description LONGTEXT,
    product_count INT DEFAULT 0,
    last_synced_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_meta_id (meta_catalog_id),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Product Search Cache (For AI search optimization with FULLTEXT INDEX)
CREATE TABLE IF NOT EXISTS meta_product_search_cache (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    search_text LONGTEXT,
    keywords LONGTEXT,
    ai_embeddings_id VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    FULLTEXT INDEX ft_search (search_text, keywords),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Sync Logs (Track sync operations)
CREATE TABLE IF NOT EXISTS meta_sync_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    sync_type VARCHAR(50),
    status VARCHAR(50),
    products_synced INT DEFAULT 0,
    products_updated INT DEFAULT 0,
    products_failed INT DEFAULT 0,
    error_message LONGTEXT,
    started_at TIMESTAMP NULL,
    completed_at TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Product Configuration (Basic/Advanced Settings)
CREATE TABLE IF NOT EXISTS meta_product_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    config_key VARCHAR(255) NOT NULL,
    config_value LONGTEXT,
    config_type VARCHAR(50),
    is_advanced BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES meta_products(id) ON DELETE CASCADE,
    INDEX idx_product (product_id),
    INDEX idx_key (config_key),
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);

-- Sync Configuration (Global settings)
CREATE TABLE IF NOT EXISTS meta_sync_config (
    id INT AUTO_INCREMENT PRIMARY KEY,
    config_key VARCHAR(255) UNIQUE NOT NULL,
    config_value LONGTEXT,
    description VARCHAR(500),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
);
