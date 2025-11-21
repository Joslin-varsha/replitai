# Meta Commerce Integration Setup Guide

## 🎯 Overview

Complete Meta Catalog integration for syncing products and catalogs from Meta (Facebook/Instagram) to your database with AI-powered search.

**What You Get:**
- ✅ Sync products from Meta Catalog API
- ✅ Store basic + advanced product configurations
- ✅ Full-text search + AI semantic search
- ✅ Product variants and categories
- ✅ REST API for search and retrieval
- ✅ PostgreSQL database
- ✅ PHP (Laravel-ready)

---

## 📁 File Structure

```
meta_commerce/
├── db_schema.sql              # PostgreSQL database schema
├── MetaCommerceAPI.php        # Meta API client
├── DatabaseConnection.php     # PostgreSQL connection
├── ProductSync.php            # Sync manager
├── ProductSearch.php          # Search engine with AI
├── sync.php                   # CLI sync script
├── api.php                    # REST API endpoints
└── README.md                  # Detailed documentation
```

---

## 🚀 Quick Setup (5 Steps)

### Step 1: Get Meta API Credentials

1. Go to [Meta for Developers](https://developers.facebook.com)
2. Create app → Commerce
3. Get your:
   - **Access Token** - For API authentication
   - **Catalog ID** - Your product catalog ID

### Step 2: Create Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Create database
CREATE DATABASE meta_commerce;

# Exit and run schema
psql -U postgres -d meta_commerce -f meta_commerce/db_schema.sql
```

### Step 3: Configure Environment

Create `.env` file in project root:

```bash
# Meta API
META_ACCESS_TOKEN=your_access_token_here
META_CATALOG_ID=your_catalog_id_here

# Database
DB_HOST=localhost
DB_NAME=meta_commerce
DB_USER=postgres
DB_PASSWORD=your_password
```

### Step 4: Run Initial Sync

```bash
# Load environment
source .env

# Run sync
php meta_commerce/sync.php
```

Output:
```
[INFO] Starting Meta Commerce Sync
[INFO] Catalog ID: YOUR_CATALOG_ID
[INFO] Connecting to database...
[OK] Database connected
[INFO] Starting product sync...
[SUCCESS] Product sync completed in 45 seconds

=== SYNC REPORT ===
Status: completed
Products Synced: 150
Products Updated: 0
Products Failed: 0

Total products in database: 150
```

### Step 5: Test Search API

```bash
# Start PHP server
php -S localhost:8001 -t meta_commerce/

# Test search in browser or curl
curl "http://localhost:8001/api.php?q=shirt&limit=10"
```

---

## 📊 Database Schema

### 1. `meta_products` - Main Product Table

```sql
CREATE TABLE meta_products (
    id SERIAL PRIMARY KEY,
    meta_product_id VARCHAR(255) UNIQUE,
    name VARCHAR(500),
    price DECIMAL(10, 2),
    description TEXT,
    image_url TEXT,
    status VARCHAR(50),
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### 2. `meta_product_attributes` - Basic & Advanced Configs

```sql
CREATE TABLE meta_product_attributes (
    id SERIAL PRIMARY KEY,
    product_id INTEGER,
    attribute_name VARCHAR(255),
    attribute_value TEXT,
    attribute_type VARCHAR(50),  -- 'basic' or 'advanced'
    created_at TIMESTAMP
);
```

### 3. `meta_product_variants` - Sizes, Colors, etc.

```sql
CREATE TABLE meta_product_variants (
    id SERIAL PRIMARY KEY,
    product_id INTEGER,
    variant_sku VARCHAR(255),
    variant_name VARCHAR(255),
    variant_value VARCHAR(255),  -- 'Large', 'Red', etc.
    price DECIMAL(10, 2),
    quantity_in_stock INTEGER
);
```

### 4. Other Tables

- `meta_product_categories` - Product categories
- `meta_catalogs` - Catalog information
- `meta_product_search_cache` - Full-text search cache
- `meta_sync_logs` - Sync operation logs
- `meta_product_config` - Product configuration

---

## 🔄 Sync Workflow

```
Meta Catalog API
       ↓
  [MetaCommerceAPI.php]
       ↓
  Fetch Products
       ↓
  [ProductSync.php]
       ↓
  For Each Product:
  ├─ Insert/Update main data
  ├─ Store basic attributes
  ├─ Store variants (sizes, colors)
  ├─ Store categories
  └─ Update search cache
       ↓
  PostgreSQL Database
       ↓
  [ProductSearch.php]
       ↓
  Full-Text + AI Search
```

---

## 🔍 API Endpoints

### Search Products

**Request:**
```
GET /api.php?q=batman+shirts&limit=10
```

**Response:**
```json
{
  "success": true,
  "query": "batman shirts",
  "results": [
    {
      "id": 1,
      "meta_product_id": "BAT-001",
      "name": "Batman Classic Shirt",
      "price": 29.99,
      "image_url": "https://...",
      "status": "active"
    }
  ],
  "count": 1
}
```

### Advanced Search with Filters

**Request:**
```
GET /api.php?q=shirt&min_price=20&max_price=50&category=clothing
```

**Response:**
```json
{
  "success": true,
  "results": [...],
  "count": 5
}
```

### Get Product Details

**Request:**
```
GET /api.php?action=product&id=1
```

**Response:**
```json
{
  "success": true,
  "product": {
    "id": 1,
    "name": "Batman Classic Shirt",
    "price": 29.99,
    "description": "Classic Batman logo tee"
  },
  "attributes": [
    {
      "attribute_name": "material",
      "attribute_value": "100% cotton"
    }
  ],
  "variants": [
    {
      "variant_name": "Size: Large",
      "variant_value": "Large",
      "price": 29.99
    }
  ],
  "categories": [
    {
      "category_name": "T-Shirts"
    }
  ]
}
```

### List All Products

**Request:**
```
GET /api.php?action=catalog/products&limit=50&offset=0
```

### Get Sync Statistics

**Request:**
```
GET /api.php?action=sync/stats
```

**Response:**
```json
{
  "success": true,
  "last_sync": {
    "sync_type": "full_sync",
    "status": "completed",
    "products_synced": 150,
    "products_updated": 5,
    "products_failed": 0,
    "completed_at": "2025-11-21 10:30:00"
  }
}
```

---

## 🎯 Configuration Options

### Basic Configuration (Automatic)

Products automatically store:
- Product name
- Description
- Price
- Status (active/inactive)
- Image URL
- Last updated time

### Advanced Configuration (Optional)

Store additional data:
- **Variants** - Size, color, style options with separate pricing
- **Categories** - Product classification
- **Custom Attributes** - Any Meta API custom attributes
- **Stock Levels** - Inventory per variant

Example with advanced config:

```json
{
  "id": 1,
  "name": "Batman T-Shirt",
  "price": 29.99,
  "variants": [
    {
      "variant_name": "Size: Small",
      "variant_value": "Small",
      "price": 29.99,
      "quantity": 50
    },
    {
      "variant_name": "Size: Large",
      "variant_value": "Large",
      "price": 34.99,
      "quantity": 30
    }
  ],
  "attributes": [
    {
      "attribute_name": "material",
      "attribute_value": "100% cotton",
      "type": "advanced"
    },
    {
      "attribute_name": "care_instructions",
      "attribute_value": "Machine wash warm",
      "type": "advanced"
    }
  ]
}
```

---

## 🤖 AI Search Integration

The search system includes AI capability:

1. **Full-Text Search** (Fast)
   - Uses PostgreSQL full-text indexes
   - Searches product names and descriptions
   - Returns instant results

2. **AI Semantic Search** (Smart)
   - Optional: Integrate with OpenAI or Gemini
   - Understands meaning, not just keywords
   - Better matching for natural language queries

3. **Relevance Ranking**
   - Scores results by relevance
   - Weights exact matches higher
   - Returns best results first

**Example:**
```php
// Basic search
GET /api.php?q=blue shirt
// Results: All products with "blue" and "shirt"

// With AI enhancement
GET /api.php?q=what batman shirts do you have
// Results: Batman products that are shirts (understands intent)
```

---

## 📝 Recurring Sync

Schedule syncs to keep products updated:

### Option 1: Cron Job (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add this line to sync every 6 hours
0 */6 * * * cd /path/to/project && php meta_commerce/sync.php >> /var/log/meta-sync.log 2>&1
```

### Option 2: Laravel Task Scheduler

```php
// In app/Console/Kernel.php
protected function schedule(Schedule $schedule)
{
    $schedule->call(function () {
        $sync = new ProductSync($db, $meta_api);
        $sync->syncAllProducts();
    })->everyFourHours();
}
```

---

## 🔐 Security

### Access Control

Always protect API endpoints in production:

```php
// Add authentication check
if (!isset($_SERVER['HTTP_AUTHORIZATION'])) {
    http_response_code(401);
    exit;
}

// Check API key
$api_key = str_replace('Bearer ', '', $_SERVER['HTTP_AUTHORIZATION']);
if ($api_key !== getenv('API_KEY')) {
    http_response_code(403);
    exit;
}
```

### Best Practices

- ✅ Store tokens in environment variables
- ✅ Use HTTPS only
- ✅ Validate all inputs
- ✅ Use prepared statements (already done)
- ✅ Limit API rate
- ✅ Log all operations

---

## 🚀 Integration with WhatsApp Chatbot

Connect Meta Commerce to your WhatsApp AI chatbot:

```python
# In Python ChatController
from meta_commerce.product_search import ProductSearch

class ChatController:
    def search_products(self, query):
        # Call Meta Commerce Search API
        response = requests.get(
            'http://localhost:8001/api.php',
            params={'q': query, 'limit': 10}
        )
        
        products = response.json()['results']
        return products
```

---

## 🧪 Testing

### Test Sync

```bash
php meta_commerce/sync.php --access-token=YOUR_TOKEN --catalog-id=YOUR_ID
```

### Test Search

```bash
# In browser
http://localhost:8001/api.php?q=shirt&limit=5

# Or with curl
curl "http://localhost:8001/api.php?q=shirt&limit=5"
```

### Check Database

```bash
psql -U postgres -d meta_commerce

# Count products
SELECT COUNT(*) FROM meta_products;

# View last sync
SELECT * FROM meta_sync_logs ORDER BY created_at DESC LIMIT 1;

# Search test
SELECT * FROM meta_products WHERE name ILIKE '%shirt%';
```

---

## 📚 Laravel Conversion

When converting to Laravel:

### 1. Create Service Classes

```php
// app/Services/MetaCommerceService.php
class MetaCommerceService
{
    public function syncProducts()
    {
        $sync = new ProductSync(DB::connection(), $this->getMetaAPI());
        return $sync->syncAllProducts();
    }
}
```

### 2. Create Controller

```php
// app/Http/Controllers/ProductController.php
class ProductController extends Controller
{
    public function search(Request $request)
    {
        $search = new ProductSearch(DB::connection());
        return $search->search($request->input('q'), 10);
    }
}
```

### 3. Create Routes

```php
// routes/api.php
Route::get('/products/search', [ProductController::class, 'search']);
Route::get('/products/{id}', [ProductController::class, 'show']);
```

### 4. Create Models

```php
// app/Models/MetaProduct.php
class MetaProduct extends Model
{
    protected $table = 'meta_products';
}
```

---

## 🎉 Summary

✅ **Database:** PostgreSQL with 8 optimized tables  
✅ **Sync:** Full Meta Catalog product synchronization  
✅ **Search:** Full-text + AI-powered search  
✅ **Config:** Basic and advanced product configurations  
✅ **API:** REST endpoints for search and retrieval  
✅ **Ready:** For Laravel conversion  

**Next Steps:**
1. Set Meta API credentials
2. Create PostgreSQL database
3. Run `php meta_commerce/sync.php`
4. Test search API
5. Integrate with WhatsApp chatbot
6. Convert to Laravel (optional)

---

## 📞 Support

- Meta API docs: https://developers.facebook.com/docs/commerce-platform
- PostgreSQL docs: https://www.postgresql.org/docs/
- See `meta_commerce/README.md` for detailed documentation
