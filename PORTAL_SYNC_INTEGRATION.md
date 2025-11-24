# Portal Sync Integration Guide

This guide explains how to sync products from your external portal to our chatbot system.

---

## 🔄 Integration Flow

```
Your Portal
    ↓
    │ 1. Click "Sync Products"
    ↓
Our API: POST /api/sync?client_id=meta_store_1
    ↓
    │ 2. We call YOUR API URL (configured)
    ↓
Your Product API
    ↓
    │ 3. You send products in our format
    ↓
Our API (receives products)
    ↓
    │ 4. We train products in background
    ↓
Training Complete
```

---

## ✅ What Your Portal Needs to Do

### 1. Get API Endpoint from Us

**Endpoint:** `POST /api/sync`

**Parameter:** `client_id` (your client ID)

**Example Call:**
```bash
curl -X POST "http://your-python-server:5000/api/sync?client_id=meta_store_1"
```

### 2. We Call Your Portal API

Once your portal calls our endpoint, we will:
- Call YOUR API URL (that you provide)
- Pass the `client_id` as a parameter
- Expect products back in a specific format

---

## 📦 Expected Product Response Format

Your API must respond with this JSON structure:

```json
{
  "success": true,
  "products": [
    {
      "product_id": "123456",              ← REQUIRED: Unique product ID
      "catalogid": "cat_789",              ← REQUIRED: Catalog identifier
      "name": "Running Shoes",             ← Product name
      "price": 99.99,                      ← Product price
      "description": "High-quality shoes", ← Optional but recommended
      "image": "https://example.com/img.jpg", ← Optional: Product image URL
      "availability": "in_stock",          ← Optional: Availability status
      "sku": "SKU123",                     ← Optional: SKU
      "category": "Footwear",              ← Optional: Category
      "brand": "Nike"                      ← Optional: Any extra fields
    },
    {
      "product_id": "123457",
      "catalogid": "cat_789",
      "name": "Walking Shoes",
      "price": 89.99,
      ...
    }
  ]
}
```

---

## 🔴 Required Fields (Must Include)

Each product MUST have:
1. **product_id** - Unique identifier for the product
2. **catalogid** - Catalog identifier for grouping products
3. **name** - Product name
4. **price** - Product price

---

## 🟡 Optional Fields (Recommended)

- **description** - Product description
- **image** - Product image URL
- **availability** - Stock availability
- **sku** - Product SKU
- **category** - Product category
- **brand** - Product brand
- **Any custom fields** - We'll include them in training

---

## 🚀 Step-by-Step Integration

### Step 1: Get Client ID

Get or create a client in our system:

```bash
python manage_clients.py list
```

This gives you `client_id` (e.g., `meta_store_1`)

---

### Step 2: Configure Portal API URL

Tell us your API URL where we should fetch products. We need:

**Environment Variable:** `PORTAL_API_URL`

**Set it with:**
```bash
export PORTAL_API_URL="https://your-portal.com/api/products"
```

Or add to `.env` file:
```
PORTAL_API_URL=https://your-portal.com/api/products
```

---

### Step 3: Your Portal Calls Our Sync Endpoint

When user clicks "Sync Products" on your portal:

```bash
# Your portal backend calls:
curl -X POST "http://your-python-server:5000/api/sync?client_id=meta_store_1"
```

**Response Example:**
```json
{
  "success": true,
  "client_id": "meta_store_1",
  "products_received": 145,
  "message": "Received 145 products. Training started in background."
}
```

---

### Step 4: We Call Your API

After receiving sync request, we will:

1. Call: `https://your-portal.com/api/products?client_id=meta_store_1`
2. Expect response with products in our format
3. Train products in background
4. Return success response

---

### Step 5: Products Ready!

Once training completes (usually 10-30 seconds), products are searchable:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "Do you have running shoes?"
  }'
```

---

## 📋 Complete API Example

### Your Portal API Implementation

Your API endpoint that we will call:

```python
# Your Portal Backend
@app.get("/api/products")
def get_products(client_id: str):
    """Your portal provides products in our format."""
    
    # Get products for this client from your database
    products = get_client_products(client_id)  # Your function
    
    # Convert to our format
    formatted_products = []
    for product in products:
        formatted_products.append({
            "product_id": product.id,
            "catalogid": product.catalog_id,
            "name": product.name,
            "price": product.price,
            "description": product.description,
            "image": product.image_url,
            "availability": product.stock > 0 and "in_stock" or "out_of_stock"
        })
    
    return {
        "success": True,
        "products": formatted_products
    }
```

### Our API Endpoint

We provide this endpoint:

```
POST /api/sync?client_id=meta_store_1
```

**How it works:**
1. You call → We receive sync request
2. We → Call your PORTAL_API_URL with client_id
3. You → Return products in our format
4. We → Train and respond

---

## 🧪 Testing

### Test 1: Verify Sync Endpoint Works

```bash
# First set your portal API URL
export PORTAL_API_URL="https://your-portal.com/api/products"

# Then call sync
curl -X POST "http://localhost:5000/api/sync?client_id=meta_store_1"
```

**Success Response:**
```json
{
  "success": true,
  "client_id": "meta_store_1",
  "products_received": 145,
  "message": "Received 145 products. Training started in background."
}
```

### Test 2: Verify Products Trained

Wait 10-30 seconds, then search:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "What products do you have?"
  }'
```

---

## ❌ Error Handling

### Error: "PORTAL_API_URL not configured"

**Solution:** Set environment variable

```bash
export PORTAL_API_URL="https://your-portal.com/api/products"
```

### Error: "Portal API returned 404"

**Check:**
1. Your API URL is correct
2. Your API is running
3. Endpoint accepts `client_id` parameter

### Error: "Product must have 'product_id' and 'catalogid'"

**Fix:** Add `product_id` and `catalogid` to each product

```json
{
  "product_id": "123456",   ← ADD THIS
  "catalogid": "cat_123",   ← ADD THIS
  "name": "...",
  ...
}
```

### Error: "No products received"

**Check:**
1. Your API returns products
2. Products array is not empty
3. Response has `"success": true`

---

## 📝 Summary

| Step | Your Portal | Our System |
|------|-------------|-----------|
| 1 | Click "Sync" | - |
| 2 | POST /api/sync | Receive request |
| 3 | - | Call your API URL |
| 4 | Return products | Receive products |
| 5 | - | Train in background |
| 6 | Show success | Return response |

---

## 🔗 API Endpoints

```
POST /api/sync?client_id=X          Sync products from your portal
GET /api/products                   Get products (all platforms)
POST /chat                          Chat endpoint
```

---

## ✨ Benefits of This Integration

✅ **Automatic Syncing** - One click to sync all products  
✅ **Real-Time Updates** - Latest products from your portal  
✅ **No Manual Training** - Automatic background training  
✅ **Error Handling** - Validates all data  
✅ **Complete Isolation** - Per-client data protection  

---

**Questions? Check the API response errors - they'll guide you!** 🚀
