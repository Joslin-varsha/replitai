# 🚀 MySQL Quick Start - Meta Commerce

## 3-Step Setup

### Step 1: Create Database
```bash
# Connect to MySQL
mysql -u root -p

# Create database
CREATE DATABASE meta_commerce CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# Exit and run schema
EXIT;
mysql -u root -p meta_commerce < meta_commerce/db_schema.sql
```

### Step 2: Configure Environment
```bash
cat > .env << 'ENVFILE'
# MySQL
DB_HOST=localhost
DB_PORT=3306
DB_NAME=meta_commerce
DB_USER=root
DB_PASSWORD=your_mysql_password

# Meta API
META_ACCESS_TOKEN=your_token
META_CATALOG_ID=your_catalog_id
ENVFILE
```

### Step 3: Test & Sync
```bash
# Load env
source .env

# Test connection
php meta_commerce/sync.php

# Test search
php -S localhost:8001 -t meta_commerce/
# Visit: http://localhost:8001/api.php?q=batman&limit=5
```

## ✅ MySQL Conversion Complete

**All Files Converted:**
- ✅ `db_schema.sql` - MySQL syntax (InnoDB, FULLTEXT INDEX)
- ✅ `DatabaseConnection.php` - MySQL PDO connection
- ✅ `ProductSync.php` - MySQL compatible
- ✅ `ProductSearch.php` - MySQL FULLTEXT search
- ✅ `sync.php` - MySQL ready
- ✅ `api.php` - MySQL endpoints

**Key MySQL Features:**
- AUTO_INCREMENT instead of SERIAL
- utf8mb4 charset for Unicode
- FULLTEXT INDEX for fast search
- InnoDB for transactions
- ON UPDATE CURRENT_TIMESTAMP

See `MYSQL_SETUP.md` for complete guide.
