# Web API Guide - Call Meta Commerce from Browser

## 🌐 How to Use Web API

### **Start the Web Server**
```bash
# Navigate to meta_commerce directory and start PHP server
php -S localhost:8001 -t .

# Or from root:
php -S localhost:8001 -t meta_commerce/
```

Then open browser and visit endpoints below.

---

## 🔄 Sync Products (Trigger Sync from Browser)

### **URL:**
```
http://localhost:8001/meta.php?action=sync
```

### **Browser Link:**
```
Click this link to trigger sync:
http://localhost:8001/meta.php?action=sync
```

### **Response:**
```json
{
  "success": true,
  "message": "Sync completed",
  "log": "[INFO] Starting product sync...\n[SUCCESS] Synced: 15, Updated: 3\n...",
  "total_products": 150
}
```

### **Note:**
Make sure environment variables are set:
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
export META_ACCESS_TOKEN=your_token
export META_CATALOG_ID=your_catalog_id
```

---

## 🔍 Search Products

### **URL:**
```
http://localhost:8001/meta.php?action=search&q=QUERY&limit=10
```

### **Examples:**

**Search for "batman":**
```
http://localhost:8001/meta.php?action=search&q=batman&limit=10
```

**Search for "shirt":**
```
http://localhost:8001/meta.php?action=search&q=shirt&limit=5
```

### **Response:**
```json
{
  "success": true,
  "query": "batman",
  "results": [
    {
      "id": 1,
      "meta_product_id": "prod_123",
      "name": "Batman T-Shirt",
      "description": "Premium Batman Logo T-Shirt",
      "price": 29.99,
      "image_url": "https://...",
      "status": "active"
    }
  ],
  "count": 1
}
```

---

## 📦 Get Product Details with Variants

### **URL:**
```
http://localhost:8001/meta.php?action=product&id=PRODUCT_ID
```

### **Examples:**

**Get product 1:**
```
http://localhost:8001/meta.php?action=product&id=1
```

**Get product 5:**
```
http://localhost:8001/meta.php?action=product&id=5
```

### **Response:**
```json
{
  "success": true,
  "product": {
    "id": 1,
    "meta_product_id": "prod_123",
    "name": "T-Shirt",
    "description": "Premium Cotton T-Shirt",
    "price": 29.99,
    "image_url": "https://...",
    "status": "active"
  },
  "variants": [
    {
      "id": 1,
      "variant_sku": "shirt-sm-red",
      "variant_name": "Small Red",
      "variant_type": "Size",
      "variant_value": "Small",
      "price": 29.99,
      "quantity_in_stock": 50
    },
    {
      "id": 2,
      "variant_sku": "shirt-md-red",
      "variant_name": "Medium Red",
      "variant_type": "Size",
      "variant_value": "Medium",
      "price": 29.99,
      "quantity_in_stock": 100
    }
  ],
  "variants_count": 2,
  "attributes": []
}
```

---

## ✅ Check Status

### **URL:**
```
http://localhost:8001/meta.php?action=status
```

### **Response:**
```json
{
  "success": true,
  "status": "running",
  "version": "1.0",
  "total_products": 150
}
```

---

## 📋 All Available Actions

| Action | Purpose | Parameters | Example |
|--------|---------|-----------|---------|
| `sync` | Sync products from Meta API | None | `?action=sync` |
| `search` | Search products | `q` (query), `limit` (default 10) | `?action=search&q=batman&limit=10` |
| `product` | Get product with variants | `id` (product ID) | `?action=product&id=1` |
| `status` | Check API status | None | `?action=status` |

---

## 🎯 Quick Test Steps

### **1. Start Server**
```bash
php -S localhost:8001 -t meta_commerce/
```

### **2. Check Status**
```
http://localhost:8001/meta.php?action=status
```

### **3. Trigger Sync**
```
http://localhost:8001/meta.php?action=sync
```

Wait for response, should see `"total_products": XXX`

### **4. Search Products**
```
http://localhost:8001/meta.php?action=search&q=shirt&limit=5
```

### **5. View Product Details**
```
http://localhost:8001/meta.php?action=product&id=1
```

---

## 🔗 Useful Browser Bookmarks

Save these in your browser:

```
Status:    http://localhost:8001/meta.php?action=status
Sync:      http://localhost:8001/meta.php?action=sync
Search:    http://localhost:8001/meta.php?action=search&q=shirt&limit=10
Product 1: http://localhost:8001/meta.php?action=product&id=1
```

---

## 🛠️ Using with cURL

If you prefer command line:

```bash
# Sync
curl "http://localhost:8001/meta.php?action=sync"

# Search
curl "http://localhost:8001/meta.php?action=search&q=batman&limit=5"

# Get product
curl "http://localhost:8001/meta.php?action=product&id=1"

# Status
curl "http://localhost:8001/meta.php?action=status"
```

---

## 💡 Tips

1. **Sync is slow** - It fetches all products from Meta API, may take 1-2 minutes
2. **No re-run duplicates** - Running sync twice won't create duplicates (updates instead)
3. **JSON Response** - All responses are JSON, great for integration
4. **Error Messages** - Check `"success": false` for errors
5. **Product ID** - Use the `id` from database, not `meta_product_id`

---

## ❌ Common Issues

### **META_ACCESS_TOKEN not set**
```json
{"success": false, "error": "META_ACCESS_TOKEN or META_CATALOG_ID not set"}
```
**Solution:** Set environment variables first
```bash
export META_ACCESS_TOKEN=your_token
export META_CATALOG_ID=your_catalog
```

### **Database connection failed**
```json
Database connection failed: Access denied
```
**Solution:** Check DB credentials
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
```

### **Product not found**
```json
{"success": false, "error": "Product not found"}
```
**Solution:** Check if product ID exists, run sync first

---

## 🎉 Done!

Your Meta Commerce API is ready to use from the browser! 🚀
