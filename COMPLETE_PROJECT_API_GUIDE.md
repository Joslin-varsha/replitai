# Complete Project API Guide

**All platforms, all operations, all JSON requests/responses in one document.**

---

## Table of Contents

1. [Setup Requirements](#setup-requirements)
2. [Platform Selection](#platform-selection)
3. [SHOPIFY PLATFORM](#shopify-platform)
4. [WOOCOMMERCE PLATFORM](#woocommerce-platform)
5. [META COMMERCE PLATFORM](#meta-commerce-platform)
6. [CUSTOM EXCEL PLATFORM](#custom-excel-platform)
7. [Core Operations (All Platforms)](#core-operations-all-platforms)
8. [Error Responses](#error-responses)

---

# SETUP REQUIREMENTS

## 1. Server Requirements

**Start FastAPI Server:**
```bash
python api.py
```

**Expected Output:**
```
Uvicorn running on http://127.0.0.1:5000
INFO:     Waiting for application startup.
```

---

## 2. Environment Variables

```bash
# Required - Pick one LLM provider
export OPENAI_API_KEY=sk-...
# or
export GEMINI_API_KEY=AI...

# Optional - for Meta platform
export META_DB_HOST=localhost
export META_DB_PORT=8001
```

---

## 3. Project Structure

```
root/
├── api.py                          # FastAPI server
├── chat_controller.py              # RAG router
├── conversation_memory.py          # Memory system
├── ecommerce_adapter.py            # Platform router
├── meta_ecommerce_adapter.py       # Meta database adapter
├── data/
│   ├── clients.json                # Client registry
│   ├── client_configs.json         # Client configurations
│   ├── conversations.db            # SQLite conversation store
│   └── clients/
│       ├── {client_id}/
│       │   └── chroma_db/          # Vector store
│       ├── shopify_client/chroma_db/
│       ├── woo_client/chroma_db/
│       ├── meta_client/chroma_db/
│       └── excel_client/chroma_db/
├── meta_commerce/
│   ├── meta.php                    # Meta database backend
│   └── schema.sql                  # Meta database schema
├── training/
│   ├── train_from_shopify.py
│   ├── train_from_woocommerce.py
│   ├── train_from_meta.py
│   └── train_from_excel.py
└── docs/
    └── COMPLETE_PROJECT_API_GUIDE.md  # This file
```

---

# PLATFORM SELECTION

## Client Configuration

**File: `data/client_configs.json`**

```json
{
  "shopify_client": {
    "client_id": "shopify_client",
    "platform_type": "shopify",
    "ecommerce_config": {
      "store_name": "myshop",
      "api_key": "your_api_key"
    },
    "ai_settings": {
      "model": "openai"
    }
  },
  "woo_client": {
    "client_id": "woo_client",
    "platform_type": "woocommerce",
    "ecommerce_config": {
      "api_url": "https://mystore.com/wp-json/wc/v3",
      "consumer_key": "your_key",
      "consumer_secret": "your_secret"
    },
    "ai_settings": {
      "model": "gemini"
    }
  },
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
  },
  "excel_client": {
    "client_id": "excel_client",
    "platform_type": "general",
    "ecommerce_config": {
      "type": "excel",
      "file_path": "data/clients/excel_client/products.xlsx"
    },
    "ai_settings": {
      "model": "gemini"
    }
  }
}
```

---

---

# SHOPIFY PLATFORM

## Step 1: Train Shopify Data

**Command:**
```bash
python training/train_from_shopify.py shopify_client myshop your_api_key
```

**Expected Output:**
```
Training started...
Fetching products from Shopify...
Downloaded 150 products
Creating vector embeddings...
Training complete. Store location: data/clients/shopify_client/chroma_db
```

---

## Step 2: Product Search

**Endpoint:** `POST http://localhost:5000/chat`

**Use Case:** Customer searches for products

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Do you have red dresses?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "shopify",
  "message": "Yes! We have beautiful red dresses available. Here are our top choices:\n\n1. Classic Red Dress - $49.99\n2. Elegant Red Gown - $99.99\n3. Casual Red Sundress - $39.99\n\nWhich one interests you?",
  "products": [
    {
      "id": "123456",
      "title": "Classic Red Dress",
      "price": "$49.99",
      "description": "Beautiful classic red dress perfect for any occasion",
      "status": "active"
    },
    {
      "id": "123457",
      "title": "Elegant Red Gown",
      "price": "$99.99",
      "description": "Formal elegant red gown",
      "status": "active"
    },
    {
      "id": "123458",
      "title": "Casual Red Sundress",
      "price": "$39.99",
      "description": "Casual red sundress for summer",
      "status": "active"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_client",
    "user_id": "customer_123",
    "message": "Do you have red dresses?"
  }'
```

---

## Step 3: Get Product Details (With Variants)

**Endpoint:** `POST http://localhost:5000/chat`

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What sizes and colors available for the Classic Red Dress?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "shopify",
  "message": "Classic Red Dress is available in the following options:\n\nSizes: XS, S, M, L, XL, XXL\nColors: Red\n\nSize guide:\nXS: Bust 32\", Waist 24\"\nS: Bust 34\", Waist 26\"\nM: Bust 36\", Waist 28\"\nL: Bust 38\", Waist 30\"\nXL: Bust 40\", Waist 32\"\nXXL: Bust 42\", Waist 34\"\n\nAll sizes are in stock.",
  "products": [
    {
      "id": "123456",
      "title": "Classic Red Dress - XS",
      "variant": "XS",
      "price": "$49.99",
      "status": "in_stock"
    },
    {
      "id": "123456",
      "title": "Classic Red Dress - S",
      "variant": "S",
      "price": "$49.99",
      "status": "in_stock"
    },
    {
      "id": "123456",
      "title": "Classic Red Dress - M",
      "variant": "M",
      "price": "$49.99",
      "status": "in_stock"
    }
  ]
}
```

---

## Step 4: Select Products

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "I want 1 Classic Red Dress in Medium and 2 Casual Red Sundresses in Large"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "shopify",
  "message": "Perfect! You've selected:\n\n1. Classic Red Dress (qty: 1, size: Medium) - $49.99\n2. Casual Red Sundress (qty: 2, size: Large) - $79.98\n\nSubtotal: $129.97\n\nReady to checkout?",
  "selected_products": [
    {
      "id": "123456",
      "title": "Classic Red Dress",
      "quantity": 1,
      "variant": "Medium",
      "price_each": "$49.99",
      "subtotal": "$49.99"
    },
    {
      "id": "123458",
      "title": "Casual Red Sundress",
      "quantity": 2,
      "variant": "Large",
      "price_each": "$39.99",
      "subtotal": "$79.98"
    }
  ],
  "total": "$129.97",
  "item_count": 3
}
```

---

## Step 5: Create Order

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Create order. Name: Jane Smith, Email: jane@example.com, Phone: +1-555-0123, Address: 456 Oak Street, City: Los Angeles, State: CA, Zip: 90001, Country: USA"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "shopify",
  "message": "✅ Order successfully created in Shopify!\n\nOrder ID: 4567890123\nOrder Number: #SHP-2024-001\n\nItems:\n1. Classic Red Dress (qty: 1, Medium) - $49.99\n2. Casual Red Sundress (qty: 2, Large) - $79.98\n\nSubtotal: $129.97\nShipping: $10.00\nTax: $11.70\nTotal: $151.67\n\nCustomer: Jane Smith\nEmail: jane@example.com\nShipping Address: 456 Oak Street, Los Angeles, CA 90001, USA\n\nOrder has been sent to Shopify. You'll receive a confirmation email.",
  "order": {
    "order_id": "4567890123",
    "order_number": "#SHP-2024-001",
    "platform": "shopify",
    "customer_name": "Jane Smith",
    "customer_email": "jane@example.com",
    "customer_phone": "+1-555-0123",
    "shipping_address": "456 Oak Street, Los Angeles, CA 90001, USA",
    "items": [
      {
        "product_id": "123456",
        "product_title": "Classic Red Dress",
        "quantity": 1,
        "variant": "Medium",
        "price_each": "$49.99",
        "subtotal": "$49.99"
      },
      {
        "product_id": "123458",
        "product_title": "Casual Red Sundress",
        "quantity": 2,
        "variant": "Large",
        "price_each": "$39.99",
        "subtotal": "$79.98"
      }
    ],
    "subtotal": "$129.97",
    "shipping": "$10.00",
    "tax": "$11.70",
    "total": "$151.67",
    "status": "pending",
    "created_at": "2024-11-21T16:30:00Z"
  }
}
```

---

## Step 6: Check Order Status

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What is the status of my order 4567890123?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "shopify",
  "message": "Your order #SHP-2024-001 status:\n\nOrder ID: 4567890123\nStatus: Processing\nCreated: 2024-11-21 16:30:00\nTotal: $151.67\n\nYour order is being picked and packed. It will ship within 24 hours.",
  "order_status": {
    "order_id": "4567890123",
    "order_number": "#SHP-2024-001",
    "status": "processing",
    "status_detail": "Picking and packing",
    "created_at": "2024-11-21T16:30:00Z",
    "total": "$151.67"
  }
}
```

---

## Step 7: Check Tracking (Optional)

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Can you track my order 4567890123?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "order_tracking",
  "platform": "shopify",
  "message": "Order #SHP-2024-001 tracking information:\n\nCarrier: UPS\nTracking Number: 1Z999AA10123456784\nStatus: In Transit\nEstimated Delivery: 2024-11-25\n\nTrack your package: https://tracking.ups.com/track?tracknum=1Z999AA10123456784",
  "tracking": {
    "carrier": "UPS",
    "tracking_number": "1Z999AA10123456784",
    "status": "in_transit",
    "estimated_delivery": "2024-11-25",
    "tracking_url": "https://tracking.ups.com/track?tracknum=1Z999AA10123456784"
  }
}
```

---

---

# WOOCOMMERCE PLATFORM

## Step 1: Train WooCommerce Data

**Command:**
```bash
python training/train_from_woocommerce.py woo_client https://mystore.com/wp-json/wc/v3 consumer_key consumer_secret
```

**Expected Output:**
```
Training started...
Fetching products from WooCommerce...
Downloaded 200 products
Creating vector embeddings...
Training complete. Store location: data/clients/woo_client/chroma_db
```

---

## Step 2: Product Search

**Request:**
```json
{
  "client_id": "woo_client",
  "user_id": "customer_456",
  "message": "Do you have running shoes?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "woocommerce",
  "message": "Yes! We have excellent running shoes. Here are some popular options:\n\n1. Pro Runner X1 - $129.99\n2. Ultra Comfort Pro - $99.99\n3. Marathon Elite - $149.99\n4. Speed Runner Lite - $89.99\n\nWhich style interests you?",
  "products": [
    {
      "id": "5678",
      "title": "Pro Runner X1",
      "price": "$129.99",
      "description": "Professional grade running shoe with advanced cushioning",
      "status": "instock"
    },
    {
      "id": "5679",
      "title": "Ultra Comfort Pro",
      "price": "$99.99",
      "description": "Maximum comfort for long distance running",
      "status": "instock"
    },
    {
      "id": "5680",
      "title": "Marathon Elite",
      "price": "$149.99",
      "description": "Elite marathon running shoe",
      "status": "instock"
    },
    {
      "id": "5681",
      "title": "Speed Runner Lite",
      "price": "$89.99",
      "description": "Lightweight running shoe for speed",
      "status": "instock"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "woo_client",
    "user_id": "customer_456",
    "message": "Do you have running shoes?"
  }'
```

---

## Step 3: Select Products

**Request:**
```json
{
  "client_id": "woo_client",
  "user_id": "customer_456",
  "message": "I want 2 Pro Runner X1 in size 10 and 1 Speed Runner Lite in size 9"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "woocommerce",
  "message": "Great choice! You've selected:\n\n1. Pro Runner X1 (qty: 2, size: 10) - $259.98\n2. Speed Runner Lite (qty: 1, size: 9) - $89.99\n\nTotal: $349.97",
  "selected_products": [
    {
      "id": "5678",
      "title": "Pro Runner X1",
      "quantity": 2,
      "variant": "Size 10",
      "price_each": "$129.99",
      "subtotal": "$259.98"
    },
    {
      "id": "5681",
      "title": "Speed Runner Lite",
      "quantity": 1,
      "variant": "Size 9",
      "price_each": "$89.99",
      "subtotal": "$89.99"
    }
  ],
  "total": "$349.97",
  "item_count": 3
}
```

---

## Step 4: Create Order

**Request:**
```json
{
  "client_id": "woo_client",
  "user_id": "customer_456",
  "message": "Create order. Name: Mike Johnson, Email: mike@example.com, Phone: +1-555-0456, Address: 789 Maple Ave, City: Chicago, State: IL, Zip: 60601, Country: USA"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "woocommerce",
  "message": "✅ Order successfully created in WooCommerce!\n\nOrder ID: 9876543210\nOrder Number: #WOO-2024-001\n\nItems:\n1. Pro Runner X1 (qty: 2, size 10) - $259.98\n2. Speed Runner Lite (qty: 1, size 9) - $89.99\n\nSubtotal: $349.97\nShipping: $8.99\nTax: $29.35\nTotal: $388.31\n\nCustomer: Mike Johnson\nEmail: mike@example.com\nShipping: 789 Maple Ave, Chicago, IL 60601, USA\n\nOrder confirmed!",
  "order": {
    "order_id": "9876543210",
    "order_number": "#WOO-2024-001",
    "platform": "woocommerce",
    "customer_name": "Mike Johnson",
    "customer_email": "mike@example.com",
    "total": "$388.31",
    "status": "pending",
    "items": [
      {
        "product_id": "5678",
        "product_title": "Pro Runner X1",
        "quantity": 2,
        "variant": "Size 10",
        "subtotal": "$259.98"
      },
      {
        "product_id": "5681",
        "product_title": "Speed Runner Lite",
        "quantity": 1,
        "variant": "Size 9",
        "subtotal": "$89.99"
      }
    ]
  }
}
```

---

## Step 5: Check Order Status

**Request:**
```json
{
  "client_id": "woo_client",
  "user_id": "customer_456",
  "message": "What is the status of order 9876543210?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "woocommerce",
  "message": "Your order #WOO-2024-001 is Processing!\n\nOrder ID: 9876543210\nStatus: On-hold (awaiting payment confirmation)\nCreated: 2024-11-21\nTotal: $388.31\n\nYour payment is being verified. Order will process within 2-4 hours.",
  "order_status": {
    "order_id": "9876543210",
    "order_number": "#WOO-2024-001",
    "status": "on-hold",
    "status_detail": "Awaiting payment confirmation",
    "created_at": "2024-11-21T17:00:00Z",
    "total": "$388.31"
  }
}
```

---

---

# META COMMERCE PLATFORM

## Step 1: Sync Meta Database

**Endpoint:** `GET http://localhost:8001/meta.php`

**Request:**
```bash
curl "http://localhost:8001/meta.php?action=sync"
```

**Response:**
```json
{
  "success": true,
  "message": "Sync completed",
  "products_synced": 175,
  "variants_synced": 520,
  "timestamp": "2024-11-21T10:30:00Z"
}
```

---

## Step 2: Train Meta Data

**Command:**
```bash
python training/train_from_meta.py meta_client
```

**Expected Output:**
```
Training started...
Reading products from Meta database...
Downloaded 175 products with 520 variants
Creating vector embeddings...
Training complete. Store location: data/clients/meta_client/chroma_db
```

---

## Step 3: Product Search

**Request:**
```json
{
  "client_id": "meta_client",
  "user_id": "customer_789",
  "message": "Do you have electronics?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "Yes! We have a wide range of electronics:\n\n1. Wireless Headphones Pro - $79.99\n2. USB-C Cable 2-pack - $12.99\n3. Phone Case Premium - $24.99\n4. Power Bank 20000mAh - $39.99\n5. Screen Protector 3-pack - $9.99\n\nWhich one would you like?",
  "products": [
    {
      "id": "10001",
      "title": "Wireless Headphones Pro",
      "price": "$79.99",
      "description": "High quality wireless headphones with noise cancellation",
      "status": "active"
    },
    {
      "id": "10002",
      "title": "USB-C Cable 2-pack",
      "price": "$12.99",
      "description": "Durable USB-C charging cables",
      "status": "active"
    },
    {
      "id": "10003",
      "title": "Phone Case Premium",
      "price": "$24.99",
      "description": "Premium protective phone case",
      "status": "active"
    },
    {
      "id": "10004",
      "title": "Power Bank 20000mAh",
      "price": "$39.99",
      "description": "Fast charging power bank",
      "status": "active"
    },
    {
      "id": "10005",
      "title": "Screen Protector 3-pack",
      "price": "$9.99",
      "description": "Tempered glass screen protectors",
      "status": "active"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_client",
    "user_id": "customer_789",
    "message": "Do you have electronics?"
  }'
```

---

## Step 4: Get Product Details

**Endpoint:** `GET http://localhost:8001/meta.php`

**Request:**
```bash
curl "http://localhost:8001/meta.php?action=product&id=10001"
```

**Response:**
```json
{
  "success": true,
  "product": {
    "id": "10001",
    "name": "Wireless Headphones Pro",
    "price": "79.99",
    "description": "High quality wireless headphones with noise cancellation",
    "status": "active"
  },
  "variants": [
    {
      "id": "50001",
      "sku": "wh-pro-black",
      "variant_type": "Color",
      "variant_value": "Black",
      "price": "79.99",
      "quantity_in_stock": 100
    },
    {
      "id": "50002",
      "sku": "wh-pro-silver",
      "variant_type": "Color",
      "variant_value": "Silver",
      "price": "79.99",
      "quantity_in_stock": 80
    },
    {
      "id": "50003",
      "sku": "wh-pro-blue",
      "variant_type": "Color",
      "variant_value": "Blue",
      "price": "79.99",
      "quantity_in_stock": 60
    }
  ],
  "variants_count": 3
}
```

---

## Step 5: Select Products

**Request:**
```json
{
  "client_id": "meta_client",
  "user_id": "customer_789",
  "message": "I want 1 Wireless Headphones Pro in Black and 2 Power Banks in black"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "meta",
  "message": "Perfect selection! You've chosen:\n\n1. Wireless Headphones Pro (qty: 1, Black) - $79.99\n2. Power Bank 20000mAh (qty: 2, Black) - $79.98\n\nTotal: $159.97",
  "selected_products": [
    {
      "id": "10001",
      "title": "Wireless Headphones Pro",
      "quantity": 1,
      "variant": "Black",
      "price_each": "$79.99",
      "subtotal": "$79.99"
    },
    {
      "id": "10004",
      "title": "Power Bank 20000mAh",
      "quantity": 2,
      "variant": "Black",
      "price_each": "$39.99",
      "subtotal": "$79.98"
    }
  ],
  "total": "$159.97",
  "item_count": 3
}
```

---

## Step 6: Create Order

**Request:**
```json
{
  "client_id": "meta_client",
  "user_id": "customer_789",
  "message": "Create order. Name: Sarah Williams, Email: sarah@example.com, Phone: +1-555-0789, Address: 321 Pine Street, City: Houston, State: TX, Zip: 77001, Country: USA"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "meta",
  "message": "✅ Order successfully created in Meta Commerce!\n\nOrder ID: 55555\nOrder Number: #META-2024-001\n\nItems:\n1. Wireless Headphones Pro (qty: 1, Black) - $79.99\n2. Power Bank 20000mAh (qty: 2, Black) - $79.98\n\nSubtotal: $159.97\nShipping: $7.99\nTax: $13.44\nTotal: $181.40\n\nCustomer: Sarah Williams\nEmail: sarah@example.com\nShipping: 321 Pine Street, Houston, TX 77001, USA\n\nOrder confirmed and processing!",
  "order": {
    "order_id": "55555",
    "order_number": "#META-2024-001",
    "customer_name": "Sarah Williams",
    "customer_email": "sarah@example.com",
    "customer_phone": "+1-555-0789",
    "shipping_address": "321 Pine Street, Houston, TX 77001, USA",
    "items": [
      {
        "product_id": "10001",
        "product_title": "Wireless Headphones Pro",
        "quantity": 1,
        "variant": "Black",
        "price_each": "$79.99",
        "subtotal": "$79.99"
      },
      {
        "product_id": "10004",
        "product_title": "Power Bank 20000mAh",
        "quantity": 2,
        "variant": "Black",
        "price_each": "$39.99",
        "subtotal": "$79.98"
      }
    ],
    "subtotal": "$159.97",
    "shipping": "$7.99",
    "tax": "$13.44",
    "total": "$181.40",
    "status": "pending",
    "created_at": "2024-11-21T18:00:00Z"
  }
}
```

---

## Step 7: Check Order Status

**Request:**
```json
{
  "client_id": "meta_client",
  "user_id": "customer_789",
  "message": "What is the status of order 55555?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "Your order #META-2024-001 status:\n\nOrder ID: 55555\nStatus: Processing\nCreated: 2024-11-21\nTotal: $181.40\n\nYour order is being prepared for shipment.",
  "order_status": {
    "order_id": "55555",
    "order_number": "#META-2024-001",
    "status": "processing",
    "created_at": "2024-11-21T18:00:00Z",
    "total": "$181.40"
  }
}
```

---

---

# CUSTOM EXCEL PLATFORM

## Step 1: Upload Excel File

**File Location:** `data/clients/excel_client/products.xlsx`

**Excel Format:**
```
| Product ID | Product Name | Description | Price | SKU | Quantity |
|------------|--------------|-------------|-------|-----|----------|
| 1 | Batman T-Shirt | Classic design | 29.99 | bat-tsh-1 | 100 |
| 2 | Superman T-Shirt | Superman design | 29.99 | sup-tsh-1 | 80 |
| 3 | Wonder Woman Shirt | WW design | 34.99 | ww-tsh-1 | 60 |
| 4 | Batman Hoodie | Warm hoodie | 49.99 | bat-hd-1 | 50 |
| 5 | Superman Hoodie | Warm hoodie | 49.99 | sup-hd-1 | 40 |
```

---

## Step 2: Train Excel Data

**Command:**
```bash
python training/train_from_excel.py excel_client
```

**Expected Output:**
```
Training started...
Reading products from Excel file...
Found 5 products
Creating vector embeddings...
Training complete. Store location: data/clients/excel_client/chroma_db
```

---

## Step 3: Product Search

**Request:**
```json
{
  "client_id": "excel_client",
  "user_id": "customer_999",
  "message": "Do you have Superman merchandise?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "general",
  "message": "Yes! We have Superman merchandise available:\n\n1. Superman T-Shirt - $29.99\n2. Superman Hoodie - $49.99\n\nWould you like to buy?",
  "products": [
    {
      "id": "2",
      "title": "Superman T-Shirt",
      "price": "$29.99",
      "description": "Superman design T-shirt",
      "status": "in_stock"
    },
    {
      "id": "5",
      "title": "Superman Hoodie",
      "price": "$49.99",
      "description": "Warm Superman hoodie",
      "status": "in_stock"
    }
  ]
}
```

**cURL:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "excel_client",
    "user_id": "customer_999",
    "message": "Do you have Superman merchandise?"
  }'
```

---

## Step 4: Select Products

**Request:**
```json
{
  "client_id": "excel_client",
  "user_id": "customer_999",
  "message": "I want 1 Superman T-Shirt and 1 Superman Hoodie"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "general",
  "message": "Excellent choices! You've selected:\n\n1. Superman T-Shirt (qty: 1) - $29.99\n2. Superman Hoodie (qty: 1) - $49.99\n\nTotal: $79.98",
  "selected_products": [
    {
      "id": "2",
      "title": "Superman T-Shirt",
      "quantity": 1,
      "price_each": "$29.99",
      "subtotal": "$29.99"
    },
    {
      "id": "5",
      "title": "Superman Hoodie",
      "quantity": 1,
      "price_each": "$49.99",
      "subtotal": "$49.99"
    }
  ],
  "total": "$79.98",
  "item_count": 2
}
```

---

## Step 5: Create Order

**Request:**
```json
{
  "client_id": "excel_client",
  "user_id": "customer_999",
  "message": "Create order. Name: Robert Brown, Email: robert@example.com, Phone: +1-555-0999, Address: 654 Birch Road, City: Phoenix, State: AZ, Zip: 85001, Country: USA"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "general",
  "message": "✅ Order successfully created!\n\nOrder ID: 333\nOrder Number: #EXC-2024-001\n\nItems:\n1. Superman T-Shirt (qty: 1) - $29.99\n2. Superman Hoodie (qty: 1) - $49.99\n\nSubtotal: $79.98\nShipping: $5.99\nTax: $6.80\nTotal: $92.77\n\nCustomer: Robert Brown\nEmail: robert@example.com\nShipping: 654 Birch Road, Phoenix, AZ 85001, USA\n\nOrder confirmed!",
  "order": {
    "order_id": "333",
    "order_number": "#EXC-2024-001",
    "customer_name": "Robert Brown",
    "customer_email": "robert@example.com",
    "customer_phone": "+1-555-0999",
    "shipping_address": "654 Birch Road, Phoenix, AZ 85001, USA",
    "items": [
      {
        "product_id": "2",
        "product_title": "Superman T-Shirt",
        "quantity": 1,
        "price_each": "$29.99",
        "subtotal": "$29.99"
      },
      {
        "product_id": "5",
        "product_title": "Superman Hoodie",
        "quantity": 1,
        "price_each": "$49.99",
        "subtotal": "$49.99"
      }
    ],
    "subtotal": "$79.98",
    "shipping": "$5.99",
    "tax": "$6.80",
    "total": "$92.77",
    "status": "pending",
    "created_at": "2024-11-21T19:00:00Z"
  }
}
```

---

## Step 6: Check Order Status

**Request:**
```json
{
  "client_id": "excel_client",
  "user_id": "customer_999",
  "message": "What is the status of order 333?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "general",
  "message": "Your order #EXC-2024-001 status:\n\nOrder ID: 333\nStatus: Pending\nCreated: 2024-11-21\nTotal: $92.77\n\nYour order is awaiting confirmation.",
  "order_status": {
    "order_id": "333",
    "order_number": "#EXC-2024-001",
    "status": "pending",
    "created_at": "2024-11-21T19:00:00Z",
    "total": "$92.77"
  }
}
```

---

---

# CORE OPERATIONS (ALL PLATFORMS)

## Operation Summary

All platforms support these core operations:

| Operation | Endpoint | HTTP Method |
|-----------|----------|-------------|
| Product Search | `/chat` | POST |
| Select Products | `/chat` | POST |
| Create Order | `/chat` | POST |
| Order Status | `/chat` | POST |
| Tracking | `/chat` | POST |

---

## Standard Request Format

**For all `/chat` requests:**

```json
{
  "client_id": "platform_client",
  "user_id": "unique_customer_id",
  "message": "Customer's natural language query"
}
```

---

## Standard Response Format

**Success Response:**

```json
{
  "success": true,
  "intent": "detected_intent",
  "platform": "platform_name",
  "message": "AI generated response",
  "products": [...],           // if product search
  "selected_products": [...],  // if selection
  "order": {...},              // if order created
  "order_status": {...},       // if status check
  "tracking": {...}            // if tracking
}
```

---

## Platform Comparison

| Feature | Shopify | WooCommerce | Meta | Excel |
|---------|---------|-------------|------|-------|
| Product Search | ✓ | ✓ | ✓ | ✓ |
| Variants | ✓ | ✓ | ✓ | ✗ |
| Order Creation | ✓ | ✓ | ✓ | ✓ |
| Order Status | ✓ | ✓ | ✓ | ✓ |
| Tracking | ✓ | ✗ | ✗ | ✗ |
| Real-time Sync | ✓ | ✓ | ✗* | ✗ |

*Meta requires manual sync via `/meta.php?action=sync`

---

---

# ERROR RESPONSES

## Error 1: Invalid Client ID

**Request:**
```json
{
  "client_id": "nonexistent_client",
  "user_id": "customer_123",
  "message": "Do you have products?"
}
```

**Response:**
```json
{
  "success": false,
  "error": "Client configuration not found: nonexistent_client"
}
```

---

## Error 2: Missing Required Field

**Request:**
```json
{
  "client_id": "shopify_client",
  "message": "Do you have products?"
}
```

**Response:**
```json
{
  "success": false,
  "error": "Missing required field: user_id"
}
```

---

## Error 3: Database Connection Error

**Response:**
```json
{
  "success": false,
  "error": "Failed to connect to Meta database",
  "details": "Connection timeout on localhost:8001"
}
```

---

## Error 4: API Key Not Configured

**Response:**
```json
{
  "success": false,
  "error": "API key not configured",
  "details": "Set OPENAI_API_KEY or GEMINI_API_KEY environment variable"
}
```

---

## Error 5: Vector Store Not Found

**Response:**
```json
{
  "success": false,
  "error": "Training data not found for client: shopify_client",
  "details": "Run: python training/train_from_shopify.py shopify_client myshop api_key"
}
```

---

## Error 6: Invalid Order ID

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Check status of order 9999999"
}
```

**Response:**
```json
{
  "success": false,
  "error": "Order not found",
  "order_id": "9999999"
}
```

---

---

# QUICK REFERENCE

## API Endpoints Summary

```
POST http://localhost:5000/chat          - All chat operations
GET  http://localhost:8001/meta.php      - Meta database operations
```

---

## Request Examples by Intent

### Product Search
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Do you have red dresses?"
}
```

### Product Details
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What sizes available for the Classic Red Dress?"
}
```

### Product Selection
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "I want 1 dress in medium and 2 in large"
}
```

### Create Order
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Create order. Name: Jane Smith, Email: jane@example.com, Phone: +1-555-0123, Address: 456 Oak Street, City: Los Angeles, State: CA, Zip: 90001"
}
```

### Order Status
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```

### Order Tracking
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Can you track my order 4567890123?"
}
```

---

## Response Fields Glossary

| Field | Description |
|-------|-------------|
| `success` | Boolean - API call success |
| `intent` | Detected intent: product_search, order_status, product_selection, create_order, order_tracking |
| `platform` | Platform type: shopify, woocommerce, meta, general |
| `message` | AI generated human-readable response |
| `products` | Array of found products |
| `order` | Created order details |
| `order_status` | Order status information |
| `tracking` | Tracking information |
| `error` | Error message if failed |

---

## Testing Checklist

- [ ] Server running: `python api.py`
- [ ] Environment variables set: `OPENAI_API_KEY` or `GEMINI_API_KEY`
- [ ] Client configured in `data/client_configs.json`
- [ ] Data trained: `python training/train_from_*.py`
- [ ] Test with cURL: Product search works
- [ ] Test with cURL: Order status works
- [ ] Test with cURL: Create order works

---
