# Complete System Overview

## Architecture

```
FastAPI Server (http://localhost:5000)
├── /chat                    → Main chat endpoint
├── /setup/config           → Client configuration
└── /webhook                → WhatsApp webhook

RAG Router (Intent Classification)
├── General Query           → RAG Search
├── Product Search          → RAG Search + Platform-Specific
├── Order Status            → Order Lookup
├── Order Creation          → Multi-Item Order
└── Order Update            → Order Management
```

---

## 4 Platform Types

### 1. Shopify
- **Training:** `python train_from_shopify.py client_id store_name api_key`
- **Storage:** ChromaDB vector store
- **Search:** RAG semantic search
- **Orders:** Shopify API integration

### 2. WooCommerce
- **Training:** `python train_from_woocommerce.py client_id api_url key secret`
- **Storage:** ChromaDB vector store
- **Search:** RAG semantic search
- **Orders:** WooCommerce API integration

### 3. Meta Commerce
- **Sync:** `curl http://localhost:8001/meta.php?action=sync`
- **Training:** `python train_from_meta.py client_id`
- **Storage:** ChromaDB vector store + MySQL database
- **Search:** RAG semantic search + direct DB search
- **Orders:** Meta Commerce system

### 4. Custom/Excel
- **Upload:** Place Excel in `./data/clients/{client_id}/products.xlsx`
- **Training:** `python train_from_excel.py client_id`
- **Storage:** ChromaDB vector store
- **Search:** RAG semantic search
- **Orders:** Local database

---

## Verification Order

Test each platform in this order:

1. **VERIFY_SHOPIFY.md** - Shopify complete flow
   - Configuration → Training → Product Search → Order Creation

2. **VERIFY_WOOCOMMERCE.md** - WooCommerce complete flow
   - Configuration → Training → Product Search → Order Creation

3. **VERIFY_META.md** - Meta complete flow
   - Database Setup → Sync → Training → Product Search → Order Creation

4. **VERIFY_EXCEL.md** - Custom/Excel complete flow
   - Configuration → Excel Upload → Training → Product Search → Order Creation

---

## Key Files

### Core System
- `api.py` - FastAPI server with chat/webhook endpoints
- `chat_controller.py` - RAG router and intent classification
- `conversation_memory.py` - Multi-turn memory management

### Platform Adapters
- `ecommerce_adapter.py` - Base adapter + Shopify/WooCommerce/Generic
- `meta_ecommerce_adapter.py` - Meta adapter

### Training Scripts
- `train_from_shopify.py` - Shopify training
- `train_from_woocommerce.py` - WooCommerce training
- `train_from_meta.py` - Meta training
- `train_from_excel.py` - Excel training

### Configuration & Tools
- `client_config.py` - Client configuration management
- `ecommerce_tools.py` - Product search and order tools
- `order_management.py` - Order creation and status
- `rag_agent.py` - RAG search agent

### Meta Commerce
- `meta_commerce/meta.php` - Meta MySQL wrapper
- `meta_commerce/schema.sql` - Database schema

---

## Testing Flow

1. **Start Server:**
   ```bash
   python api.py
   ```

2. **Choose Platform & Follow Verification Guide:**
   - VERIFY_SHOPIFY.md
   - VERIFY_WOOCOMMERCE.md
   - VERIFY_META.md
   - VERIFY_EXCEL.md

3. **Test Each Step:**
   - Configuration
   - Training
   - Product Search
   - Multiple Product Selection
   - Order Creation
   - Order Status Check

---

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| Products not found | Check OPENAI_API_KEY, retrain |
| ChromaDB error | Delete folder, retrain |
| Order creation fails | Verify customer info complete |
| Meta sync fails | Check MySQL connection |
| WooCommerce API error | Verify REST API enabled |

---

## Next Steps

1. ✅ Start FastAPI server
2. ✅ Choose one platform to test
3. ✅ Follow corresponding VERIFY_*.md file
4. ✅ Complete each step with API requests
5. ✅ Verify responses match expected output
6. ✅ Move to next platform
7. ✅ Deploy to production

---
