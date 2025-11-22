# Meta Platform - Complete API Guide

All APIs, requests, and responses in one document.

---

## Table of Contents

1. [Setup & Configuration](#setup--configuration)
2. [Product Search](#1-product-search)
3. [Order Status Check](#2-order-status-check)
4. [Product Selection](#3-product-selection)
5. [Create Order](#4-create-order)
6. [Get Product Details](#5-get-product-details)
7. [Multiple Product Search](#6-multiple-product-search)
8. [Error Responses](#error-responses)

---

# SETUP & CONFIGURATION

## Before Using APIs

### 1. Sync Meta Database

**Endpoint:** `http://localhost:8001/meta.php`

**Request:**
```bash
curl "http://localhost:8001/meta.php?action=sync"
```

**Response:**
```json
{
  "success": true,
  "message": "Sync started successfully",
  "products_synced": 150,
  "variants_synced": 450,
  "timestamp": "2024-11-21T10:30:00Z"
}
```

---

### 2. Configure Client

**File:** `data/client_configs.json`

**Create/Update:**
```json
{
  "meta_shop": {
    "client_id": "meta_shop",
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

---

### 3. Start FastAPI Server

**Command:**
```bash
python api.py
```

**Expected Output:**
```
Uvicorn running on http://127.0.0.1:5000
Press CTRL+C to quit
```

---

### 4. Set API Keys

```bash
export OPENAI_API_KEY=sk-...
# or
export GEMINI_API_KEY=AI...
```

---

# API CALLS

## 1. PRODUCT SEARCH

**Endpoint:** `POST http://localhost:5000/chat`

### Use Case: User searches for products

**Request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Do you have Batman shirts?"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "Yes! We have Batman shirts available. Here are our options:\n\n1. Batman T-Shirt Classic - $29.99\n2. Batman Dark Knight Hoodie - $49.99\n\nWould you like to select one of these?",
  "products": [
    {
      "id": "1",
      "title": "Batman T-Shirt Classic",
      "price": "$29.99",
      "description": "Classic Batman design T-shirt",
      "status": "active"
    },
    {
      "id": "2",
      "title": "Batman Dark Knight Hoodie",
      "price": "$49.99",
      "description": "Warm Batman hoodie for winter",
      "status": "active"
    }
  ]
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "Do you have Batman shirts?"
  }'
```

---

## 2. ORDER STATUS CHECK

**Endpoint:** `POST http://localhost:5000/chat`

### Use Case: User checks order status

**Request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```

**Response (If Order Exists):**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "Your order #META-2024-001 status:\n\nOrder ID: 9999\nStatus: Processing\nDate: 2024-11-21\nTotal: $79.98\n\nYour order is being prepared and will ship soon!",
  "order_status": {
    "order_id": "9999",
    "order_number": "#META-2024-001",
    "status": "processing",
    "created_at": "2024-11-21T10:30:00Z",
    "total": "$79.98"
  }
}
```

**Response (If No Order):**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "I don't see any existing order in your history. Would you like to create a new order?",
  "order_status": null
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "What is the status of my order?"
  }'
```

---

## 3. PRODUCT SELECTION

**Endpoint:** `POST http://localhost:5000/chat`

### Use Case: User selects multiple products

**Request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "I want 2 Batman shirts in medium and 1 hoodie in large"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "meta",
  "message": "Perfect! You've selected:\n\n1. Batman T-Shirt Classic (qty: 2, size medium) - $59.98\n2. Batman Dark Knight Hoodie (qty: 1, size large) - $49.99\n\nTotal: $109.97\n\nWould you like to proceed with the order?",
  "selected_products": [
    {
      "id": "1",
      "title": "Batman T-Shirt Classic",
      "quantity": 2,
      "variant": "Medium",
      "price_each": "$29.99",
      "subtotal": "$59.98"
    },
    {
      "id": "2",
      "title": "Batman Dark Knight Hoodie",
      "quantity": 1,
      "variant": "Large",
      "price_each": "$49.99",
      "subtotal": "$49.99"
    }
  ],
  "total": "$109.97",
  "item_count": 3
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "I want 2 Batman shirts in medium and 1 hoodie in large"
  }'
```

---

## 4. CREATE ORDER

**Endpoint:** `POST http://localhost:5000/chat`

### Use Case: User creates order with all details

**Request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Create order. Customer name: John Doe, Email: john@example.com, Phone: +1234567890, Address: 123 Main Street, City: New York, State: NY, Zip: 10001, Country: USA"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "meta",
  "message": "✅ Order created successfully!\n\nOrder ID: 9999\nOrder Number: #META-2024-001\n\nItems:\n1. Batman T-Shirt Classic (qty: 2, medium) - $59.98\n2. Batman Dark Knight Hoodie (qty: 1, large) - $49.99\n\nSubtotal: $109.97\nShipping: $10.00\nTax: $9.60\nTotal: $129.57\n\nCustomer: John Doe\nEmail: john@example.com\nPhone: +1234567890\nShipping Address: 123 Main Street, New York, NY 10001, USA\n\nYour order has been created and sent to Meta Commerce system. You will receive a confirmation email shortly.",
  "order": {
    "order_id": "9999",
    "order_number": "#META-2024-001",
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "customer_phone": "+1234567890",
    "shipping_address": "123 Main Street, New York, NY 10001, USA",
    "items": [
      {
        "product_id": "1",
        "product_title": "Batman T-Shirt Classic",
        "quantity": 2,
        "variant": "Medium",
        "price_each": "$29.99",
        "subtotal": "$59.98"
      },
      {
        "product_id": "2",
        "product_title": "Batman Dark Knight Hoodie",
        "quantity": 1,
        "variant": "Large",
        "price_each": "$49.99",
        "subtotal": "$49.99"
      }
    ],
    "subtotal": "$109.97",
    "shipping": "$10.00",
    "tax": "$9.60",
    "total": "$129.57",
    "status": "pending",
    "created_at": "2024-11-21T15:45:00Z"
  }
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "Create order. Customer name: John Doe, Email: john@example.com, Phone: +1234567890, Address: 123 Main Street, City: New York, State: NY, Zip: 10001, Country: USA"
  }'
```

---

## 5. GET PRODUCT DETAILS

**Endpoint:** `GET http://localhost:8001/meta.php`

### Use Case: Get specific product with all variants

**Request:**
```bash
curl "http://localhost:8001/meta.php?action=product&id=1"
```

**Response:**
```json
{
  "success": true,
  "product": {
    "id": "1",
    "name": "Batman T-Shirt Classic",
    "price": "29.99",
    "description": "Classic Batman design T-shirt",
    "image_url": "https://...",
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

---

## 6. MULTIPLE PRODUCT SEARCH

**Endpoint:** `POST http://localhost:5000/chat`

### Use Case: User searches for multiple product types

**Request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Show me all shirts and hoodies available"
}
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "Here are all our shirts and hoodies:\n\nShirts:\n1. Batman T-Shirt Classic - $29.99\n2. Superman T-Shirt - $29.99\n3. Wonder Woman T-Shirt - $34.99\n\nHoodies:\n1. Batman Dark Knight Hoodie - $49.99\n2. Superman Hoodie - $49.99\n3. Justice League Hoodie - $59.99\n\nWhich ones interest you?",
  "products": [
    {
      "id": "1",
      "title": "Batman T-Shirt Classic",
      "price": "$29.99",
      "description": "Classic Batman design T-shirt",
      "status": "active"
    },
    {
      "id": "3",
      "title": "Superman T-Shirt",
      "price": "$29.99",
      "description": "Superman design T-shirt",
      "status": "active"
    },
    {
      "id": "5",
      "title": "Wonder Woman T-Shirt",
      "price": "$34.99",
      "description": "Wonder Woman design T-shirt",
      "status": "active"
    },
    {
      "id": "2",
      "title": "Batman Dark Knight Hoodie",
      "price": "$49.99",
      "description": "Warm Batman hoodie for winter",
      "status": "active"
    },
    {
      "id": "4",
      "title": "Superman Hoodie",
      "price": "$49.99",
      "description": "Warm Superman hoodie for winter",
      "status": "active"
    },
    {
      "id": "6",
      "title": "Justice League Hoodie",
      "price": "$59.99",
      "description": "Justice League team hoodie",
      "status": "active"
    }
  ]
}
```

**cURL Example:**
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "Show me all shirts and hoodies available"
  }'
```

---

# COMPLETE WORKFLOW EXAMPLE

## Scenario: Customer purchases Batman shirt and hoodie

### Step 1: Search Products
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "cust_001",
    "message": "Do you have Batman shirts?"
  }'
```

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "Yes! We have Batman shirts and other items...",
  "products": [
    {"id": "1", "title": "Batman T-Shirt Classic", "price": "$29.99"},
    {"id": "2", "title": "Batman Dark Knight Hoodie", "price": "$49.99"}
  ]
}
```

---

### Step 2: Get Variants (Optional - for detailed product info)
```bash
curl "http://localhost:8001/meta.php?action=product&id=1"
```

**Response:**
```json
{
  "success": true,
  "product": {"id": "1", "name": "Batman T-Shirt Classic", "price": "29.99"},
  "variants": [
    {"variant_value": "Small", "quantity_in_stock": 50},
    {"variant_value": "Medium", "quantity_in_stock": 75},
    {"variant_value": "Large", "quantity_in_stock": 100}
  ],
  "variants_count": 3
}
```

---

### Step 3: Select Products
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "cust_001",
    "message": "I want 2 Batman T-Shirts in medium and 1 hoodie in large"
  }'
```

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "platform": "meta",
  "message": "Perfect! You've selected:\n\n1. Batman T-Shirt Classic (qty: 2, medium) - $59.98\n2. Batman Dark Knight Hoodie (qty: 1, large) - $49.99\n\nTotal: $109.97",
  "selected_products": [
    {"id": "1", "title": "Batman T-Shirt Classic", "quantity": 2, "variant": "Medium", "subtotal": "$59.98"},
    {"id": "2", "title": "Batman Dark Knight Hoodie", "quantity": 1, "variant": "Large", "subtotal": "$49.99"}
  ],
  "total": "$109.97"
}
```

---

### Step 4: Create Order
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "cust_001",
    "message": "Create order. Name: John Doe, Email: john@example.com, Phone: 555-1234, Address: 123 Main St, City: NYC, State: NY, Zip: 10001"
  }'
```

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "meta",
  "message": "✅ Order created successfully!\n\nOrder ID: 9999\nOrder Number: #META-2024-001\nTotal: $109.97",
  "order": {
    "order_id": "9999",
    "order_number": "#META-2024-001",
    "customer_name": "John Doe",
    "customer_email": "john@example.com",
    "total": "$109.97",
    "status": "pending",
    "items": [
      {"product_title": "Batman T-Shirt Classic", "quantity": 2},
      {"product_title": "Batman Dark Knight Hoodie", "quantity": 1}
    ]
  }
}
```

---

### Step 5: Check Order Status
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "cust_001",
    "message": "What is the status of order 9999?"
  }'
```

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "Your order #META-2024-001 is Processing...",
  "order_status": {
    "order_id": "9999",
    "order_number": "#META-2024-001",
    "status": "processing",
    "created_at": "2024-11-21T15:45:00Z",
    "total": "$109.97"
  }
}
```

---

# ERROR RESPONSES

## Error 1: Invalid Client ID

**Request:**
```json
{
  "client_id": "invalid_shop",
  "user_id": "customer_123",
  "message": "Do you have Batman shirts?"
}
```

**Response:**
```json
{
  "success": false,
  "error": "Client configuration not found for: invalid_shop"
}
```

---

## Error 2: Missing Required Fields

**Request:**
```json
{
  "client_id": "meta_shop",
  "message": "Do you have Batman shirts?"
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
  "error": "Failed to connect to Meta database"
}
```

---

## Error 4: API Key Not Set

**Response:**
```json
{
  "success": false,
  "error": "OPENAI_API_KEY or GEMINI_API_KEY not configured"
}
```

---

# SUMMARY TABLE

| Operation | Endpoint | Method | Use Case |
|-----------|----------|--------|----------|
| Search Products | `/chat` | POST | Find products by name/type |
| Check Order Status | `/chat` | POST | Track order |
| Select Products | `/chat` | POST | Add items to order |
| Create Order | `/chat` | POST | Complete purchase |
| Get Product Details | `/meta.php?action=product&id=X` | GET | Get variants and stock |
| Sync Database | `/meta.php?action=sync` | GET | Update product database |

---

# QUICK REFERENCE

**All requests to `/chat` endpoint follow this format:**

```json
{
  "client_id": "meta_shop",
  "user_id": "unique_customer_id",
  "message": "User's natural language query"
}
```

**Response always includes:**
```json
{
  "success": true/false,
  "intent": "detected_intent",
  "platform": "meta",
  "message": "AI response",
  "products": [...],           // if product search
  "order_status": {...},       // if order status
  "selected_products": [...],  // if selection
  "order": {...}               // if order created
}
```

---
