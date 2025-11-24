# Sync Integration - Quick Reference

## 🎯 Your Portal → Our API → Training

### Step 1: Set Your Portal API URL

```bash
# In .env or before running api.py:
export PORTAL_API_URL="https://your-portal.com/api/products"
```

---

### Step 2: Your Portal Calls This Endpoint

```bash
curl -X POST "http://python-server:5000/api/sync?client_id=meta_store_1"
```

---

### Step 3: We Call Your API

We automatically call:
```
GET https://your-portal.com/api/products?client_id=meta_store_1
```

---

### Step 4: Your API Responds With Products

Return this format:

```json
{
  "success": true,
  "products": [
    {
      "product_id": "123456",
      "catalogid": "cat_789",
      "name": "Running Shoes",
      "price": 99.99,
      "description": "...",
      "image": "https://...",
      "availability": "in_stock"
    }
  ]
}
```

**REQUIRED FIELDS:**
- `product_id`
- `catalogid`
- `name`
- `price`

---

### Step 5: We Train Automatically

Response back to your portal:

```json
{
  "success": true,
  "client_id": "meta_store_1",
  "products_received": 145,
  "message": "Received 145 products. Training started in background."
}
```

---

## 📋 Complete Flow Diagram

```
Your Portal                     Our Python API               Your Products API
     │                                 │                            │
     │  1. Click "Sync"               │                            │
     │─────────────────────────────── >                            │
     │   POST /api/sync              │                             │
     │                               │   2. We call your API       │
     │                               ├──────────────────────────> │
     │                               │   GET /api/products?       │
     │                               │      client_id=...         │
     │                               │                             │
     │                               │   3. You return products    │
     │                               < ─────────────────────────  │
     │   4. We respond               │      {                      │
     │                               │        products: [...]      │
     │   {"success":true,            │      }                      │
     │    "products_received": 145}  │                             │
     │ < ──────────────────────────  │                             │
     │                               │   5. We train in background │
     │                               ├─ (async, no wait)         │
     │                               │                            │
```

---

## ✅ Checklist

- [ ] Set `PORTAL_API_URL` environment variable
- [ ] Your API accepts `client_id` parameter
- [ ] Your API returns products in our format
- [ ] Each product has `product_id` and `catalogid`
- [ ] Test: Call sync endpoint
- [ ] Verify: Check training completed
- [ ] Done! Products are searchable

---

## 🧪 Test Commands

```bash
# 1. Set your portal API
export PORTAL_API_URL="https://your-api.com/products"

# 2. Restart server
python api.py

# 3. Call sync
curl -X POST "http://localhost:5000/api/sync?client_id=meta_store_1"

# 4. Check training (wait 10-30 seconds)
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"meta_store_1","user_id":"+1-555-0123","message":"What products?"}'
```

---

## 📚 Full Documentation

See: **PORTAL_SYNC_INTEGRATION.md**

---

## 🚀 You're Ready!

1. Provide your portal API URL
2. Ensure your API returns products in our format
3. Call `/api/sync` when user clicks sync
4. Done!

Any questions? Check errors in the response - they guide you to fix issues.
