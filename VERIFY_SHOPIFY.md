# Shopify Platform Verification

Complete step-by-step testing with API requests and responses.

---

## Step 1: Configuration

**File:** `data/client_configs.json`

```json
{
  "shopify_client": {
    "client_id": "shopify_client",
    "platform_type": "shopify",
    "ecommerce_config": {
      "store_name": "your-store",
      "api_key": "shpua_..."
    },
    "ai_settings": {
      "model": "openai"
    }
  }
}
```

**Verify:** Check file exists and configured correctly

---

## Step 2: Train Products from Shopify

**Command:**
```bash
python train_from_shopify.py shopify_client your-store shpua_...
```

**Expected Output:**
```
======================================================================
Training AI for shopify_client from Shopify
======================================================================

[1/4] Fetching Shopify products...
  ✓ Found 150 products

[2/4] Converting products to text for embedding...
  ✓ Generated 45000 characters of text

[3/4] Splitting into chunks...
  ✓ Created 45 chunks

[4/4] Creating vector database...
  ✓ Using OpenAI embeddings
  ✓ Vector store created: ./data/clients/shopify_client/chroma_db
  ✓ Stored 45 chunks in ChromaDB

======================================================================
✅ Training complete!
======================================================================

Summary:
  • Products: 150
  • Chunks: 45
  • Vector Store: ./data/clients/shopify_client/chroma_db
  • Model: openai
```

**Verify:** ChromaDB folder created at `./data/clients/shopify_client/chroma_db`

---

## Step 3: Search Products (RAG Query)

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "Do you have Batman shirts?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "We have several Batman-themed products available! Here are some options:\n\n1. Batman Classic T-Shirt - $29.99\n2. Dark Knight Hoodie - $49.99\n3. Batman Logo Cap - $19.99\n\nWould you like to know more about any of these?",
  "products": [
    {
      "id": "bat-001",
      "title": "Batman Classic T-Shirt",
      "price": "$29.99"
    }
  ]
}
```

**Verify:** AI returns relevant products from Shopify

---

## Step 4: Get Product List (Multiple Products)

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "Show me all available T-shirts and hoodies"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Here are all our T-shirts and hoodies:\n\n1. Batman Classic T-Shirt - $29.99\n2. Superman Blue T-Shirt - $29.99\n3. Dark Knight Hoodie - $49.99\n4. Black Hoodie Premium - $59.99\n\nWhich one interests you?",
  "products": [
    {"id": "bat-001", "title": "Batman Classic T-Shirt", "price": "$29.99"},
    {"id": "sup-001", "title": "Superman Blue T-Shirt", "price": "$29.99"},
    {"id": "dark-001", "title": "Dark Knight Hoodie", "price": "$49.99"},
    {"id": "black-001", "title": "Black Hoodie Premium", "price": "$59.99"}
  ]
}
```

**Verify:** Multiple products returned correctly

---

## Step 5: Select Multiple Products for Order

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "I want the Batman shirt and the dark knight hoodie"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Great! You've selected:\n\n1. Batman Classic T-Shirt - $29.99\n2. Dark Knight Hoodie - $49.99\n\nTotal: $79.98\n\nWould you like to proceed with the order?",
  "selected_products": [
    {"id": "bat-001", "quantity": 1, "price": "$29.99"},
    {"id": "dark-001", "quantity": 1, "price": "$49.99"}
  ],
  "total": "$79.98"
}
```

**Verify:** Multiple selections tracked and total calculated

---

## Step 6: Create Multi-Item Order

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "Create order, my name is John Doe, email: john@example.com, phone: +1234567890, ship to 123 Main St, New York, NY 10001"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "✅ Order created successfully!\n\nOrder ID: 987654321\nOrder Number: #ORD-2024-001\n\nItems:\n1. Batman Classic T-Shirt (qty: 1) - $29.99\n2. Dark Knight Hoodie (qty: 1) - $49.99\n\nTotal: $79.98\n\nYour order has been sent to Shopify and will be processed soon.",
  "order": {
    "order_id": "987654321",
    "order_number": "#ORD-2024-001",
    "total": "$79.98",
    "status": "pending",
    "items": 2
  }
}
```

**Verify:** Order created in Shopify successfully

---

## Step 7: Check Order Status

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "What is the status of my order 987654321?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Your order #ORD-2024-001 status:\n\nOrder ID: 987654321\nStatus: Processing\nCreated: 2024-11-21\nTotal: $79.98\n\nItems:\n1. Batman Classic T-Shirt (qty: 1) - $29.99\n2. Dark Knight Hoodie (qty: 1) - $49.99\n\nYour order is being prepared and will ship soon!",
  "order_status": {
    "order_id": "987654321",
    "status": "processing",
    "created_at": "2024-11-21T10:30:00Z"
  }
}
```

**Verify:** Order status retrieved from Shopify

---

## Verification Checklist

- [ ] Configuration created in `client_configs.json`
- [ ] Training completed (ChromaDB folder created)
- [ ] Product search works (Step 3)
- [ ] Product list displayed (Step 4)
- [ ] Multiple product selection works (Step 5)
- [ ] Multi-item order creation works (Step 6)
- [ ] Order status lookup works (Step 7)

---

## Troubleshooting

**Products not found:**
- Check `OPENAI_API_KEY` is set
- Verify ChromaDB folder exists
- Re-run training: `python train_from_shopify.py shopify_client store api_key`

**Order creation fails:**
- Check Shopify API credentials
- Verify customer info is complete
- Check Shopify store is accessible

**RAG search not working:**
- Check vector store was created
- Verify embedding model (OpenAI/Gemini) is working

---
