# Quick Start: Two-Section Training

## 🎯 Your Training System Has 2 Sections

### 1️⃣ PRODUCTS (From API)
### 2️⃣ COMPANY INFO (From Text File)

---

## Setup (One Time)

```bash
# 1. Create client
python manage_clients.py add-with-creds shopify_store_1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_..."}'

# 2. Start server
python api.py
```

Server runs at: `http://localhost:5000`

---

## Section 1: Train Products

```bash
python training/train_from_shopify.py shopify_store_1
```

**OR:**
```bash
python training/train_from_woocommerce.py shopify_store_1
python training/train_from_meta.py shopify_store_1
python training/train_from_excel.py shopify_store_1
```

✅ Products are now searchable!

---

## Section 2: Train Company Info

### Step 1: Create File

Create: `data/clients/shopify_store_1/company_info.txt`

Paste this:
```
COMPANY INFORMATION
Name: My Store
Hours: 9am-6pm Mon-Fri, 10am-4pm Sat
Phone: +1-555-0100
Email: support@mystore.com
Website: https://mystore.com
Return Policy: 30-day returns
Shipping: Free over $50, 3-5 days

FREQUENTLY ASKED QUESTIONS

Q: What are your hours?
A: 9am-6pm Mon-Fri, 10am-4pm Sat

Q: How long is shipping?
A: 3-5 business days

Q: Can I return items?
A: Yes, within 30 days for full refund
```

### Step 2: Train

```bash
python training/train_company_info.py shopify_store_1
```

✅ Company info is now searchable!

---

## 🧪 Test Both

### Test Products
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"shopify_store_1","user_id":"+1-555-0123","message":"Do you have red dresses?"}'
```

### Test Company Info
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"shopify_store_1","user_id":"+1-555-0123","message":"What are your hours?"}'
```

### Test FAQ
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"shopify_store_1","user_id":"+1-555-0123","message":"How long is shipping?"}'
```

---

## 📁 File Structure

```
data/clients/shopify_store_1/
├── conversations.db           ← User chats (auto-created)
├── company_info.txt           ← YOU CREATE THIS (edit anytime)
├── company_info_metadata.json ← Auto-created by training
└── chroma_db/                 ← Vector database
    ├── products vectors       ← From Shopify API
    └── company info vectors   ← From company_info.txt
```

---

## 🔄 Update Company Info Anytime

1. Edit `data/clients/shopify_store_1/company_info.txt`
2. Run: `python training/train_company_info.py shopify_store_1`
3. Done! Changes live immediately.

---

## ✅ What Uses Same Database?

**YES - Everything stored in same chroma_db**

- Products from Shopify = `chroma_db/` 
- Company info from txt = `chroma_db/` ← SAME!

When customer asks anything, chatbot searches BOTH products and company info automatically.

---

## 📝 Summary

| Step | Command | Input | Output |
|------|---------|-------|--------|
| 1 | Create client | `add-with-creds` | Client registered |
| 2 | Start server | `python api.py` | Server running |
| 3 | Train products | `train_from_shopify.py` | Products in chroma_db |
| 4 | Create txt file | `company_info.txt` | Text file created |
| 5 | Train company | `train_company_info.py` | Company info in chroma_db |
| 6 | Chat | `POST /chat` | Answers from both sections! |

**All done!** 🎉
