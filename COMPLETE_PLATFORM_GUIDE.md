# Complete Platform Guide - All 4 Platforms

## Quick Reference

| Platform | Training | Storage | Search | Orders |
|----------|----------|---------|--------|--------|
| **Shopify** | `train_from_shopify.py` | ChromaDB | RAG Semantic | Shopify API |
| **WooCommerce** | `train_from_woocommerce.py` | ChromaDB | RAG Semantic | WooCommerce API |
| **Meta** | `train_from_meta.py` | ChromaDB + MySQL | RAG Semantic | Meta System |
| **Excel/Custom** | `train_from_excel.py` | ChromaDB | RAG Semantic | Local DB |

---

## Complete Workflow: Shopify Example

### 1. Configuration
```json
// data/client_configs.json
{
  "acme_corp": {
    "platform_type": "shopify",
    "ecommerce_config": {
      "store_name": "mystore",
      "api_key": "shpua_..."
    }
  }
}
```

### 2. Train Products
```bash
python train_from_shopify.py acme_corp mystore shpua_...
# Output: ./data/clients/acme_corp/chroma_db
```

### 3. Test Product Search
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "acme_corp",
    "user_id": "cust_1",
    "message": "Do you have Batman shirts?"
  }'
```

### 4. Select Products
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "acme_corp",
    "user_id": "cust_1",
    "message": "I want 2 in medium and 1 hoodie in large"
  }'
```

### 5. Create Order
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "acme_corp",
    "user_id": "cust_1",
    "message": "Create order. Name: John, Email: john@example.com, Phone: 555-0123, Address: 123 Main, City: NYC, State: NY, Zip: 10001"
  }'
```

### 6. Check Order Status
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "acme_corp",
    "user_id": "cust_1",
    "message": "What is the status of my order?"
  }'
```

---

## Complete Workflow: WooCommerce Example

### 1. Configuration
```json
{
  "shop_a": {
    "platform_type": "woocommerce",
    "ecommerce_config": {
      "api_url": "https://myshop.com",
      "api_key": "ck_...",
      "api_secret": "cs_..."
    }
  }
}
```

### 2. Train Products
```bash
python train_from_woocommerce.py shop_a https://myshop.com ck_... cs_...
```

### 3-6. Same as Shopify (chat API calls are identical)

---

## Complete Workflow: Meta Example

### 1. Setup Database
```bash
# Create MySQL database
mysql -u root -p < meta_commerce/schema.sql

# Set environment variables
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
export META_ACCESS_TOKEN=your_token
export META_CATALOG_ID=your_catalog_id
```

### 2. Sync Products
```bash
curl "http://localhost:8001/meta.php?action=sync"
# Returns: {"success": true, "products_synced": 150}
```

### 3. Configuration
```json
{
  "meta_shop": {
    "platform_type": "meta",
    "ecommerce_config": {
      "db_host": "localhost",
      "db_port": 8001
    }
  }
}
```

### 4. Train Products (Optional)
```bash
python train_from_meta.py meta_shop http://localhost:8001/meta.php
```

### 5-9. Same as Shopify (chat API calls work identically)

---

## Complete Workflow: Custom/Excel Example

### 1. Configuration
```json
{
  "custom_shop": {
    "platform_type": "general",
    "ecommerce_config": {}
  }
}
```

### 2. Upload Excel
```
Place file at: ./data/clients/custom_shop/products.xlsx

Format:
Product Title | Variant SKU | Variant Price | Variant Inventory Qty
Batman Shirt  | BAT-001-M   | 29.99         | 75
```

### 3. Train Products
```bash
python train_from_excel.py custom_shop
```

### 4-8. Same as Shopify (chat API calls work identically)

---

## Key Differences

### Training Phase
- **Shopify**: Fetches from Shopify API
- **WooCommerce**: Fetches from WooCommerce API
- **Meta**: Fetches from MySQL database
- **Excel**: Reads from local Excel file

### Search Phase
All 4 use **identical** RAG semantic search method.

### Order Creation
- **Shopify**: Uses Shopify Draft Order API
- **WooCommerce**: Uses WooCommerce Order API
- **Meta**: Uses Meta Commerce system
- **Excel**: Stores in local database

---

## Verification Order

1. ✅ Read SYSTEM_OVERVIEW.md
2. ✅ Read RAG_ROUTER_GUIDE.md
3. ✅ Choose a platform
4. ✅ Follow VERIFY_SHOPIFY.md (or WooCommerce/Meta/Excel)
5. ✅ Test each step with curl requests
6. ✅ Verify responses match expected output
7. ✅ Repeat for other platforms

---

## File Organization

```
./
├── api.py                      # FastAPI server
├── chat_controller.py          # RAG router
├── conversation_memory.py      # Memory management
├── ecommerce_adapter.py        # Platform adapters
├── meta_ecommerce_adapter.py   # Meta adapter
├── rag_agent.py               # RAG search
├── order_management.py        # Order tools
├── client_config.py           # Config management
│
├── train_from_shopify.py      # Shopify training
├── train_from_woocommerce.py  # WooCommerce training
├── train_from_meta.py         # Meta training
├── train_from_excel.py        # Excel training
│
├── meta_commerce/
│   ├── meta.php               # Meta API wrapper
│   └── schema.sql             # MySQL schema
│
├── data/
│   ├── clients.json           # Client registry
│   ├── client_configs.json    # Client configs
│   ├── conversations.db       # SQLite memory
│   └── clients/
│       ├── acme_corp/
│       │   ├── chroma_db/     # Vector store
│       │   └── products.xlsx  # Excel (if custom)
│       └── ...
│
├── SYSTEM_OVERVIEW.md
├── RAG_ROUTER_GUIDE.md
├── VERIFICATION_GUIDE.md
├── VERIFY_SHOPIFY.md
├── VERIFY_WOOCOMMERCE.md
├── VERIFY_META.md
├── VERIFY_EXCEL.md
└── COMPLETE_PLATFORM_GUIDE.md
```

---

## Testing All 4 Platforms

```bash
# 1. Start server
python api.py

# 2. Test Shopify
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" \
  -d '{"client_id":"shopify_test","user_id":"u1","message":"Do you have shirts?"}'

# 3. Test WooCommerce  
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" \
  -d '{"client_id":"woo_test","user_id":"u2","message":"Show me shoes"}'

# 4. Test Meta
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" \
  -d '{"client_id":"meta_test","user_id":"u3","message":"What products?"}'

# 5. Test Excel
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" \
  -d '{"client_id":"excel_test","user_id":"u4","message":"Do you have Batman?"}'
```

---

