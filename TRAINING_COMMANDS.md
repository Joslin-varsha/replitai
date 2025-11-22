# Training Commands for 4 Demo Clients

## Client Summary
- ✅ **shopifyclientdemo** - Train from Shopify store
- ✅ **wooclientdemo** - Train from WooCommerce store
- ✅ **metaclientdemo** - Train from Meta Catalog
- ✅ **customwebsiteclientdemo** - Train from custom website (Excel)

---

## 1️⃣ SHOPIFY CLIENT Training

### Command:
```bash
python training/train_from_shopify.py shopifyclientdemo <SHOPIFY_STORE_URL> <ACCESS_TOKEN>
```

### Example:
```bash
python training/train_from_shopify.py shopifyclientdemo https://my-store.myshopify.com shppa_1234567890abcdef
```

### Get Credentials:
1. Go to your Shopify Admin dashboard
2. Go to **Settings → Apps & Integrations**
3. Click **Develop apps** (or your custom app)
4. Go to **Admin API credentials**
5. Copy:
   - Store URL: `https://your-store.myshopify.com`
   - Access Token: `shppa_...` (long string)

### What It Does:
- ✅ Pulls ALL products from your Shopify store
- ✅ Creates embeddings with OpenAI
- ✅ Stores in `data/clients/shopifyclientdemo/chroma_db/`
- ✅ AI can now answer product questions

---

## 2️⃣ WOOCOMMERCE CLIENT Training

### Command:
```bash
python training/train_from_woocommerce.py wooclientdemo <STORE_URL> <CONSUMER_KEY> <CONSUMER_SECRET>
```

### Example:
```bash
python training/train_from_woocommerce.py wooclientdemo https://my-woo-store.com ck_1234567890 cs_1234567890
```

### Get Credentials:
1. Go to WooCommerce Admin Dashboard
2. Go to **Settings → Advanced → REST API**
3. Click **Create an API key** or use existing
4. Copy:
   - Store URL: `https://your-site.com`
   - Consumer Key: `ck_...`
   - Consumer Secret: `cs_...`

### What It Does:
- ✅ Pulls ALL products from WooCommerce
- ✅ Creates embeddings with OpenAI
- ✅ Stores in `data/clients/wooclientdemo/chroma_db/`
- ✅ AI can now answer product questions

---

## 3️⃣ META CLIENT Training

### Command:
```bash
python training/train_from_meta.py metaclientdemo <GRAPH_URL> <META_ACCESS_TOKEN> <CATALOG_ID>
```

### Example:
```bash
python training/train_from_meta.py metaclientdemo https://graph.instagram.com eaacdfgh1234567890 112233445566
```

### Get Credentials:
1. Go to **Meta Business Suite** (facebook.com/business)
2. Go to **Settings → Business integrations**
3. Copy:
   - Graph URL: `https://graph.instagram.com` (usually this)
   - Access Token: Get from Meta App dashboard
   - Catalog ID: From Commerce Manager → Your Catalog → Settings

### What It Does:
- ✅ Pulls products from Meta Catalog (Instagram Shopping, Facebook Shop)
- ✅ Perfect for WhatsApp Business integration
- ✅ Creates embeddings with OpenAI
- ✅ Stores in `data/clients/metaclientdemo/chroma_db/`

---

## 4️⃣ CUSTOM WEBSITE CLIENT Training

### Command:
```bash
# First: Create Excel file with your products
# Then: Place it in the client folder
# Finally: Run training

python training/train_from_excel.py customwebsiteclientdemo
```

### Step-by-Step:

**Step 1: Create Excel file** - `products.xlsx`:
```
name | description | price | category | sku
Product A | Description A | 19.99 | Category1 | SKU001
Product B | Description B | 29.99 | Category2 | SKU002
Product C | Description C | 39.99 | Category3 | SKU003
```

**Step 2: Copy to client folder**:
```bash
cp products.xlsx data/clients/customwebsiteclientdemo/products.xlsx
```

**Step 3: Train**:
```bash
python training/train_from_excel.py customwebsiteclientdemo
```

### What It Does:
- ✅ Reads Excel file with your products
- ✅ Creates embeddings with OpenAI
- ✅ Stores in `data/clients/customwebsiteclientdemo/chroma_db/`
- ✅ AI can answer about your products

---

## Quick Reference Table

| Client | Source | Command | Credentials Needed |
|--------|--------|---------|-------------------|
| **shopifyclientdemo** | Shopify | `train_from_shopify.py` | Store URL + Access Token |
| **wooclientdemo** | WooCommerce | `train_from_woocommerce.py` | Store URL + Consumer Key + Secret |
| **metaclientdemo** | Meta | `train_from_meta.py` | Graph URL + Access Token + Catalog ID |
| **customwebsiteclientdemo** | Excel | `train_from_excel.py` | Excel file with products |

---

## Next Steps

### Option A: Start with Easiest (Excel)
```bash
# 1. Create products.xlsx with sample data
# 2. Copy file
cp products.xlsx data/clients/customwebsiteclientdemo/products.xlsx

# 3. Train
python training/train_from_excel.py customwebsiteclientdemo

# 4. Test
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"customwebsiteclientdemo","user_id":"user1","message":"What products do you have?"}'
```

### Option B: Train All Once You Have Credentials
Once you have credentials for Shopify, WooCommerce, and Meta:
```bash
# Train all 3 external sources
python training/train_from_shopify.py shopifyclientdemo <url> <token>
python training/train_from_woocommerce.py wooclientdemo <url> <key> <secret>
python training/train_from_meta.py metaclientdemo <url> <token> <catalog>

# Train custom website
cp your_products.xlsx data/clients/customwebsiteclientdemo/products.xlsx
python training/train_from_excel.py customwebsiteclientdemo
```

---

## What You Need to Provide

### For Shopify:
- [ ] Shopify Store URL (e.g., `https://my-store.myshopify.com`)
- [ ] Access Token (from Admin API)

### For WooCommerce:
- [ ] WooCommerce Store URL (your domain)
- [ ] Consumer Key
- [ ] Consumer Secret

### For Meta:
- [ ] Meta Access Token
- [ ] Catalog ID

### For Custom Website:
- [ ] Excel file with products (any format)

---

## Verification After Training

After running each training command, verify it worked:

```bash
# Check if vector store was created
ls -la data/clients/shopifyclientdemo/chroma_db/
ls -la data/clients/wooclientdemo/chroma_db/
ls -la data/clients/metaclientdemo/chroma_db/
ls -la data/clients/customwebsiteclientdemo/chroma_db/

# Should show: chroma.sqlite3, chroma.parquet, uuids.parquet
```

---

## Test Each Client After Training

```bash
# Test Shopify client
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"shopifyclientdemo","user_id":"user1","message":"What products do you have?"}'

# Test WooCommerce client
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"wooclientdemo","user_id":"user1","message":"What products do you have?"}'

# Test Meta client
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"metaclientdemo","user_id":"user1","message":"What products do you have?"}'

# Test Custom client
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"customwebsiteclientdemo","user_id":"user1","message":"What products do you have?"}'
```

---

## Which Should We Do First?

**Recommendation:** Start with **Custom Website (Excel)** because:
1. ✅ No credentials needed
2. ✅ Fastest to test
3. ✅ Shows full functionality
4. ✅ Then do Shopify/WooCommerce/Meta when you have credentials

**Provide your choice:**
- Do you have Excel products ready?
- Do you have Shopify/WooCommerce/Meta credentials?

