# Training Guide: Two Separate Sections

Your chatbot has **two training sections**:

1. **PRODUCTS** - Get from your platform API (Shopify, WooCommerce, Meta, Excel)
2. **COMPANY INFO** - Add via text file (hours, policies, FAQs, etc.)

---

## Section 1: PRODUCTS (From API)

### How to Train Products

**Option A: Shopify**
```bash
python training/train_from_shopify.py shopify_store_1
```

**Option B: WooCommerce**
```bash
python training/train_from_woocommerce.py woo_store_1
```

**Option C: Meta**
```bash
python training/train_from_meta.py meta_store_1
```

**Option D: Custom (Excel)**
```bash
# Place products.xlsx in: data/clients/custom_store_1/
python training/train_from_excel.py custom_store_1
```

### What Gets Trained
- Product names
- Product descriptions
- Prices
- Product URLs
- Product images

---

## Section 2: COMPANY INFO (From Text File)

### Step 1: Create Text File

Create: `data/clients/{client_id}/company_info.txt`

Example:
```
COMPANY INFORMATION
Name: My Store
Hours: 9am-6pm Mon-Fri, 10am-4pm Sat
Phone: +1-555-0100
Email: support@mystore.com
Website: https://mystore.com
Return Policy: 30-day returns on all items
Shipping: Free shipping over $50, 3-5 business days
Payment: We accept all major credit cards and PayPal

FREQUENTLY ASKED QUESTIONS

Q: How long does shipping take?
A: Standard shipping: 3-5 business days. Express shipping: 1-2 business days.

Q: What is your return policy?
A: You can return items within 30 days for a full refund, no questions asked.

Q: Do you offer international shipping?
A: Yes! We ship to most countries. Shipping costs vary by location.

Q: Can I change my order?
A: Contact us within 1 hour of placing your order to make changes.
```

### Step 2: Train Company Info

```bash
python training/train_company_info.py shopify_store_1
```

**That's it!** Your chatbot now knows company info.

### Update Anytime

Just edit the text file and run training again:
```bash
python training/train_company_info.py shopify_store_1
```

---

## 🧪 Test Both Sections

### Test Product Search
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+1-555-0123",
    "message": "Do you have red dresses?"
  }'
```

**Expected:** Shows products matching "red dresses"

---

### Test Company Info
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+1-555-0123",
    "message": "What are your hours?"
  }'
```

**Expected:** Shows "9am-6pm Mon-Fri, 10am-4pm Sat"

---

### Test FAQ
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+1-555-0123",
    "message": "How long is shipping?"
  }'
```

**Expected:** Shows "Standard shipping: 3-5 business days..."

---

## 📊 Real-World Example

**Step 1: Create Client**
```bash
python manage_clients.py add-with-creds shopify_store_1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_..."}'
```

**Step 2: Create company_info.txt**
```
data/clients/shopify_store_1/company_info.txt
```

**Step 3: Train Products**
```bash
python training/train_from_shopify.py shopify_store_1
```

**Step 4: Train Company Info**
```bash
python training/train_company_info.py shopify_store_1
```

**Step 5: Test**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"shopify_store_1","user_id":"+1-555-0123","message":"What are your hours?"}'
```

---

## 📁 Directory Structure

After training both sections:

```
data/clients/shopify_store_1/
├── conversations.db              # User conversations
├── company_info.txt              # Your text file
├── company_info_metadata.json    # Metadata
├── products.xlsx                 # (if using Excel)
├── excel_data.json               # (if using Excel)
└── chroma_db/                    # Vector database
    ├── products vectors          # From Shopify/Excel
    └── company info vectors      # From company_info.txt
```

---

## 💡 Tips

✅ **Train products once**, company info anytime  
✅ **Edit company_info.txt** and retrain to update  
✅ **Both sections work together** - products + company info  
✅ **Per-client** - each client has separate products and company info  

---

## 🔄 Update Company Info Anytime

1. Edit `data/clients/{client_id}/company_info.txt`
2. Run: `python training/train_company_info.py {client_id}`
3. Done! Changes live immediately.

---

**That's it! Simple two-section training.** 🎉

