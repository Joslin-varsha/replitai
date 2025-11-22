# Training Architecture - Updated to Unified API Approach

## What Changed

Your training scripts have been completely updated to use a **unified API-based approach**.

### OLD Approach (Removed)
❌ Training scripts called platform APIs directly:
- `train_from_shopify.py` → Shopify API (hardcoded credentials)
- `train_from_woocommerce.py` → WooCommerce API (hardcoded credentials)  
- `train_from_meta.py` → Meta API (hardcoded credentials)

### NEW Approach (Current) ✅
✅ Training scripts call **YOUR backend API**:
- `train_from_shopify.py` → YOUR API (`/api/products?platform=shopify`)
- `train_from_woocommerce.py` → YOUR API (`/api/products?platform=woocommerce`)
- `train_from_meta.py` → YOUR API (`/api/products?platform=meta`)

---

## Benefits of New Approach

| Feature | OLD | NEW |
|---------|-----|-----|
| **API Keys in Scripts** | ❌ Yes (hardcoded) | ✅ No (kept on your server) |
| **Platform Flexibility** | ❌ Each has own logic | ✅ Unified flow for all |
| **Data Source Control** | ❌ Direct API access | ✅ You control output |
| **Easy to Add Platforms** | ❌ Need new script | ✅ Just add DB query |
| **Production Ready** | ❌ Credentials exposed | ✅ Secure credentials |

---

## How It Works Now

### 1. Your Backend Syncs Data
```
Your Backend Server
  ↓
  Shopify API → Database
  WooCommerce API → Database
  Meta Database → Database
  ↓
  /api/products endpoint
```

### 2. Training Script Calls Your API
```
curl "http://your-backend.com/api/products?client_id=shopify_client&platform=shopify"

Returns:
{
  "success": true,
  "products": [...]
}
```

### 3. Training Script Trains Vector Store
```
products = response.json()['products']
vector_store = Chroma.from_texts(
    texts=chunks,
    embedding=embeddings,
    persist_directory=f"data/clients/{client_id}/chroma_db"
)
```

---

## What You Need to Do

### Step 1: Implement Backend API
Create ONE endpoint on your server:
```
GET /api/products?client_id={client_id}&platform={platform}
```

See `BACKEND_API_IMPLEMENTATION_GUIDE.md` for complete details and examples.

### Step 2: Return Standardized JSON
Your API must return products in this format:
```json
{
  "success": true,
  "client_id": "shopify_client",
  "platform": "shopify",
  "total_products": 150,
  "products": [
    {
      "id": "123",
      "name": "Product Name",
      "price": "29.99",
      "sku": "SKU-001",
      "description": "Description",
      "variants": [...]
    }
  ]
}
```

### Step 3: Train Using Updated Scripts
```bash
# Shopify
python training/train_from_shopify.py shopify_client http://your-backend.com

# WooCommerce
python training/train_from_woocommerce.py woo_client http://your-backend.com

# Meta
python training/train_from_meta.py meta_client http://your-backend.com
```

---

## Training Script Files Updated

### 1. training/train_from_shopify.py
```python
# OLD: Called Shopify API directly
products = fetch_shopify_products(store_name, api_key, api_secret)

# NEW: Calls your backend API
products = fetch_products_from_api(client_id, api_url)
```

**Changes:**
- Removed direct Shopify API calls
- Added `fetch_products_from_api()` function
- Takes `api_url` parameter instead of Shopify credentials
- Calls: `GET {api_url}/api/products?client_id=X&platform=shopify`

### 2. training/train_from_woocommerce.py
```python
# OLD: Called WooCommerce API directly
products = fetch_woocommerce_products(api_url, consumer_key, consumer_secret)

# NEW: Calls your backend API
products = fetch_products_from_api(client_id, api_url)
```

**Changes:**
- Removed WooCommerce API authentication
- Added `fetch_products_from_api()` function
- Takes your API URL parameter
- Calls: `GET {api_url}/api/products?client_id=X&platform=woocommerce`

### 3. training/train_from_meta.py
```python
# OLD: Called Meta API directly
products = fetch_meta_products(meta_api_url)

# NEW: Calls your backend API
products = fetch_products_from_api(client_id, api_url)
```

**Changes:**
- Removed Meta API calls
- Added `fetch_products_from_api()` function
- Takes your API URL parameter
- Calls: `GET {api_url}/api/products?client_id=X&platform=meta`

---

## Documentation Files

### 1. API_CONTRACT.md
Shows the exact API format you need to implement:
- Request format (query parameters)
- Response format (JSON structure)
- Field descriptions
- Error handling

### 2. BACKEND_API_IMPLEMENTATION_GUIDE.md
Complete guide to implement your `/api/products` endpoint:
- Full specifications
- PHP implementation example
- Python (Flask) example
- MySQL example
- Step-by-step checklist

### 3. COMPLETE_PROJECT_API_GUIDE.md
Main documentation for the entire chatbot system:
- Chat API endpoints
- All query types
- Workflows with examples
- Error responses

---

## Example: How Training Works Now

### Before (OLD)
```
1. python train_from_shopify.py shopify_client myshop key secret
2. Script calls Shopify API directly
3. Gets products from Shopify
4. Trains vector store
⚠️ Problem: API keys in script!
```

### After (NEW)
```
1. python train_from_shopify.py shopify_client http://your-backend.com
2. Script calls your API: /api/products?client_id=shopify_client&platform=shopify
3. Your API calls Shopify API (credentials on your server)
4. Your API returns products in standard format
5. Script trains vector store
✅ Secure: No API keys in script!
```

---

## Complete Workflow

```
┌─────────────────────────────────────────────────────────────┐
│ Your Backend Server (D:\replitprojects\backend)             │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Sync Service                                         │  │
│  │ - Shopify API → Syncs products to DB                │  │
│  │ - WooCommerce API → Syncs products to DB            │  │
│  │ - Meta Database → Already in DB                     │  │
│  └──────────────────────────────────────────────────────┘  │
│           ↓                                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ /api/products Endpoint                               │  │
│  │ GET /api/products?client_id=X&platform=Y            │  │
│  │ Returns: {success: true, products: [...]}           │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
         ↑
         │ (Training)
         │
┌─────────────────────────────────────────────────────────────┐
│ This Chatbot (D:\replitprojects\jsonchat)                  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ training/train_from_shopify.py                       │  │
│  │ python training/train_from_shopify.py                │  │
│  │         shopify_client                               │  │
│  │         http://your-backend.com                      │  │
│  │                                                      │  │
│  │ 1. Calls your /api/products?platform=shopify        │  │
│  │ 2. Gets [{id:..., name:..., variants:...}]         │  │
│  │ 3. Converts to text and chunks                      │  │
│  │ 4. Creates embeddings                               │  │
│  │ 5. Trains ChromaDB vector store                     │  │
│  │    data/clients/shopify_client/chroma_db/          │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ FastAPI Server (api.py) - RUNNING                    │  │
│  │ http://localhost:5000                                │  │
│  │                                                      │  │
│  │ POST /chat                                           │  │
│  │ Uses trained vector store for product search         │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Summary

✅ **Complete**: Training scripts updated to call your API
✅ **Secure**: No platform API keys in training code
✅ **Flexible**: You control what data to return
✅ **Unified**: Single flow for all platforms
✅ **Documented**: Complete guides provided

### Next Steps for You:
1. Read: `BACKEND_API_IMPLEMENTATION_GUIDE.md`
2. Implement: `/api/products` endpoint on your backend
3. Test: `curl "http://your-backend.com/api/products?client_id=shopify_client&platform=shopify"`
4. Train: `python training/train_from_shopify.py shopify_client http://your-backend.com`
5. Chat: Use `/chat` API at localhost:5000

