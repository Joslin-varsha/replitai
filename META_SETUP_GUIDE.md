# Meta E-Commerce Setup Guide

Complete guide to set up and train your chatbot with Meta e-commerce integration.

---

## 📋 Prerequisites

You need:
1. **Meta Catalog ID** - Your product catalog identifier
2. **Meta Access Token** - API authentication token
3. **Client ID** - Your unique store identifier

---

## 🚀 Step 1: Get Meta Credentials

### From Meta Commerce Manager

1. Go to: https://business.facebook.com
2. Select your Business Account
3. Go to **Catalog Manager** (in left sidebar)
4. Find your catalog and note:
   - **Catalog ID** (format: `123456789012345`)
   - **Access Token** (generate from Settings → API Tokens)

---

## 🔧 Step 2: Create Meta Client

### Command

```bash
python manage_clients.py add-with-creds \
  meta_store_1 \
  "My Meta Store" \
  "https://facebook.com/mystore" \
  "+1-555-0100" \
  meta \
  openai \
  '{"access_token":"YOUR_ACCESS_TOKEN","catalog_id":"YOUR_CATALOG_ID"}'
```

### Example

```bash
python manage_clients.py add-with-creds \
  meta_store_1 \
  "My Meta Store" \
  "https://facebook.com/mystore" \
  "+1-555-0100" \
  meta \
  openai \
  '{"access_token":"EAAB5ZBvlABC123XYZ...","catalog_id":"123456789012345"}'
```

### What Each Parameter Means

| Parameter | Example | Purpose |
|-----------|---------|---------|
| `meta_store_1` | Your ID | Unique store identifier |
| `My Meta Store` | Store name | Display name |
| `https://facebook.com/mystore` | Facebook URL | Your Meta shop URL |
| `+1-555-0100` | Phone | Contact number |
| `meta` | Platform | Platform type (fixed) |
| `openai` | AI Model | `openai` or `gemini` |
| `{"access_token":"...","catalog_id":"..."}` | Credentials | Meta API credentials |

---

## 🎓 Step 3: Verify Client Created

```bash
python manage_clients.py list
```

Look for your client in the list.

---

## 📦 Step 4: Train Products from Meta

```bash
python training/train_from_meta.py meta_store_1 http://localhost:5000
```

**What happens:**
1. Script calls your backend API
2. Backend calls Meta Catalog API using your credentials
3. Meta returns products
4. Products are trained in vector database (chroma_db)

**You should see:**
```
================================
Training AI for meta_store_1 from Meta
================================

[1/4] Fetching products from Meta...
  ✓ Received 145 products from API
  ✓ Products: 145

[2/4] Converting to documents...
  ✓ Generated 12500 characters of text

[3/4] Splitting into chunks...
  ✓ Created 28 chunks

[4/4] Creating vector database...
  ✓ Vectors stored in: ./data/clients/meta_store_1/chroma_db

✅ Training Complete!
```

---

## 📝 Step 5: Train Company Info (Optional)

### Create Text File

Create: `data/clients/meta_store_1/company_info.txt`

Example content:
```
COMPANY INFORMATION
Name: My Meta Store
Hours: 9am-6pm Mon-Fri
Phone: +1-555-0100
Email: support@mymetastore.com
Website: https://mymetastore.com
Return Policy: 30-day returns
Shipping: Free over $50

FREQUENTLY ASKED QUESTIONS

Q: How long is shipping?
A: 3-5 business days

Q: Can I return items?
A: Yes, within 30 days
```

### Train Company Info

```bash
python training/train_company_info.py meta_store_1
```

---

## 🧪 Step 6: Test Everything

### Start Server (if not running)

```bash
python api.py
```

### Test 1: Product Search

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "Do you have running shoes?"
  }'
```

**Expected:** Products matching "running shoes"

---

### Test 2: Company Info

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "What are your hours?"
  }'
```

**Expected:** "9am-6pm Mon-Fri"

---

### Test 3: FAQ

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "How long is shipping?"
  }'
```

**Expected:** "3-5 business days"

---

## 🛒 Step 7: Create Orders (Optional)

Your chatbot can now create orders with customer data:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_store_1",
    "user_id": "+1-555-0123",
    "message": "Create order. Name: Jane Smith, Email: jane@example.com, Phone: +1-555-0123, Address: 456 Oak St, City: LA, State: CA, Zip: 90001"
  }'
```

---

## 📊 Data Structure

After setup, your Meta client directory looks like:

```
data/clients/meta_store_1/
├── conversations.db                  ← Chat history
├── company_info.txt                  ← Company details & FAQs
├── company_info_metadata.json        ← Auto-created metadata
├── meta_products_metadata.json       ← Product metadata
└── chroma_db/                        ← Vector database
    ├── products/                     ← Meta products
    └── company_info/                 ← Company info vectors
```

---

## 🔄 Update Products

Your Meta catalog updates automatically. To refresh training:

```bash
python training/train_from_meta.py meta_store_1 http://localhost:5000
```

---

## 🔄 Update Company Info

1. Edit `data/clients/meta_store_1/company_info.txt`
2. Run:
   ```bash
   python training/train_company_info.py meta_store_1
   ```

---

## 🆘 Troubleshooting

### Error: "Client not found"
```
python manage_clients.py list
```
If meta_store_1 not in list, recreate it with Step 2.

### Error: "API Error: Invalid credentials"
- Check your access token (may have expired)
- Check your catalog ID is correct
- Regenerate access token from Meta

### Error: "No products received"
- Verify your Meta catalog has products
- Check access token has Catalog read permissions

### Products not searchable in chat
- Wait 10 seconds after training (background process)
- Test with exact product name
- Check server logs for errors

---

## ✅ Checklist

- [ ] Meta credentials obtained
- [ ] Client created with credentials
- [ ] Products trained from Meta
- [ ] Company info file created
- [ ] Company info trained
- [ ] Product search tested
- [ ] Company info tested
- [ ] FAQ tested

**All set!** Your Meta store chatbot is ready. 🎉

---

## 📚 Related Guides

- See **QUICK_START_GUIDE.md** for general overview
- See **COMPANY_INFO_AND_PRODUCTS_GUIDE.md** for all platforms
- See **COMPLETE_PROJECT_API_GUIDE.md** for API reference
