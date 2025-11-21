# 4 Ecommerce Platforms - Trained Data Search (RAG)

## System Architecture

All 4 ecommerce platforms use **trained data search (RAG semantic search)**:

```
User Query
    ↓
Chat Controller
    ↓
Load RAG Agent from ChromaDB Vector Store
    ↓
Semantic Search in Trained Data
    ↓
AI Answer
```

---

## Training Workflow - All Platforms Use Same Flow

### 1. Shopify Training

```bash
# Fetch products from Shopify → Train to vector store
python train_from_shopify.py client_id store_name api_key

# Example:
python train_from_shopify.py acme_corp mystore shpua_...
```

**Config:**
```json
{
  "platform_type": "shopify",
  "ecommerce_config": {
    "store_name": "mystore",
    "api_key": "shpua_..."
  }
}
```

**Search Flow:**
User → RAG Query → Semantic search in Shopify products → Answer

---

### 2. WooCommerce Training

```bash
# Fetch products from WooCommerce → Train to vector store
python train_from_woocommerce.py client_id api_url key secret

# Example:
python train_from_woocommerce.py acme_corp https://mystore.com ck_... cs_...
```

**Config:**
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

---

### 3. Meta Commerce Training

```bash
# 1. Sync from Meta API
curl "http://localhost:8001/meta.php?action=sync"

# 2. Train to vector store
python train_from_meta.py client_id http://localhost:8001/meta.php
```

**Config:**
```json
{
  "platform_type": "meta",
  "ecommerce_config": {
    "db_host": "localhost",
    "db_port": 8001
  }
}
```

---

### 4. Custom/Excel Training

```bash
# Place Excel at: ./data/clients/{client_id}/products.xlsx
# Train to vector store
python train_from_excel.py client_id
```

**Config:**
```json
{
  "platform_type": "general",
  "ecommerce_config": {}
}
```

---

## Training Commands Summary

| Platform | Command |
|----------|---------|
| **Shopify** | `python train_from_shopify.py client_id store_name api_key` |
| **WooCommerce** | `python train_from_woocommerce.py client_id api_url key secret` |
| **Meta** | `python train_from_meta.py client_id http://localhost:8001/meta.php` |
| **Excel** | `python train_from_excel.py client_id` |

---

## All Use RAG Semantic Search

✅ Better relevance (understands context, synonyms)
✅ Same method across all platforms
✅ Works with natural language questions
✅ Supports OpenAI and Gemini models
✅ Stores in: `./data/clients/{client_id}/chroma_db`

---

