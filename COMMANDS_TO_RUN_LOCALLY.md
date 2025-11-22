# Commands to Run Locally on Your PC

## Your Local Setup
- **Location:** `D:\replitprojects\jsonchat`
- **Server:** Running at `http://localhost:5000`
- **Clients:** 4 demo clients ready

---

## ✅ READY TO RUN NOW

### Command 1: Train Custom Website Client (No Credentials Needed)

```bash
python training/train_from_excel.py customwebsiteclientdemo
```

**Expected Output:**
```
======================================================================
Training AI for customwebsiteclientdemo from Excel
======================================================================

📂 Excel file: ./data/clients/customwebsiteclientdemo/products.xlsx

[1/4] Parsing Excel...
  ✓ Products: 10
  ✓ Company info fields: 0
  ✓ FAQs: 0
  ✓ Total product variants: 20

[2/4] Converting to text for embedding...
  ✓ Generated 5000+ characters of text

[3/4] Splitting into chunks...
  ✓ Created 5 chunks

[4/4] Creating vector database...
  ✓ Using OpenAI embeddings
  📊 Storing in: ./data/clients/customwebsiteclientdemo/chroma_db

✅ Training completed successfully!
```

---

### Command 2: Test Custom Client Chat

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"customwebsiteclientdemo\",\"user_id\":\"user1\",\"message\":\"What wireless headphones do you have?\"}"
```

**Expected Response:**
```json
{
  "success": true,
  "answer": "We have Wireless Headphones available for $129.99. These are premium bluetooth headphones with noise cancellation, available in Black, White, and Blue. Would you like more details or would you like to place an order?",
  "sources": [],
  "conversation_id": 1
}
```

---

## 🔄 FOR OTHER CLIENTS (When You Have Credentials)

### Command 3: Train Shopify Client

**You need:**
- Store URL: `https://yourstore.myshopify.com`
- Access Token: Get from Shopify Admin

```bash
python training/train_from_shopify.py shopifyclientdemo https://yourstore.myshopify.com your_access_token_here
```

**Example:**
```bash
python training/train_from_shopify.py shopifyclientdemo https://demo-store.myshopify.com shppa_1234567890abcdef
```

---

### Command 4: Train WooCommerce Client

**You need:**
- Store URL: `https://yoursite.com`
- Consumer Key: Get from WooCommerce Settings
- Consumer Secret: Get from WooCommerce Settings

```bash
python training/train_from_woocommerce.py wooclientdemo https://yoursite.com consumer_key_here consumer_secret_here
```

**Example:**
```bash
python training/train_from_woocommerce.py wooclientdemo https://my-store.com ck_1234567890 cs_0987654321
```

---

### Command 5: Train Meta Client

**You need:**
- Meta Access Token
- Catalog ID

```bash
python training/train_from_meta.py metaclientdemo https://graph.instagram.com your_meta_token your_catalog_id
```

**Example:**
```bash
python training/train_from_meta.py metaclientdemo https://graph.instagram.com eaac1234567890 112233445566
```

---

### Command 6: Test Any Trained Client

After training any client:

```bash
# Test Shopify client
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"shopifyclientdemo\",\"user_id\":\"user1\",\"message\":\"What products do you have?\"}"

# Test WooCommerce client
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"wooclientdemo\",\"user_id\":\"user1\",\"message\":\"What products do you have?\"}"

# Test Meta client
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"metaclientdemo\",\"user_id\":\"user1\",\"message\":\"What products do you have?\"}"
```

---

## 📊 Verify Training Worked

After each training command, verify the vector store was created:

```bash
# Check if training created vector database
dir data\clients\customwebsiteclientdemo\chroma_db
dir data\clients\shopifyclientdemo\chroma_db
dir data\clients\wooclientdemo\chroma_db
dir data\clients\metaclientdemo\chroma_db

# Should show files like:
# - chroma.sqlite3
# - chroma.parquet
# - uuids.parquet
```

---

## 🎯 Quick Summary

| Step | Command | Ready? |
|------|---------|--------|
| 1. Train Custom | `python training/train_from_excel.py customwebsiteclientdemo` | ✅ NOW |
| 2. Test Custom | `curl -X POST http://localhost:5000/chat ...` | ✅ NOW |
| 3. Train Shopify | `python training/train_from_shopify.py ...` | ⏳ Need credentials |
| 4. Train WooCommerce | `python training/train_from_woocommerce.py ...` | ⏳ Need credentials |
| 5. Train Meta | `python training/train_from_meta.py ...` | ⏳ Need credentials |

---

## 🚀 START HERE (Run These Commands Now)

Open your terminal/PowerShell on PC and run in order:

```bash
# Step 1: Navigate to your project
cd D:\replitprojects\jsonchat

# Step 2: Start the server (if not running)
python api.py

# Step 3: In another terminal/tab, train the custom client
cd D:\replitprojects\jsonchat
python training/train_from_excel.py customwebsiteclientdemo

# Step 4: Test it works
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d "{\"client_id\":\"customwebsiteclientdemo\",\"user_id\":\"user1\",\"message\":\"What wireless headphones do you have?\"}"
```

**Expected:** AI responds with product information ✅

---

## 📝 Notes

- All commands run on your local PC at `D:\replitprojects\jsonchat`
- Server must be running (port 5000)
- Each client's data is isolated in separate databases
- Training only needs to happen once per client
- Once trained, the AI remembers products permanently

