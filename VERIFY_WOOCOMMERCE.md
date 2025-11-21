# WooCommerce Platform Verification

Complete step-by-step testing with API requests and responses.

---

## Step 1: Configuration

**File:** `data/client_configs.json`

```json
{
  "woocommerce_client": {
    "client_id": "woocommerce_client",
    "platform_type": "woocommerce",
    "ecommerce_config": {
      "api_url": "https://your-store.com",
      "api_key": "ck_...",
      "api_secret": "cs_..."
    },
    "ai_settings": {
      "model": "openai"
    }
  }
}
```

**Verify:** Check file exists and configured correctly

---

## Step 2: Train Products from WooCommerce

**Command:**
```bash
python train_from_woocommerce.py woocommerce_client https://your-store.com ck_... cs_...
```

**Expected Output:**
```
======================================================================
Training AI for woocommerce_client from WooCommerce
======================================================================

[1/4] Fetching WooCommerce products...
  ✓ Found 200 products

[2/4] Converting products to text for embedding...
  ✓ Generated 55000 characters of text

[3/4] Splitting into chunks...
  ✓ Created 55 chunks

[4/4] Creating vector database...
  ✓ Using OpenAI embeddings
  ✓ Vector store created: ./data/clients/woocommerce_client/chroma_db
  ✓ Stored 55 chunks in ChromaDB

======================================================================
✅ Training complete!
======================================================================

Summary:
  • Products: 200
  • Chunks: 55
  • Vector Store: ./data/clients/woocommerce_client/chroma_db
  • Model: openai
```

**Verify:** ChromaDB folder created at `./data/clients/woocommerce_client/chroma_db`

---

## Step 3: Search Products (RAG Query)

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woocommerce_client",
    "user_id": "customer_456",
    "message": "Do you have red running shoes?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Yes! We have several red running shoes:\n\n1. Nike Red Runner Pro - $129.99\n2. Adidas Red Sprint - $99.99\n3. Puma Red Velocity - $89.99\n\nWhich one would you like to learn more about?",
  "products": [
    {
      "id": "123",
      "title": "Nike Red Runner Pro",
      "price": "$129.99",
      "description": "Professional red running shoe"
    }
  ]
}
```

**Verify:** AI returns relevant products from WooCommerce

---

## Step 4: Get Product Details (With Options)

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woocommerce_client",
    "user_id": "customer_456",
    "message": "Tell me more about the Nike Red Runner Pro. What sizes do you have?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "The Nike Red Runner Pro is our bestselling running shoe!\n\nPrice: $129.99\nDescription: Professional red running shoe with advanced cushioning\n\nAvailable Sizes:\n- Size 7\n- Size 8\n- Size 9\n- Size 10\n- Size 11\n- Size 12\n\nWould you like to order one?",
  "product": {
    "id": "123",
    "title": "Nike Red Runner Pro",
    "price": "$129.99",
    "description": "Professional red running shoe with advanced cushioning",
    "options": {
      "size": ["7", "8", "9", "10", "11", "12"]
    }
  }
}
```

**Verify:** Product details with options displayed

---

## Step 5: Select Multiple Products

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woocommerce_client",
    "user_id": "customer_456",
    "message": "I want 2 pairs of Nike Red Runner Pro in size 10, and 1 pair of Adidas Red Sprint in size 9"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Perfect! You've selected:\n\n1. Nike Red Runner Pro (qty: 2, size 10) - $259.98\n2. Adidas Red Sprint (qty: 1, size 9) - $99.99\n\nSubtotal: $359.97\nShipping: $10.00\nTotal: $369.97\n\nReady to checkout?",
  "selected_products": [
    {
      "id": "123",
      "title": "Nike Red Runner Pro",
      "quantity": 2,
      "option_size": "10",
      "price_each": "$129.99",
      "subtotal": "$259.98"
    },
    {
      "id": "124",
      "title": "Adidas Red Sprint",
      "quantity": 1,
      "option_size": "9",
      "price_each": "$99.99",
      "subtotal": "$99.99"
    }
  ],
  "total": "$369.97"
}
```

**Verify:** Multiple items with quantities and options tracked

---

## Step 6: Create Multi-Item Order

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woocommerce_client",
    "user_id": "customer_456",
    "message": "Create my order. Customer: Jane Smith, Email: jane@example.com, Phone: +1987654321, Address: 456 Oak Ave, Los Angeles, CA 90001"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "✅ Order created successfully!\n\nOrder Number: #12345\nOrder ID: 5678\n\nItems:\n1. Nike Red Runner Pro (qty: 2, size 10) - $259.98\n2. Adidas Red Sprint (qty: 1, size 9) - $99.99\n\nSubtotal: $359.97\nShipping: $10.00\nTotal: $369.97\n\nYour order has been created and sent to WooCommerce.",
  "order": {
    "order_id": "5678",
    "order_number": "12345",
    "total": "$369.97",
    "status": "pending",
    "items": 3
  }
}
```

**Verify:** Order created in WooCommerce

---

## Step 7: Check Order Status

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woocommerce_client",
    "user_id": "customer_456",
    "message": "What is the status of order 5678?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Your order #12345 status:\n\nOrder ID: 5678\nStatus: Processing\nDate: 2024-11-21\nTotal: $369.97\n\nItems:\n1. Nike Red Runner Pro (qty: 2) - $259.98\n2. Adidas Red Sprint (qty: 1) - $99.99\n\nYour order is being packed and will ship today!",
  "order_status": {
    "order_id": "5678",
    "order_number": "12345",
    "status": "processing",
    "created_at": "2024-11-21T14:20:00Z"
  }
}
```

**Verify:** Order status retrieved from WooCommerce

---

## Verification Checklist

- [ ] Configuration created in `client_configs.json`
- [ ] Training completed (ChromaDB folder created)
- [ ] Product search works (Step 3)
- [ ] Product details with options displayed (Step 4)
- [ ] Multiple product selection works (Step 5)
- [ ] Multi-item order creation works (Step 6)
- [ ] Order status lookup works (Step 7)

---

## Troubleshooting

**Products not found:**
- Check `OPENAI_API_KEY` is set
- Verify ChromaDB folder exists
- Re-run training command

**Connection issues:**
- Verify WooCommerce REST API is enabled
- Check consumer key and secret are correct
- Test API URL directly: `curl https://your-store.com/wp-json/wc/v3/products`

**Order creation fails:**
- Check all customer fields are complete
- Verify shipping address is valid
- Check product quantities are in stock

---
