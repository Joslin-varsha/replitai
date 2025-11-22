# API Contract - Backend Product Data Endpoint

## Overview
Training scripts call your backend API to fetch product data. Your server syncs data from each platform (Shopify, WooCommerce, Meta) to your database, and exposes this data via a unified API endpoint.

---

## Unified API Endpoint

### Request Format

```
GET /api/products
```

### Query Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `client_id` | string | Yes | Client identifier (e.g., "shopify_client", "meta_client") |
| `platform` | string | Yes | Platform type: "shopify", "woocommerce", or "meta" |

### Request Example

```bash
curl "http://your-backend.com/api/products?client_id=shopify_client&platform=shopify"
```

---

## Response Format

### Success Response (200 OK)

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
        },
        {
          "id": "var-003",
          "title": "Large - Red",
          "price": "29.99",
          "sku": "RED-TS-001-L",
          "inventory_quantity": 20,
          "option_values": {
            "Size": "Large",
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
          "title": "28 - Blue",
          "price": "49.99",
          "sku": "BLUE-JN-001-28",
          "inventory_quantity": 25,
          "option_values": {
            "Size": "28",
            "Color": "Blue"
          }
        },
        {
          "id": "var-005",
          "title": "30 - Blue",
          "price": "49.99",
          "sku": "BLUE-JN-001-30",
          "inventory_quantity": 50,
          "option_values": {
            "Size": "30",
            "Color": "Blue"
          }
        }
      ]
    }
  ]
}
```

### Error Response (400/500)

```json
{
  "success": false,
  "error": "Invalid client_id or platform",
  "client_id": "unknown_client",
  "platform": "shopify"
}
```

---

## Field Descriptions

### Required Product Fields
- **id** (string): Unique product identifier from platform
- **name** (string): Product name
- **price** (string): Base product price
- **description** (string): Product description
- **sku** (string): Stock Keeping Unit

### Optional Product Fields
- **inventory_quantity** (int): Total available stock
- **category** (string): Product category
- **tags** (string): Comma-separated tags
- **vendor** (string): Vendor/brand name
- **type** (string): Product type

### Variants Array (Optional)
Each variant should include:
- **id** (string): Variant identifier
- **title** (string): Variant name/description
- **price** (string): Variant price (if different from base)
- **sku** (string): Variant SKU
- **inventory_quantity** (int): Variant stock
- **option_values** (object): Key-value pairs for variant options (e.g., Size: "Small", Color: "Red")

---

## Platform-Specific Notes

### Shopify
- Return all products with their variants
- Include HTML tags cleaning (remove <p>, <br>, etc.)
- Filter out archived products

### WooCommerce
- Return all published products
- Include attributes as variant option values
- Convert HTML descriptions to plain text

### Meta (Your Database)
- Return all products from your synced Meta database
- Include variants with variant types and values
- Return in the same format as above

---

## Implementation Example (PHP)

```php
<?php
header('Content-Type: application/json');

$client_id = $_GET['client_id'] ?? '';
$platform = $_GET['platform'] ?? '';

// Validate inputs
if (!$client_id || !$platform) {
    http_response_code(400);
    echo json_encode([
        'success' => false,
        'error' => 'Missing client_id or platform parameter'
    ]);
    exit;
}

// Get products from your database based on platform
$products = [];

switch ($platform) {
    case 'shopify':
        $products = getShopifyProducts($client_id);
        break;
    case 'woocommerce':
        $products = getWooCommerceProducts($client_id);
        break;
    case 'meta':
        $products = getMetaProducts($client_id);
        break;
    default:
        http_response_code(400);
        echo json_encode([
            'success' => false,
            'error' => 'Unknown platform: ' . $platform
        ]);
        exit;
}

// Return standardized response
echo json_encode([
    'success' => true,
    'client_id' => $client_id,
    'platform' => $platform,
    'total_products' => count($products),
    'products' => $products
]);

// Helper functions to fetch from your database
function getShopifyProducts($client_id) {
    // Query your synced Shopify products from database
    // Return in standardized format
    return [];
}

function getWooCommerceProducts($client_id) {
    // Query your synced WooCommerce products from database
    // Return in standardized format
    return [];
}

function getMetaProducts($client_id) {
    // Query your Meta database products
    // Return in standardized format
    return [];
}
?>
```

---

## Usage in Training Scripts

The training scripts will call:

```python
import requests

def fetch_products_from_api(client_id: str, platform: str, api_url: str):
    """Fetch products from your backend API."""
    try:
        response = requests.get(
            f"{api_url}/api/products",
            params={
                "client_id": client_id,
                "platform": platform
            },
            timeout=60
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                return data.get("products", [])
        else:
            print(f"Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"Error fetching products: {e}")
    
    return []
```

---

## Configuration

Each training script takes the backend API URL as a parameter:

```bash
# Shopify
python training/train_from_shopify.py shopify_client http://your-backend.com

# WooCommerce
python training/train_from_woocommerce.py woo_client http://your-backend.com

# Meta
python training/train_from_meta.py meta_client http://your-backend.com

# Excel (no API needed - uses file upload)
python training/train_from_excel.py excel_client
```

---

## Summary

- **Your Backend**: Syncs products from all platforms → Stores in DB → Exposes via `/api/products` endpoint
- **Training Script**: Calls `/api/products` → Gets standardized data → Trains vector store
- **Result**: All platforms work with same training flow, no hardcoded API keys in training scripts

