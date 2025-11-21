# Meta Commerce Platform Verification

Complete step-by-step testing with API requests and responses.

---

## Step 1: Setup Meta MySQL Database

**Database Schema:** See `meta_commerce/schema.sql`

**Environment Variables:**
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
export META_ACCESS_TOKEN=your_access_token
export META_CATALOG_ID=your_catalog_id
```

**Verify:** Database created and running

---

## Step 2: Sync Products from Meta API

**Method 1: Via Web Request**
```bash
curl "http://localhost:8001/meta.php?action=sync"
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Sync started successfully",
  "products_synced": 150,
  "variants_synced": 450,
  "timestamp": "2024-11-21T10:30:00Z"
}
```

**Method 2: Via CLI**
```bash
php meta_commerce/meta.php sync
```

**Verify:** Products synced to `meta_product_variants` table

---

## Step 3: Configuration

**File:** `data/client_configs.json`

```json
{
  "meta_client": {
    "client_id": "meta_client",
    "platform_type": "meta",
    "ecommerce_config": {
      "db_host": "localhost",
      "db_port": 8001
    },
    "ai_settings": {
      "model": "openai"
    }
  }
}
```

**Verify:** Configuration created

---

## Step 4: Train Products from Meta (Optional)

**Command:**
```bash
python train_from_meta.py meta_client http://localhost:8001/meta.php
```

**Expected Output:**
```
======================================================================
Training AI for meta_client from Meta Products
======================================================================

[1/4] Fetching Meta products...
  ✓ Found 150 products

[2/4] Fetching product details with variants...
  ... fetched 150/150 products
  ✓ Fetched details for 150 products

[3/4] Converting products to text for embedding...
  ✓ Generated 50000 characters of text

[4/4] Creating vector database...
  ✓ Created 50 chunks

[5/5] Storing in vector database...
  ✓ Using OpenAI embeddings
  ✓ Vector store created: ./data/clients/meta_client/chroma_db
  ✓ Stored 50 chunks in ChromaDB

======================================================================
✅ Training complete!
======================================================================

Summary:
  • Products: 150
  • Chunks: 50
  • Vector Store: ./data/clients/meta_client/chroma_db
  • Model: openai
```

**Verify:** ChromaDB folder created (optional, for RAG search)

---

## Step 5: Search Products via Meta API

**Direct Database Search (via Web API):**
```bash
curl "http://localhost:8001/meta.php?action=search&q=batman&limit=10"
```

**Expected Response:**
```json
{
  "success": true,
  "results": [
    {
      "id": "1",
      "name": "Batman T-Shirt",
      "price": "29.99",
      "description": "Classic Batman design",
      "image_url": "https://...",
      "status": "active",
      "variants_count": 5
    },
    {
      "id": "2",
      "name": "Batman Hoodie",
      "price": "49.99",
      "description": "Warm Batman hoodie",
      "variants_count": 3
    }
  ],
  "total": 2
}
```

**Verify:** Products returned from Meta database

---

## Step 6: Get Product with Variants

**Request:**
```bash
curl "http://localhost:8001/meta.php?action=product&id=1"
```

**Expected Response:**
```json
{
  "success": true,
  "product": {
    "id": "1",
    "name": "Batman T-Shirt",
    "price": "29.99",
    "description": "Classic Batman design",
    "status": "active"
  },
  "variants": [
    {
      "id": "10",
      "sku": "bat-tsh-sm-black",
      "variant_type": "Size",
      "variant_value": "Small",
      "price": "29.99",
      "quantity_in_stock": 50
    },
    {
      "id": "11",
      "sku": "bat-tsh-md-black",
      "variant_type": "Size",
      "variant_value": "Medium",
      "price": "29.99",
      "quantity_in_stock": 75
    },
    {
      "id": "12",
      "sku": "bat-tsh-lg-black",
      "variant_type": "Size",
      "variant_value": "Large",
      "price": "29.99",
      "quantity_in_stock": 100
    }
  ],
  "variants_count": 3
}
```

**Verify:** Product returned with all variants

---

## Step 7: Chat API - Search via RAG

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "customer_789",
    "message": "Do you have Batman shirts in medium?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Yes! We have Batman T-Shirts available in Medium size.\n\nBatman T-Shirt - $29.99\n- Size: Medium\n- Stock: 75 units\n- SKU: bat-tsh-md-black\n\nWould you like to add this to your order?",
  "products": [
    {
      "id": "1",
      "name": "Batman T-Shirt",
      "price": "$29.99",
      "variant": "Medium"
    }
  ]
}
```

**Verify:** RAG search returns relevant Meta products

---

## Step 8: Select Multiple Products with Variants

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "customer_789",
    "message": "I want 2 Batman shirts in medium, 1 hoodie in large, and 3 hats in one size"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Great! You've selected:\n\n1. Batman T-Shirt (qty: 2, size medium) - $59.98\n2. Batman Hoodie (qty: 1, size large) - $49.99\n3. Batman Hat (qty: 3) - $44.97\n\nTotal: $154.94\n\nReady to checkout?",
  "selected_products": [
    {
      "id": "1",
      "name": "Batman T-Shirt",
      "quantity": 2,
      "variant": "Medium",
      "price_each": "$29.99",
      "subtotal": "$59.98"
    },
    {
      "id": "2",
      "name": "Batman Hoodie",
      "quantity": 1,
      "variant": "Large",
      "price_each": "$49.99",
      "subtotal": "$49.99"
    },
    {
      "id": "3",
      "name": "Batman Hat",
      "quantity": 3,
      "price_each": "$14.99",
      "subtotal": "$44.97"
    }
  ],
  "total": "$154.94"
}
```

**Verify:** Multiple products with variants tracked correctly

---

## Step 9: Create Order with Multiple Products

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "customer_789",
    "message": "Create order for: Bob Wilson, bob@example.com, +1555123456, Ship to 789 Pine St, Seattle, WA 98101"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "✅ Order created successfully!\n\nOrder ID: 9999\nOrder Number: #META-2024-9999\n\nItems:\n1. Batman T-Shirt (qty: 2, size medium) - $59.98\n2. Batman Hoodie (qty: 1, size large) - $49.99\n3. Batman Hat (qty: 3) - $44.97\n\nTotal: $154.94\n\nYour order has been created in Meta Commerce system.",
  "order": {
    "order_id": "9999",
    "order_number": "#META-2024-9999",
    "total": "$154.94",
    "items": 6
  }
}
```

**Verify:** Order created with all items and variants

---

## Step 10: Check Order Status

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "customer_789",
    "message": "Status of order 9999"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Order #META-2024-9999 status:\n\nOrder ID: 9999\nStatus: Pending\nDate: 2024-11-21\nTotal: $154.94\n\nItems:\n1. Batman T-Shirt (qty: 2) - $59.98\n2. Batman Hoodie (qty: 1) - $49.99\n3. Batman Hat (qty: 3) - $44.97\n\nYour order is being processed!",
  "order_status": {
    "order_id": "9999",
    "status": "pending"
  }
}
```

**Verify:** Order status retrieved from Meta

---

## Verification Checklist

- [ ] Meta MySQL database setup complete
- [ ] Products synced from Meta API
- [ ] Configuration created in `client_configs.json`
- [ ] Product search via Web API works (Step 5)
- [ ] Product details with variants work (Step 6)
- [ ] Chat API RAG search works (Step 7)
- [ ] Multiple product selection works (Step 8)
- [ ] Multi-item order creation works (Step 9)
- [ ] Order status lookup works (Step 10)

---

## Web API Endpoints Summary

| Action | Endpoint | Response |
|--------|----------|----------|
| Sync | `GET /meta.php?action=sync` | Success message + sync count |
| Search | `GET /meta.php?action=search&q=query&limit=10` | Product list |
| Product | `GET /meta.php?action=product&id=1` | Product + variants |

---
