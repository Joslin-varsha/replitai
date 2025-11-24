# URL and Image Fix

## What Was Wrong
URLs and images weren't being captured during training because of a scoping issue in the code.

## What's Fixed
All three training scripts now properly extract:
- **Product URLs** from API responses
- **Product Images** (first image if available)

### Shopify
- ✅ Extracts `handle` field
- ✅ Constructs full URL: `https://store.myshopify.com/products/handle-name`
- ✅ Captures image from `image.src` or `images[0].src`

### WooCommerce
- ✅ Extracts `permalink` field as URL
- ✅ Captures image from `image.src` or `images[0].src`

### Meta
- ✅ Extracts `url` or `product_url` field
- ✅ Captures image from `image.url` or `image_url` or `images[0].url`

## Steps to Get URLs & Images

### Step 1: Pull Latest Code
```bash
git pull origin main
```

### Step 2: Delete Old Vector Store
```bash
rm -rf data/clients/shopify_store_1/chroma_db
```

### Step 3: Re-Train (Will Now Capture URLs & Images)
```bash
python training/train_from_shopify.py shopify_store_1
```

### Step 4: Test
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+91-8903935641",
    "message": "Do you have red shirts?"
  }'
```

## Expected Response (Now With URLs & Images)
```json
{
  "success": true,
  "answer": "Yes, we have some great red shirt options for you!",
  "sources": [
    {
      "product": "Professor's Pain T-Shirt",
      "product_id": "9433240371430",
      "price": "$389.00",
      "vendor": "Mayilo",
      "url": "https://store.myshopify.com/products/professors-pain-tshirt",
      "image": "https://cdn.shopify.com/s/files/1/image.jpg"
    }
  ]
}
```

✅ URLs and images are now captured and returned!

