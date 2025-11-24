# Platform Setup - Defaults

## Quick Reference: What Goes Where

| Platform | Architecture | Credentials | Training | Backend API? |
|----------|--------------|-------------|----------|--------------|
| **Shopify** | DIRECT API | store_url + access_token | Fetches from Shopify | ❌ No |
| **WooCommerce** | DIRECT API | site_url + consumer_key + consumer_secret | Fetches from WooCommerce | ❌ No |
| **Meta** | Via Backend | access_token + catalog_id | Calls `/api/products` | ✅ Yes |

---

## Shopify (Direct API)

### 1. Create Client
```bash
python manage_clients.py add-with-creds shopify_store_1 "My Shopify Store" \
  "https://mystore.myshopify.com" "+1-555-0100" shopify openai \
  '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_YOUR_ACCESS_TOKEN"}'
```

### 2. Train
```bash
python training/train_from_shopify.py shopify_store_1
# Directly fetches from Shopify API ✓
```

### 3. Chat
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"shopify_store_1","user_id":"+1-555-0100","message":"Do you have shirts?"}'
```

---

## WooCommerce (Direct API)

### 1. Create Client
```bash
python manage_clients.py add-with-creds woo_store_1 "My WooCommerce Store" \
  "https://mystore.com" "+1-555-0100" woocommerce openai \
  '{"site_url":"https://mystore.com","consumer_key":"ck_YOUR_KEY","consumer_secret":"cs_YOUR_SECRET"}'
```

### 2. Train
```bash
python training/train_from_woocommerce.py woo_store_1
# Directly fetches from WooCommerce API ✓
```

### 3. Chat
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"woo_store_1","user_id":"+1-555-0100","message":"Do you have shirts?"}'
```

---

## Meta (Via Backend API)

### 1. Create Client
```bash
python manage_clients.py add-with-creds meta_catalog_1 "My Meta Catalog" \
  "https://meta.com" "+1-555-0100" meta openai \
  '{"access_token":"YOUR_META_TOKEN","catalog_id":"YOUR_CATALOG_ID"}'
```

### 2. Backend Handles Meta (Already in code)
In `api.py`, `/api/products` endpoint:
- Receives request: `GET /api/products?client_id=meta_catalog_1&platform=meta`
- Calls Meta API with credentials
- Returns products to training script

### 3. Train
```bash
python training/train_from_meta.py meta_catalog_1 http://localhost:5000
# Calls your backend → backend calls Meta API ✓
```

### 4. Chat
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"meta_catalog_1","user_id":"+1-555-0100","message":"Do you have shirts?"}'
```

---

## Key Points

✅ **DEFAULTS ARE SET:**
1. Shopify/WooCommerce = Training scripts fetch DIRECTLY
2. Meta = Training script calls YOUR /api/products endpoint (backend calls Meta)
3. All three extract product metadata intelligently from each platform's API format

✅ **No Extra Code Needed:**
- Just follow the setup above
- Code already implements the correct architecture
- Same `/chat` endpoint works for all platforms

✅ **Why Different?**
- Shopify/WooCommerce have public REST APIs → can call directly
- Meta requires special handling → backend intermediary keeps secrets safe

