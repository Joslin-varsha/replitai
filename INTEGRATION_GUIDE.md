# 4 Ecommerce Search Types Integration Guide

## System Architecture

Your AI chatbot now supports **4 ecommerce search types**:

```
User Query
    ↓
Chat Controller
    ↓
   Route by platform_type
    ↙  ↓    ↓    ↘
Shopify  WooCommerce  Custom/Excel  Meta
  ↓         ↓           ↓           ↓
ShopifyAdapter  WooCommerceAdapter  GenericAdapter  MetaAdapter
  ↓         ↓           ↓           ↓
API Call   API Call    RAG Search   MySQL Search
```

---

## 1. Shopify Search

### Configuration
```json
{
  "platform_type": "shopify",
  "ecommerce_config": {
    "store_name": "mystore",
    "api_key": "shpua_...",
    "api_secret": "..."
  }
}
```

### Search Flow
1. User: "Do you have Batman shirts?"
2. Controller → `ShopifyAdapter.search_products("Batman shirts")`
3. Shopify API → Returns matching products
4. AI formats results and shows to customer

---

## 2. WooCommerce Search

### Configuration
```json
{
  "platform_type": "woocommerce",
  "ecommerce_config": {
    "api_url": "https://mystore.com",
    "api_key": "ck_...",
    "api_secret": "cs_..."
  }
}
```

### Search Flow
1. User: "Show me T-shirts"
2. Controller → `WooCommerceAdapter.search_products("T-shirts")`
3. WooCommerce API → Returns matching products
4. AI formats results

---

## 3. Custom/Excel Search (RAG)

### Configuration
```json
{
  "platform_type": "general",
  "ecommerce_config": {
    "api_url": null,
    "api_key": null
  }
}
```

### Setup Flow
1. **Upload Excel**: Place CSV file in `./data/clients/{client_id}/products.xlsx`
2. **Train AI**: `python train_from_excel.py client_id`
3. **RAG Search**: Semantic search using ChromaDB vectors
4. Stores knowledge in `./data/clients/{client_id}/chroma_db`

### Search Flow
1. User: "What products do you have?"
2. Controller → Loads RAG agent from vector store
3. Semantic search → Finds relevant documents
4. AI answers based on trained knowledge

---

## 4. Meta Commerce Search

### Setup Steps

#### Step 1: Sync Products from Meta API
```bash
# Set environment variables
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
export META_ACCESS_TOKEN=your_token
export META_CATALOG_ID=your_catalog_id

# Option A: CLI sync
php meta_commerce/meta.php sync

# Option B: Browser sync
curl "http://localhost:8001/meta.php?action=sync"
```

#### Step 2: Configure Client for Meta
```json
{
  "platform_type": "meta",
  "ecommerce_config": {
    "db_host": "localhost",
    "db_port": 8001
  }
}
```

#### Step 3: Train AI from Meta (Optional)
```bash
python train_from_meta.py client_id http://localhost:8001/meta.php
```

### Search Flow
1. User: "Do you have Batman products?"
2. Controller → `MetaAdapter.search_products("Batman")`
3. Meta MySQL API → Direct database search
4. Returns products with variants
5. AI shows results to customer

### Product Details with Variants
```bash
curl "http://localhost:8001/meta.php?action=product&id=1"
```

Returns:
```json
{
  "success": true,
  "product": {
    "id": 1,
    "name": "T-Shirt",
    "price": 29.99,
    "description": "Premium T-Shirt"
  },
  "variants": [
    {
      "variant_sku": "shirt-sm-red",
      "variant_type": "Size",
      "variant_value": "Small",
      "price": 29.99,
      "quantity_in_stock": 50
    },
    {
      "variant_sku": "shirt-md-red",
      "variant_type": "Size",
      "variant_value": "Medium",
      "price": 29.99,
      "quantity_in_stock": 100
    }
  ],
  "variants_count": 2
}
```

---

## Routing Logic in Chat Controller

The adapter selection happens in `ecommerce_tools.py`:

```python
# Get platform type from client config
config = ClientConfig().get_config(client_id)
platform_type = config.get("platform_type", "general")

# Route to correct adapter
adapter = get_adapter(platform_type, config.get("ecommerce_config", {}))

# Platform-specific behavior:
# - "shopify" → Direct API search
# - "woocommerce" → Direct API search
# - "meta" → MySQL database search
# - "general" → RAG semantic search (if trained)
```

---

## Setup Checklist

### All 4 Platforms
- [ ] Client configuration created (`client_configs.json`)
- [ ] Platform type specified in config

### Shopify
- [ ] Store name, API key, API secret configured
- [ ] Shopify API access token valid

### WooCommerce
- [ ] Store URL, consumer key, consumer secret configured
- [ ] WooCommerce REST API enabled

### Custom/Excel
- [ ] Excel file placed at `./data/clients/{client_id}/products.xlsx`
- [ ] Ran `python train_from_excel.py client_id`
- [ ] ChromaDB vector store created

### Meta
- [ ] MySQL database setup with schema
- [ ] Products synced from Meta API
- [ ] Optionally trained with `python train_from_meta.py client_id`

---

## Quick Start Examples

### Example 1: Shopify Client
```bash
# Config
python setup_config.py shopify_client shopify \
  --store mystore \
  --api_key shpua_... \
  --api_secret ...

# Ready to go!
```

### Example 2: Meta Client
```bash
# Sync products
curl "http://localhost:8001/meta.php?action=sync"

# Configure
python setup_config.py meta_client meta \
  --db_host localhost \
  --db_port 8001

# Optionally train AI
python train_from_meta.py meta_client

# Ready to go!
```

### Example 3: Custom Excel Client
```bash
# 1. Create Excel file: data/clients/custom_client/products.xlsx
# 2. Train
python train_from_excel.py custom_client

# 3. Configure
python setup_config.py custom_client general

# Ready to go!
```

---

## Testing Search

```bash
# Test Shopify search
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "test_user",
    "message": "Do you have Batman shirts?"
  }'

# Test Meta search
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "test_user",
    "message": "What products do you have?"
  }'

# Test Excel/RAG search
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "test_user",
    "message": "Tell me about your products"
  }'
```

---

## Performance Notes

- **Shopify/WooCommerce**: Direct API calls, real-time data
- **Meta**: Direct MySQL search, very fast (<1s)
- **Custom/Excel**: RAG search, semantic accuracy

Choose based on your needs:
- Real-time inventory sync? → Shopify/WooCommerce
- Large product catalog? → Meta Commerce
- FAQ/custom knowledge? → Custom/Excel (RAG)

---

