# Product Variants Syncing Guide

## ✅ What's New

The Meta Commerce system now syncs **variable products** with variants from Meta API:

### **Variants Supported:**
- Size (Small, Medium, Large)
- Color (Red, Blue, Green)
- Material, Style, etc.
- Custom variant types

---

## 📋 How It Works

### **1. Sync Process**
```
Meta API Product
    ↓
Extract Variants (Size, Color, etc.)
    ↓
Store in meta_product_variants table
    ↓
Each variant has: SKU, Name, Type, Value, Price, Quantity
```

### **2. Database Structure**

**Main Product** (`meta_products`):
```
id: 1
name: "T-Shirt"
price: 29.99
description: "Premium Cotton T-Shirt"
```

**Product Variants** (`meta_product_variants`):
```
id: 1, product_id: 1, variant_sku: "shirt-sm-red", variant_type: "Size", variant_value: "Small", price: 29.99, quantity: 50
id: 2, product_id: 1, variant_sku: "shirt-md-red", variant_type: "Size", variant_value: "Medium", price: 29.99, quantity: 100
id: 3, product_id: 1, variant_sku: "shirt-lg-red", variant_type: "Size", variant_value: "Large", price: 29.99, quantity: 75
id: 4, product_id: 1, variant_sku: "shirt-sm-blu", variant_type: "Color", variant_value: "Blue", price: 32.99, quantity: 40
```

---

## 🔄 Sync from Meta API

### **API Request Fields**
```php
'fields' => 'id,name,description,price,image_url,category,status,variants,attributes'
```

### **Meta API Response Format (Expected)**
```json
{
  "id": "product_123",
  "name": "T-Shirt",
  "description": "Premium Cotton T-Shirt",
  "price": 29.99,
  "image_url": "https://...",
  "status": "active",
  "variants": [
    {
      "id": "variant_1",
      "sku": "shirt-sm-red",
      "name": "Small Red",
      "type": "Size",
      "value": "Small",
      "price": 29.99,
      "availability": 50,
      "quantity": 50
    },
    {
      "id": "variant_2",
      "sku": "shirt-md-blue",
      "name": "Medium Blue",
      "type": "Color",
      "value": "Blue",
      "price": 32.99,
      "availability": 40,
      "quantity": 40
    }
  ]
}
```

---

## 🚀 Usage

### **1. Sync Products with Variants**
```bash
export DB_HOST=localhost
export DB_USER=root
export DB_PASSWORD=password
export DB_NAME=meta_commerce
export META_ACCESS_TOKEN=your_token
export META_CATALOG_ID=your_catalog_id

php meta.php sync
```

**Output:**
```
[INFO] Starting product sync...
[SUCCESS] Synced: 15, Updated: 3
Total products in database: 150
```

### **2. Get Product with All Variants**
```bash
# Via Web API
curl "http://localhost:8001/meta.php?action=product&id=1"
```

**Response:**
```json
{
  "success": true,
  "product": {
    "id": 1,
    "name": "T-Shirt",
    "price": 29.99,
    "description": "Premium Cotton T-Shirt",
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

### **3. Search Products (Shows Count of Variants)**
```bash
curl "http://localhost:8001/meta.php?action=search&q=shirt&limit=10"
```

---

## 🔧 Functions Added

### **syncProductVariants($conn, $product_id, $product_data)**
Automatically called when syncing products. Handles:
- Extract variants from Meta API response
- Insert new variants
- Update existing variants
- Handle SKU, Name, Type, Value, Price, Quantity

### **What Gets Stored:**
| Field | Description |
|-------|-------------|
| `variant_sku` | Unique identifier (e.g., "shirt-sm-red") |
| `variant_name` | Human-readable name (e.g., "Small Red") |
| `variant_type` | Type category (e.g., "Size", "Color") |
| `variant_value` | Specific value (e.g., "Small", "Red") |
| `price` | Price per variant (can differ from base) |
| `quantity_in_stock` | Stock level per variant |

---

## 📊 Complete Workflow Example

### **Scenario: Sync T-Shirts with Multiple Sizes & Colors**

**1. Product in Meta Catalog:**
```
T-Shirt (Base Product)
├── Size: Small, Medium, Large
├── Color: Red, Blue, Green
└── Total Combinations: 9 variants
```

**2. Run Sync:**
```bash
php meta.php sync

Output:
[SUCCESS] Synced: 1, Updated: 0
Total products in database: 1
```

**3. Variants Created:**
```
meta_products (1 row)
└─ T-Shirt

meta_product_variants (9 rows)
├─ shirt-sm-red (Size: Small, Color: Red)
├─ shirt-sm-blue (Size: Small, Color: Blue)
├─ shirt-sm-green (Size: Small, Color: Green)
├─ shirt-md-red (Size: Medium, Color: Red)
├─ shirt-md-blue (Size: Medium, Color: Blue)
├─ shirt-md-green (Size: Medium, Color: Green)
├─ shirt-lg-red (Size: Large, Color: Red)
├─ shirt-lg-blue (Size: Large, Color: Blue)
└─ shirt-lg-green (Size: Large, Color: Green)
```

**4. Query Product:**
```bash
curl "http://localhost:8001/meta.php?action=product&id=1"

Returns: Product + 9 variants with prices & quantities
```

---

## ✨ Key Features

✅ **Automatic Variant Detection** - Extracts from Meta API response  
✅ **Variant Updates** - Re-sync updates prices & stock  
✅ **Flexible Types** - Supports Size, Color, Material, etc.  
✅ **Price Variations** - Each variant can have different price  
✅ **Stock Tracking** - Quantity per variant  
✅ **Unique SKUs** - Prevents duplicate variants  

---

## 🎯 Next Steps

1. ✅ Run sync: `php meta.php sync`
2. ✅ Query products: `meta.php?action=product&id=1`
3. ✅ See all variants with prices & stock
4. Build variant selection UI for WhatsApp chatbot
5. Create order with variant selection

Happy syncing! 🚀
