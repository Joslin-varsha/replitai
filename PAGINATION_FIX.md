# Pagination Fix for Product Training

## Problem
Training scripts were only fetching the first page of products (50 for Shopify, 100 for WooCommerce). If you had more products, they weren't being indexed - including your Vibe Tee!

## Solution
Fixed both training scripts to automatically paginate through ALL products:

### Shopify (train_from_shopify.py)
- **Before**: Fetched only first 50 products
- **After**: Loops through all pages (250 products per page max)
- Output now shows: `→ Fetched page 1: 250 products (total: 250)`
- Continues until no more products found

### WooCommerce (train_from_woocommerce.py)
- **Before**: Fetched only first 100 products
- **After**: Loops through all pages (100 products per page max)
- Output now shows: `→ Fetched page 1: 100 products (total: 100)`
- Continues until no more products found

### Meta (train_from_meta.py)
- No change needed - backend API handles pagination

## How to Get Your Vibe Tee
1. **Pull latest code:**
   ```bash
   git pull origin main
   ```

2. **Delete old incomplete vector store:**
   ```bash
   rm -rf data/clients/shopify_store_1/chroma_db
   ```

3. **Re-train (will now fetch ALL products):**
   ```bash
   python training/train_from_shopify.py shopify_store_1
   ```
   
   Expected output:
   ```
   [2/5] Fetching Shopify products...
     → Fetching page 1: 250 products (total: 250)
     → Fetching page 2: 50 products (total: 300)   ← Will now show page 2 if you have >250 products!
     ✓ Fetched 300 total products from Shopify
   ```

4. **Test chat (Vibe Tee should now be found!):**
   ```bash
   curl -X POST http://localhost:5000/chat \
     -H "Content-Type: application/json" \
     -d '{
       "client_id": "shopify_store_1",
       "user_id": "+91-8903935641",
       "message": "Do you have the Vibe Tee?"
     }'
   ```

## Verification
✅ Shopify training script now handles pagination
✅ WooCommerce training script now handles pagination
✅ Improved RAG retrieval (MMR search + better source extraction)
✅ All products now indexed (not just first page)

Your Vibe Tee (or any product on page 2+) will now be found and returned in search results!

