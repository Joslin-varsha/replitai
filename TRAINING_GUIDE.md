# Training Your SaaS Chatbot - Complete Guide

## Overview

Training means uploading your **product data** into the vector store so your AI can answer customer questions about:
- ✅ Product names, descriptions, prices
- ✅ Inventory and availability
- ✅ Product features and specifications
- ✅ Custom business details

---

## Before Training

**Prerequisites:**
1. ✅ Client registered (using `manage_clients.py`)
2. ✅ OpenAI API key configured
3. ✅ Product data source (Shopify, WooCommerce, Meta, or Excel)

**Current Status:**
- ✅ Clients registered: `walmart`, `target`
- ✅ OpenAI API key: Configured
- ⏳ Products trained: **NO** (Next step!)

---

## 4 Ways to Train

### Option 1: From Shopify Store ⭐ (Recommended if you use Shopify)

```bash
# Train walmart from Shopify
python training/train_from_shopify.py walmart https://your-shopify-store.myshopify.com your_shopify_access_token

# Example:
python training/train_from_shopify.py walmart https://demo-store.myshopify.com shppa_1234567890abcdef
```

**Steps:**
1. Get your Shopify store URL: `https://your-store.myshopify.com`
2. Get access token from Shopify Admin → Apps & Integrations → Custom apps → Your app → Admin API credentials
3. Run the command above

**Result:**
- Pulls all products from Shopify
- Stores in `data/clients/walmart/chroma_db/`
- AI can now answer product questions

---

### Option 2: From WooCommerce Store

```bash
# Train walmart from WooCommerce
python training/train_from_woocommerce.py walmart https://your-woocommerce-site.com your_consumer_key your_consumer_secret

# Example:
python training/train_from_woocommerce.py walmart https://mystore.com ck_1234567890 cs_1234567890
```

**Steps:**
1. Get your WooCommerce store URL
2. Generate REST API keys: WooCommerce → Settings → Advanced → REST API
3. Run the command above

**Result:**
- Pulls all WooCommerce products
- Stores in `data/clients/walmart/chroma_db/`

---

### Option 3: From Meta Commerce ⭐ (WhatsApp Catalog)

```bash
# Train walmart from Meta/Facebook Catalog
python training/train_from_meta.py walmart https://graph.instagram.com your_meta_access_token your_catalog_id

# Example:
python training/train_from_meta.py walmart https://graph.instagram.com eaacdfgh1234567890 112233445566
```

**Steps:**
1. Get Meta Business Account
2. Create a Product Catalog in Meta Commerce Manager
3. Get access token from Meta App → Settings → Business Settings → Access Tokens
4. Get catalog ID from Commerce Manager
5. Run the command above

**Result:**
- Pulls all Meta catalog products
- Perfect for WhatsApp Business API integration
- Stores in `data/clients/walmart/chroma_db/`

---

### Option 4: From Excel File ⭐ (Simplest for Testing)

```bash
# Create your products Excel file
# File format: products.xlsx with columns:
# - name (Product name)
# - description (What it is)
# - price (Cost)
# - category (Type of product)
# - sku (Product code)

python training/train_from_excel.py walmart products.xlsx

# Example with Walmart's demo products
python training/train_from_excel.py walmart walmart_products.xlsx
```

**Excel Format:**
```
| name               | description           | price | category    | sku    |
|--------------------|-----------------------|-------|-------------|--------|
| Batman Blue Shirt  | Classic Batman logo   | 29.99 | Apparel     | BAT001 |
| Batman Black Shirt | Premium black design  | 34.99 | Apparel     | BAT002 |
| Batman Hat         | Adjustable Batman cap | 19.99 | Accessories | BAT003 |
```

**Steps:**
1. Create Excel file with products
2. Run training command
3. Done!

---

## Complete Training Workflow

### Step 1: Create Sample Products (Excel)

Create file `walmart_products.xlsx`:

```
name,description,price,category,sku
Batman Blue T-Shirt,Classic blue shirt with batman logo,29.99,Apparel,BAT001
Batman Black T-Shirt,Premium black t-shirt with bat symbol,34.99,Apparel,BAT002
Batman Baseball Cap,Adjustable cap with batman design,19.99,Accessories,BAT003
Batman Hoodie,Comfortable hoodie with large batman graphic,49.99,Apparel,BAT004
Batman Poster,Large poster for bedroom or office,12.99,Decor,BAT005
Batman Mug,Coffee mug with batman logo,14.99,Kitchen,BAT006
```

### Step 2: Install Excel Support (if needed)

```bash
pip install openpyxl
```

### Step 3: Train Walmart

```bash
python training/train_from_excel.py walmart walmart_products.xlsx
```

**Output:**
```
Training walmart from: walmart_products.xlsx
✓ Loaded 6 products
✓ Embedding products into vector store
✓ Training complete! Vector store saved to: data/clients/walmart/chroma_db/
```

### Step 4: Verify Training

Check that vector store was created:
```bash
ls -la data/clients/walmart/chroma_db/
```

Should show:
```
chroma.sqlite3
chroma.parquet
uuids.parquet
```

### Step 5: Test Chat

Now the AI knows your products!

```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"walmart","user_id":"user1","message":"Do you have Batman shirts?"}'
```

**Response (NOW WITH KNOWLEDGE!):**
```json
{
  "success": true,
  "answer": "Yes! We have several Batman t-shirts in stock:

1️⃣ Batman Blue T-Shirt - $29.99
   Classic blue shirt with batman logo
   
2️⃣ Batman Black T-Shirt - $34.99
   Premium black t-shirt with bat symbol

Would you like to know more about either of these or see other Batman items?"
}
```

---

## Training Multiple Clients

### Train Walmart
```bash
python training/train_from_excel.py walmart walmart_products.xlsx
```

### Train Target
```bash
python training/train_from_excel.py target target_products.xlsx
```

### Result
- ✅ `data/clients/walmart/chroma_db/` - Walmart's products
- ✅ `data/clients/target/chroma_db/` - Target's products
- ✅ Complete data isolation!

---

## What Gets Trained

When you train a client, the system:

1. **Reads product data** from source (Excel, Shopify, etc.)
2. **Creates embeddings** using OpenAI API
3. **Stores in vector database** at `data/clients/{client_id}/chroma_db/`
4. **Enables product search** for that client's AI

---

## Example: Full Setup for Walmart

### Step 1: Register Walmart
```bash
python manage_clients.py add walmart "Walmart Store" "https://walmart.com" "+1-555-0100"
```

### Step 2: Create Products File
Create `walmart_products.xlsx` with Batman products

### Step 3: Train
```bash
python training/train_from_excel.py walmart walmart_products.xlsx
```

### Step 4: Test
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"walmart","user_id":"customer1","message":"Do you have Batman shirts?"}'
```

**Result:** ✅ AI responds with Batman product details!

---

## API Endpoint for Training (Optional)

You can also train via API:

```bash
curl -X POST http://localhost:5000/train \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "walmart",
    "source_type": "excel",
    "file_path": "walmart_products.xlsx"
  }'
```

---

## Troubleshooting

### Problem: "Vector store not found"
**Solution:** Make sure you trained the client first
```bash
python training/train_from_excel.py walmart products.xlsx
```

### Problem: "Products not showing in response"
**Solution:** Verify training completed
```bash
ls data/clients/walmart/chroma_db/
# Should show: chroma.sqlite3, chroma.parquet, uuids.parquet
```

### Problem: "OpenAI API error"
**Solution:** Make sure OPENAI_API_KEY is set correctly
```bash
echo $OPENAI_API_KEY
# Should show your key (not empty)
```

---

## Data Isolation During Training

**Important:** Each client's training is completely isolated:

- Walmart trains → `data/clients/walmart/chroma_db/` (Walmart's products only)
- Target trains → `data/clients/target/chroma_db/` (Target's products only)
- Same user sees different products in different clients ✅

---

## Next Steps

1. **Choose training method** (Excel is easiest to start)
2. **Create products file** or get API credentials
3. **Run training command** for each client
4. **Test with chat** to verify it works
5. **Integrate with WhatsApp** when ready

---

## Quick Reference

| Source | Command | Difficulty |
|--------|---------|------------|
| **Excel** | `python training/train_from_excel.py {client} {file}` | ⭐ Easy |
| **Shopify** | `python training/train_from_shopify.py {client} {url} {token}` | ⭐⭐ Medium |
| **WooCommerce** | `python training/train_from_woocommerce.py {client} {url} {key} {secret}` | ⭐⭐ Medium |
| **Meta** | `python training/train_from_meta.py {client} {url} {token} {catalog_id}` | ⭐⭐ Medium |

---

**Ready to train?** Pick one method and follow the steps above! 🚀

