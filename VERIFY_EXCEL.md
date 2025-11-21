# Custom/Excel Platform Verification

Complete step-by-step testing with API requests and responses.

---

## Step 1: Configuration

**File:** `data/client_configs.json`

```json
{
  "custom_client": {
    "client_id": "custom_client",
    "platform_type": "general",
    "ecommerce_config": {},
    "ai_settings": {
      "model": "openai"
    }
  }
}
```

**Verify:** Configuration created

---

## Step 2: Prepare Excel File

**Location:** `./data/clients/custom_client/products.xlsx`

**Format (Shopify-style CSV):**
```
Product Title,Product Type,Product Vendor,Product Description,Variant SKU,Variant Title,Variant Price,Variant Inventory Qty
Batman T-Shirt,Apparel,Marvel,Classic Batman design,BAT-001-S,Small,29.99,50
Batman T-Shirt,Apparel,Marvel,Classic Batman design,BAT-001-M,Medium,29.99,75
Batman T-Shirt,Apparel,Marvel,Classic Batman design,BAT-001-L,Large,29.99,100
Batman Hoodie,Apparel,Marvel,Warm Batman hoodie,BAT-HOO-S,Small,49.99,30
Batman Hoodie,Apparel,Marvel,Warm Batman hoodie,BAT-HOO-M,Medium,49.99,50
Superman Cap,Apparel,DC,Classic Superman cap,SUP-CAP-O,One Size,19.99,200
```

**Verify:** Excel file created and placed correctly

---

## Step 3: Train from Excel

**Command:**
```bash
python train_from_excel.py custom_client
```

**Expected Output:**
```
======================================================================
Training AI for custom_client from Excel
======================================================================

[1/4] Parsing Excel...
  ✓ Products: 3
  ✓ Company info fields: 0
  ✓ FAQs: 0
  ✓ Total product variants: 6
  ✓ Saved JSON: ./data/clients/custom_client/excel_data.json

[2/4] Converting to text for embedding...
  ✓ Generated 25000 characters of text

[3/4] Splitting into chunks...
  ✓ Created 25 chunks

[4/4] Creating vector database...
  ✓ Using OpenAI embeddings
  ✓ Vector store created: ./data/clients/custom_client/chroma_db
  ✓ Stored 25 chunks in ChromaDB

======================================================================
✅ Training complete!
======================================================================

Summary:
  • Products: 3
  • Product Variants: 6
  • Chunks: 25
  • Vector Store: ./data/clients/custom_client/chroma_db
  • Model: openai
```

**Verify:** ChromaDB folder created at `./data/clients/custom_client/chroma_db`

---

## Step 4: Search Products (RAG Query)

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "customer_001",
    "message": "Do you have Batman clothing?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Yes! We have Batman clothing items available:\n\n1. Batman T-Shirt - $29.99\n   Available in Small, Medium, Large\n\n2. Batman Hoodie - $49.99\n   Available in Small, Medium\n\nWould you like to know more about either of these?",
  "products": [
    {
      "title": "Batman T-Shirt",
      "price": "$29.99",
      "description": "Classic Batman design"
    },
    {
      "title": "Batman Hoodie",
      "price": "$49.99",
      "description": "Warm Batman hoodie"
    }
  ]
}
```

**Verify:** RAG search returns relevant products

---

## Step 5: Get Product Variants

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "customer_001",
    "message": "What sizes are available for the Batman T-Shirt?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "The Batman T-Shirt is available in the following sizes:\n\n1. Small - SKU: BAT-001-S - Stock: 50 units\n2. Medium - SKU: BAT-001-M - Stock: 75 units\n3. Large - SKU: BAT-001-L - Stock: 100 units\n\nAll sizes are in stock at $29.99 each. Which size would you prefer?",
  "product_variants": [
    {
      "title": "Batman T-Shirt - Small",
      "sku": "BAT-001-S",
      "price": "$29.99",
      "stock": 50
    },
    {
      "title": "Batman T-Shirt - Medium",
      "sku": "BAT-001-M",
      "price": "$29.99",
      "stock": 75
    },
    {
      "title": "Batman T-Shirt - Large",
      "sku": "BAT-001-L",
      "price": "$29.99",
      "stock": 100
    }
  ]
}
```

**Verify:** Product variants returned correctly

---

## Step 6: Select Multiple Products

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "customer_001",
    "message": "I want 2 Batman T-Shirts in medium, 1 Batman Hoodie in large, and 1 Superman cap"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Perfect! You've selected:\n\n1. Batman T-Shirt - Medium (qty: 2) - $59.98\n2. Batman Hoodie - Large (qty: 1) - $49.99\n3. Superman Cap - One Size (qty: 1) - $19.99\n\nTotal: $129.96\n\nReady to proceed with order?",
  "selected_products": [
    {
      "title": "Batman T-Shirt - Medium",
      "sku": "BAT-001-M",
      "quantity": 2,
      "price_each": "$29.99",
      "subtotal": "$59.98"
    },
    {
      "title": "Batman Hoodie - Large",
      "sku": "BAT-HOO-L",
      "quantity": 1,
      "price_each": "$49.99",
      "subtotal": "$49.99"
    },
    {
      "title": "Superman Cap - One Size",
      "sku": "SUP-CAP-O",
      "quantity": 1,
      "price_each": "$19.99",
      "subtotal": "$19.99"
    }
  ],
  "total": "$129.96"
}
```

**Verify:** Multiple items tracked with variants and total

---

## Step 7: Create Order

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "customer_001",
    "message": "Create my order. Customer: Alice Johnson, Email: alice@example.com, Phone: +1234567890, Ship to 999 Super St, Metropolis, MX 90210"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "✅ Order created successfully!\n\nOrder ID: CUSTOM-2024-001\nOrder Date: 2024-11-21\n\nItems:\n1. Batman T-Shirt - Medium (qty: 2) - $59.98\n2. Batman Hoodie - Large (qty: 1) - $49.99\n3. Superman Cap - One Size (qty: 1) - $19.99\n\nTotal: $129.96\n\nYour order has been recorded. We'll process it soon!",
  "order": {
    "order_id": "CUSTOM-2024-001",
    "total": "$129.96",
    "items": 4,
    "status": "pending"
  }
}
```

**Verify:** Order created successfully

---

## Step 8: Check Order Status

**Request:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "custom_client",
    "user_id": "customer_001",
    "message": "What is the status of my order CUSTOM-2024-001?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "message": "Your order CUSTOM-2024-001 status:\n\nOrder Date: 2024-11-21\nStatus: Pending Processing\nTotal: $129.96\n\nItems:\n1. Batman T-Shirt - Medium (qty: 2) - $59.98\n2. Batman Hoodie - Large (qty: 1) - $49.99\n3. Superman Cap (qty: 1) - $19.99\n\nYour order is in our queue and will be processed soon!",
  "order_status": {
    "order_id": "CUSTOM-2024-001",
    "status": "pending",
    "date": "2024-11-21"
  }
}
```

**Verify:** Order status retrieved from memory

---

## Verification Checklist

- [ ] Configuration created in `client_configs.json`
- [ ] Excel file placed at `./data/clients/custom_client/products.xlsx`
- [ ] Training completed (ChromaDB folder created)
- [ ] Product search works (Step 4)
- [ ] Product variants retrieved (Step 5)
- [ ] Multiple product selection works (Step 6)
- [ ] Multi-item order creation works (Step 7)
- [ ] Order status lookup works (Step 8)

---

## File Structure

```
./data/clients/custom_client/
├── products.xlsx              # Input Excel file
├── excel_data.json           # Parsed data (auto-generated)
└── chroma_db/               # Vector store (auto-generated)
    ├── index/
    ├── data.json
    └── ...
```

---

## Updating Products

To update products, simply:

1. **Modify Excel file:** Edit `./data/clients/custom_client/products.xlsx`
2. **Retrain:** `python train_from_excel.py custom_client`
3. **Test:** Run search queries again

---
