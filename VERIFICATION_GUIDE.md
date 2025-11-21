# Complete System Verification Guide

Test each platform step-by-step with API requests and expected responses.

---

## System Flow

```
User Message (Chat API)
    ↓
RAG Router (Classify Intent)
    ↓
  ├─ General Query → RAG Search
  ├─ Ecommerce Search → Product Search
  ├─ Order Status → Order Lookup
  ├─ Order Update → Order Update
  └─ Create Order → Order Creation
```

---

# Platform-Specific Verification

See individual files:
- `VERIFY_SHOPIFY.md` - Shopify sync, search, products, orders
- `VERIFY_WOOCOMMERCE.md` - WooCommerce sync, search, products, orders
- `VERIFY_META.md` - Meta sync, search, products, variants
- `VERIFY_EXCEL.md` - Excel upload, train, search
- `VERIFY_CRAWL.md` - Website crawl and train

---

## Quick Start Testing

### 1. Start FastAPI Server
```bash
python api.py
# Server running at http://localhost:5000
```

### 2. Test Each Platform Using Individual Verification Guide
```bash
# Option A: Test Shopify
# Follow VERIFY_SHOPIFY.md step-by-step

# Option B: Test WooCommerce
# Follow VERIFY_WOOCOMMERCE.md step-by-step

# Option C: Test Meta
# Follow VERIFY_META.md step-by-step

# Option D: Test Custom/Excel
# Follow VERIFY_EXCEL.md step-by-step
```

---
