# MySQL Setup Guide for Meta Commerce

## 🚀 Quick MySQL Setup (3 Steps)

### Step 1: Create Database

```bash
# Connect to MySQL
mysql -u root -p

# Create database
CREATE DATABASE meta_commerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# Exit MySQL
EXIT;
```

### Step 2: Create Tables

```bash
# Run schema file
mysql -u root -p meta_commerce < meta_commerce/db_schema.sql
```

### Step 3: Configure Environment

Create `.env` file:

```bash
# MySQL Database Configuration
DB_HOST=localhost
DB_PORT=3306
DB_NAME=meta_commerce
DB_USER=root
DB_PASSWORD=your_mysql_password

# Meta API Configuration
META_ACCESS_TOKEN=your_access_token
META_CATALOG_ID=your_catalog_id
```

---

## ✅ MySQL Features

The schema now uses MySQL syntax:

- ✅ **AUTO_INCREMENT** instead of SERIAL
- ✅ **InnoDB** engine for transactions
- ✅ **utf8mb4** charset for full Unicode support
- ✅ **FULLTEXT INDEX** for fast full-text search
- ✅ **TIMESTAMP AUTO_UPDATE** for automatic updates
- ✅ **LONGTEXT** for large content fields

---

## 📊 Tables in MySQL

| Table | Purpose |
|-------|---------|
| `meta_products` | Main products (AUTO_INCREMENT ID) |
| `meta_product_attributes` | Basic + advanced attributes |
| `meta_product_variants` | Size, color variants |
| `meta_product_categories` | Category classification |
| `meta_catalogs` | Catalog information |
| `meta_product_search_cache` | Full-text search cache (FULLTEXT INDEX) |
| `meta_sync_logs` | Sync operation logs |
| `meta_product_config` | Configuration settings |
| `meta_sync_config` | Global configuration |

---

## 🔄 Sync with MySQL

```bash
# Set environment variables
export DB_HOST="localhost"
export DB_PORT="3306"
export DB_NAME="meta_commerce"
export DB_USER="root"
export DB_PASSWORD="your_password"
export META_ACCESS_TOKEN="your_token"
export META_CATALOG_ID="your_catalog"

# Run sync
php meta_commerce/sync.php
```

---

## 🧪 Verify Setup

```bash
# Connect to MySQL and verify tables
mysql -u root -p meta_commerce

# Show tables
SHOW TABLES;

# Count products
SELECT COUNT(*) FROM meta_products;

# Check last sync
SELECT * FROM meta_sync_logs ORDER BY created_at DESC LIMIT 1;

# Exit
EXIT;
```

---

## 🔧 MySQL Connection (PHP)

The `DatabaseConnection.php` now uses MySQL:

```php
require_once 'meta_commerce/DatabaseConnection.php';

// Connect to MySQL
$db = new DatabaseConnection(
    'localhost',      // Host
    'meta_commerce',  // Database
    'root',          // User
    'password',      // Password
    3306             // Port (optional, default 3306)
);

// Use database
$products = $db->query("SELECT * FROM meta_products");
```

---

## ✅ MySQL Syntax Changes from PostgreSQL

| Feature | PostgreSQL | MySQL |
|---------|-----------|-------|
| Auto ID | `SERIAL PRIMARY KEY` | `INT AUTO_INCREMENT PRIMARY KEY` |
| String matching | `ILIKE` | `LIKE` |
| Text type | `TEXT` | `LONGTEXT` |
| Timestamps | `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` | `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` |
| Auto-update | N/A | `ON UPDATE CURRENT_TIMESTAMP` |
| Engine | N/A | `ENGINE=InnoDB` |
| Charset | Default | `CHARACTER SET utf8mb4` |

---

## 📈 Performance Tips

### Enable Query Cache
```sql
SET GLOBAL query_cache_size = 67108864;  -- 64MB
SET GLOBAL query_cache_type = 1;
```

### Optimize Full-Text Search
The FULLTEXT index on `meta_product_search_cache` (search_text, keywords) automatically optimizes searches.

### Monitor Performance
```sql
-- Show slow queries
SHOW VARIABLES LIKE 'long_query_time';

-- Check index usage
ANALYZE TABLE meta_products;
```

---

## 🔐 Security for Production

```sql
-- Create dedicated user
CREATE USER 'meta_commerce'@'localhost' IDENTIFIED BY 'strong_password';

-- Grant permissions
GRANT ALL PRIVILEGES ON meta_commerce.* TO 'meta_commerce'@'localhost';

-- Apply changes
FLUSH PRIVILEGES;
```

---

## 🐛 Troubleshooting

### Connection Refused
```
Error: Connection refused
Solution: Check if MySQL is running (mysql -u root -p)
```

### Database Not Found
```
Error: Unknown database 'meta_commerce'
Solution: Run CREATE DATABASE command first
```

### Character Issues
```
Error: Incorrect string value
Solution: Database uses utf8mb4 - ensure your connection includes charset
```

### Full-Text Search Not Working
```
Solution: Ensure FULLTEXT INDEX exists on meta_product_search_cache (search_text, keywords)
```

---

## 📝 Summary

✅ **Database:** MySQL (InnoDB)  
✅ **Charset:** utf8mb4 (full Unicode)  
✅ **Full-Text Search:** FULLTEXT INDEX enabled  
✅ **Sync Logs:** Automatic logging  
✅ **Production Ready:** Security and performance optimized  

Your system is ready to use with MySQL! 🚀
