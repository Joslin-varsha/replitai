# Meta Commerce Integration

Complete Meta Catalog API integration for syncing products and searching with AI.

## 📦 Features

- ✅ Sync products from Meta Catalog API
- ✅ Store basic and advanced product configurations
- ✅ Full-text search with AI enhancement
- ✅ Product variants and categories support
- ✅ Search filtering (price, category, variants)
- ✅ PostgreSQL database
- ✅ PHP (Laravel-ready)

## 📂 Files

| File | Purpose |
|------|---------|
| `db_schema.sql` | PostgreSQL database schema |
| `MetaCommerceAPI.php` | Meta API client class |
| `DatabaseConnection.php` | PostgreSQL connection handler |
| `ProductSync.php` | Sync manager for products |
| `ProductSearch.php` | Search with AI integration |
| `sync.php` | Command-line sync script |
| `api.php` | REST API endpoints |

## 🚀 Quick Start

### 1. Setup Database

```bash
psql -U postgres -d meta_commerce -f db_schema.sql
```

### 2. Configure Environment

```bash
export META_ACCESS_TOKEN="your_meta_token"
export META_CATALOG_ID="your_catalog_id"
export DB_HOST="localhost"
export DB_NAME="meta_commerce"
export DB_USER="postgres"
export DB_PASSWORD="password"
```

### 3. Run Sync

```bash
php sync.php
```

Or with command-line arguments:

```bash
php sync.php --access-token=YOUR_TOKEN --catalog-id=YOUR_CATALOG
```

## 📊 Database Schema

### Core Tables

- **meta_products** - Main product table
- **meta_product_attributes** - Basic & advanced attributes
- **meta_product_variants** - Product variants (sizes, colors)
- **meta_product_categories** - Product categories
- **meta_catalogs** - Catalog information
- **meta_sync_logs** - Sync operation logs
- **meta_product_config** - Product configuration
- **meta_product_search_cache** - Full-text search cache

## 🔍 Search API

### Basic Search

```bash
GET /api.php?action=search&q=batman+shirts&limit=10
```

Response:
```json
{
  "success": true,
  "query": "batman shirts",
  "results": [
    {
      "id": 1,
      "name": "Batman Classic Shirt",
      "price": 29.99,
      "image_url": "..."
    }
  ],
  "count": 1
}
```

### Advanced Search with Filters

```bash
GET /api.php?action=search&q=shirt&min_price=10&max_price=100&category=clothing
```

### Get Product Details

```bash
GET /api.php?action=product&id=1
```

Response:
```json
{
  "success": true,
  "product": {
    "id": 1,
    "name": "Batman Classic Shirt",
    "price": 29.99,
    "description": "..."
  },
  "attributes": [...],
  "variants": [...],
  "categories": [...]
}
```

## 📝 Configuration

### Basic Configuration

Products have basic attributes:
- Name
- Description
- Price
- Status
- Image URL

### Advanced Configuration

Products can have:
- **Variants** - Size, color, other options
- **Categories** - Product classification
- **Custom Attributes** - Any Meta API attributes
- **Search Keywords** - For AI search optimization

## 🔄 Sync Process

1. Connects to Meta API
2. Fetches catalog details
3. Iterates through products
4. For each product:
   - Inserts/updates main product data
   - Syncs basic attributes
   - Syncs variants (if available)
   - Syncs categories
   - Updates search cache
5. Logs sync statistics

## 🎯 AI Search Integration

The `ProductSearch` class includes:

- **Full-text search** - Uses PostgreSQL full-text search
- **Relevance ranking** - Scores results by relevance
- **AI enhancement** - Optional OpenAI/Gemini integration
- **Filter support** - Price, category, variants, custom attributes

## 🔗 Laravel Integration

To convert to Laravel:

1. Create service classes in `app/Services/`
2. Create controllers in `app/Http/Controllers/`
3. Create models in `app/Models/`
4. Use Laravel's database migrations
5. Create API routes in `routes/api.php`

Example service structure:
```
app/
  Services/
    MetaCommerceService.php
    ProductSearchService.php
  Http/
    Controllers/
      ProductController.php
```

## 📋 API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | API status |
| `/search?q=...` | GET | Search products |
| `/product/{id}` | GET | Get product details |
| `/catalog/products` | GET | List all products |
| `/catalog` | GET | Get catalog info |
| `/sync/stats` | GET | Get sync statistics |

## ⚙️ Configuration Files

The system uses environment variables for configuration. Create a `.env` file:

```
META_ACCESS_TOKEN=your_access_token
META_CATALOG_ID=your_catalog_id
DB_HOST=localhost
DB_NAME=meta_commerce
DB_USER=postgres
DB_PASSWORD=your_password
```

## 🔐 Security Notes

- Store access tokens in environment variables
- Use HTTPS for API calls
- Validate all inputs before database operations
- Use prepared statements (already implemented)
- Add authentication to API endpoints in production

## 📊 Sync Statistics

After sync, check statistics:

```bash
# Get last sync details
SELECT * FROM meta_sync_logs ORDER BY created_at DESC LIMIT 1;

# Get product count
SELECT COUNT(*) FROM meta_products;

# Get products by status
SELECT status, COUNT(*) FROM meta_products GROUP BY status;
```

## 🐛 Troubleshooting

### Sync fails - "Database connection failed"
- Check database credentials
- Ensure PostgreSQL is running
- Verify database and user exist

### Sync fails - "Meta API error"
- Verify access token is valid
- Check catalog ID is correct
- Ensure token has proper permissions

### Search returns no results
- Check search cache is populated
- Verify products are marked as 'active'
- Check full-text search indexes

## 🚀 Next Steps

1. Configure Meta API credentials
2. Run initial sync: `php sync.php`
3. Test search API
4. Integrate with WhatsApp chat API
5. Convert to Laravel for production

## 📞 Support

For Meta API documentation: https://developers.facebook.com/docs/commerce-platform
