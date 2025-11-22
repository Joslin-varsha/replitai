# Backend API Implementation Guide

## Overview

The training scripts have been updated to use a **unified API approach**. Instead of calling platform APIs directly (Shopify API, WooCommerce API, etc.), the training scripts now call **YOUR backend server** to fetch product data.

This means:
- ✅ Your backend syncs data from all platforms to your database
- ✅ Training scripts call your API to get this data
- ✅ No platform API keys in training script code
- ✅ Single consistent training flow for all platforms

---

## Architecture Diagram

```
Your Frontend / WhatsApp
        |
        v
   FastAPI Server (localhost:5000)
        |
        +----> Chat API (/chat endpoint)
        |
        v
   Training Scripts (locally)
        |
        v
   YOUR Backend API (/api/products)
        |
        +----> Shopify API ---> Your Database
        |
        +----> WooCommerce API ---> Your Database
        |
        +----> Meta Database ---> Your Database
        |
   Returns Standardized JSON
        |
        v
   Training Scripts Train Vector Store
        |
        v
   ChromaDB (per client)
```

---

## What You Need to Implement

### Your Backend API Endpoint

You need to create **ONE unified endpoint** on your backend server:

```
GET /api/products?client_id={client_id}&platform={platform}
```

### Request Parameters

| Parameter | Type | Required | Example |
|-----------|------|----------|---------|
| `client_id` | string | Yes | "shopify_client" |
| `platform` | string | Yes | "shopify" \| "woocommerce" \| "meta" |

### Request Examples

```bash
# Get Shopify products
curl "http://your-backend.com/api/products?client_id=shopify_client&platform=shopify"

# Get WooCommerce products
curl "http://your-backend.com/api/products?client_id=woo_client&platform=woocommerce"

# Get Meta products
curl "http://your-backend.com/api/products?client_id=meta_client&platform=meta"
```

---

## Response Format

Your API must return this JSON structure:

### Success Response

```json
{
  "success": true,
  "client_id": "shopify_client",
  "platform": "shopify",
  "total_products": 150,
  "products": [
    {
      "id": "123456789",
      "name": "Red T-Shirt",
      "price": "29.99",
      "description": "A comfortable red cotton t-shirt",
      "sku": "RED-TS-001",
      "inventory_quantity": 50,
      "category": "Clothing",
      "tags": "red,shirt,casual",
      "vendor": "Your Brand",
      "type": "Simple Product",
      "variants": [
        {
          "id": "var-001",
          "title": "Small - Red",
          "price": "29.99",
          "sku": "RED-TS-001-S",
          "inventory_quantity": 10,
          "option_values": {
            "Size": "Small",
            "Color": "Red"
          }
        },
        {
          "id": "var-002",
          "title": "Medium - Red",
          "price": "29.99",
          "sku": "RED-TS-001-M",
          "inventory_quantity": 20,
          "option_values": {
            "Size": "Medium",
            "Color": "Red"
          }
        }
      ]
    },
    {
      "id": "987654321",
      "name": "Blue Jeans",
      "price": "49.99",
      "description": "Premium blue denim jeans",
      "sku": "BLUE-JN-001",
      "inventory_quantity": 75,
      "category": "Clothing",
      "tags": "blue,jeans,denim",
      "variants": [
        {
          "id": "var-004",
          "title": "Size 28 - Blue",
          "price": "49.99",
          "sku": "BLUE-JN-001-28",
          "inventory_quantity": 25,
          "option_values": {
            "Size": "28"
          }
        }
      ]
    }
  ]
}
```

### Error Response

```json
{
  "success": false,
  "error": "Client not found or invalid platform",
  "client_id": "unknown_client",
  "platform": "shopify"
}
```

---

## Field Descriptions

### Required Fields
- **id** - Unique product identifier
- **name** - Product name
- **price** - Base price (as string)
- **sku** - Stock Keeping Unit
- **description** - Product description

### Optional Fields
- **inventory_quantity** - Total stock available
- **category** - Product category
- **tags** - Comma-separated tags
- **vendor** - Brand/vendor name
- **type** - Product type (e.g., "Simple Product", "Variable Product")

### Variants Array (Optional)
Each variant in the `variants` array should include:
- **id** - Variant identifier
- **title** - Variant name (e.g., "Small - Red", "Size 30 - Blue")
- **price** - Variant price (if different from base)
- **sku** - Variant SKU
- **inventory_quantity** - Variant stock
- **option_values** - Object with variant options like `{"Size": "Small", "Color": "Red"}`

---

## Example Implementations

### PHP Implementation

```php
<?php
header('Content-Type: application/json');

$client_id = $_GET['client_id'] ?? '';
$platform = $_GET['platform'] ?? '';

// Validate
if (!$client_id || !$platform) {
    http_response_code(400);
    echo json_encode([
        'success' => false,
        'error' => 'Missing client_id or platform'
    ]);
    exit;
}

// Determine which products to return based on platform
$products = [];

switch ($platform) {
    case 'shopify':
        // Query your database for Shopify products
        $products = getShopifyProductsFromDB($client_id);
        break;
    
    case 'woocommerce':
        // Query your database for WooCommerce products
        $products = getWooCommerceProductsFromDB($client_id);
        break;
    
    case 'meta':
        // Query your database for Meta products
        $products = getMetaProductsFromDB($client_id);
        break;
    
    default:
        http_response_code(400);
        echo json_encode([
            'success' => false,
            'error' => 'Unknown platform: ' . $platform
        ]);
        exit;
}

// Return response
http_response_code(200);
echo json_encode([
    'success' => true,
    'client_id' => $client_id,
    'platform' => $platform,
    'total_products' => count($products),
    'products' => $products
]);

// Helper functions (implement these to query your database)
function getShopifyProductsFromDB($client_id) {
    // Query your database and return products in the format above
    // Example:
    // SELECT id, name, price, description, sku, ... FROM shopify_products WHERE client_id = ?
    return [];
}

function getWooCommerceProductsFromDB($client_id) {
    // Query your database and return products in the format above
    return [];
}

function getMetaProductsFromDB($client_id) {
    // Query your database and return products in the format above
    return [];
}
?>
```

### Python Implementation (Flask)

```python
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/api/products', methods=['GET'])
def get_products():
    client_id = request.args.get('client_id', '')
    platform = request.args.get('platform', '')
    
    # Validate
    if not client_id or not platform:
        return jsonify({
            'success': False,
            'error': 'Missing client_id or platform'
        }), 400
    
    # Get products based on platform
    products = []
    
    if platform == 'shopify':
        products = get_shopify_products_from_db(client_id)
    elif platform == 'woocommerce':
        products = get_woocommerce_products_from_db(client_id)
    elif platform == 'meta':
        products = get_meta_products_from_db(client_id)
    else:
        return jsonify({
            'success': False,
            'error': f'Unknown platform: {platform}'
        }), 400
    
    return jsonify({
        'success': True,
        'client_id': client_id,
        'platform': platform,
        'total_products': len(products),
        'products': products
    })

def get_shopify_products_from_db(client_id):
    # Query your database and return products
    return []

def get_woocommerce_products_from_db(client_id):
    # Query your database and return products
    return []

def get_meta_products_from_db(client_id):
    # Query your database and return products
    return []

if __name__ == '__main__':
    app.run(debug=True, port=8000)
```

---

## How Training Scripts Use This

The training scripts now work like this:

### Step 1: Call Your API
```python
response = requests.get(
    "http://your-backend.com/api/products",
    params={
        "client_id": "shopify_client",
        "platform": "shopify"
    }
)
```

### Step 2: Get the Response
```python
data = response.json()
products = data.get("products", [])
# Now have: [{"id": "...", "name": "...", "variants": [...]}]
```

### Step 3: Convert to Text & Train Vector Store
```python
# Convert products to text
text = convert_to_text(products)

# Create embeddings and train ChromaDB
vector_store = Chroma.from_texts(
    texts=chunks,
    embedding=embeddings,
    persist_directory=f"data/clients/{client_id}/chroma_db"
)
```

---

## Usage: How to Train

Once you implement your API, use the training scripts like this:

### Shopify
```bash
python training/train_from_shopify.py shopify_client http://your-backend.com
```

### WooCommerce
```bash
python training/train_from_woocommerce.py woo_client http://your-backend.com
```

### Meta
```bash
python training/train_from_meta.py meta_client http://your-backend.com
```

### Excel (no API needed)
```bash
# Place file at: data/clients/excel_client/products.xlsx
python training/train_from_excel.py excel_client
```

---

## Implementation Checklist

- [ ] Create `/api/products` endpoint on your backend
- [ ] Implement logic to fetch products from your database based on `client_id` and `platform`
- [ ] Return JSON in the format specified above
- [ ] Test the API with curl:
  ```bash
  curl "http://localhost:8000/api/products?client_id=shopify_client&platform=shopify"
  ```
- [ ] Make sure it returns valid JSON
- [ ] Run training script:
  ```bash
  python training/train_from_shopify.py shopify_client http://localhost:8000
  ```
- [ ] Verify vector store created at `data/clients/shopify_client/chroma_db/`

---

## Important Notes

### For Shopify Platform
- Your API should sync from Shopify API and return products in standardized format
- Each variant in Shopify becomes a variant in the response
- Include options like Size, Color, etc. in `option_values`

### For WooCommerce Platform
- Your API should sync from WooCommerce API and return products in standardized format
- Include attributes as variant option values
- Clean any HTML from descriptions

### For Meta Platform
- Your API should return data from your Meta database
- Include all variants with their types and values
- Use the same format as Shopify/WooCommerce for consistency

### For Excel Platform
- No API needed - upload file directly
- Place file at: `data/clients/{client_id}/products.xlsx`

---

## Complete Example (MySQL Database)

```php
<?php
header('Content-Type: application/json');

$client_id = $_GET['client_id'] ?? '';
$platform = $_GET['platform'] ?? '';

if (!$client_id || !$platform) {
    http_response_code(400);
    echo json_encode(['success' => false, 'error' => 'Missing parameters']);
    exit;
}

// Connect to database
$pdo = new PDO('mysql:host=localhost;dbname=mystore', 'user', 'password');

// Get products based on platform
$sql = "SELECT id, name, price, description, sku, inventory_quantity, category, tags 
        FROM products 
        WHERE client_id = ? AND platform = ?";

$stmt = $pdo->prepare($sql);
$stmt->execute([$client_id, $platform]);
$products = $stmt->fetchAll(PDO::FETCH_ASSOC);

// Get variants for each product
foreach ($products as &$product) {
    $variant_sql = "SELECT id, title, price, sku, inventory_quantity, option_values 
                    FROM product_variants 
                    WHERE product_id = ?";
    
    $variant_stmt = $pdo->prepare($variant_sql);
    $variant_stmt->execute([$product['id']]);
    $product['variants'] = $variant_stmt->fetchAll(PDO::FETCH_ASSOC);
    
    // Parse option_values JSON if stored as string
    foreach ($product['variants'] as &$variant) {
        if (is_string($variant['option_values'])) {
            $variant['option_values'] = json_decode($variant['option_values'], true);
        }
    }
}

echo json_encode([
    'success' => true,
    'client_id' => $client_id,
    'platform' => $platform,
    'total_products' => count($products),
    'products' => $products
]);
?>
```

---

## Summary

1. **Your Backend** - Syncs platform data → Stores in database → Exposes via `/api/products` API
2. **Training Script** - Calls `/api/products` → Gets standardized data → Trains vector store
3. **Result** - All platforms work with same training flow

This approach gives you:
- ✅ No hardcoded API keys in training scripts
- ✅ Flexible data source (you control what to return)
- ✅ Easy to add new platforms
- ✅ All products in standardized format

