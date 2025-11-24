# Documentation Index

Quick guide to all documentation files.

---

## 🎯 Start Here

### **QUICK_START_GUIDE.md** ⭐
**Best for:** Getting started quickly  
5-minute setup with all essential commands.

---

## 📚 Main Guides

### **replit.md**
Complete project overview including:
- Architecture
- Database schema
- API endpoints
- Setup & configuration
- Query types & examples

### **COMPLETE_PROJECT_API_GUIDE.md**
Detailed API reference with:
- All endpoint documentation
- Request/response examples
- Error handling
- Integration patterns

---

## 🛍️ Platform-Specific Guides

### **SHOPIFY_VS_WOOCOMMERCE_VS_META.md**
Comparison of all platforms:
- Feature comparison table
- Setup for each platform
- Pros and cons
- Decision guide

### **META_SETUP_GUIDE.md**
Complete Meta e-commerce guide:
- Getting Meta credentials
- Creating Meta client
- Training Meta products
- Company info setup
- Troubleshooting

### **COMPANY_INFO_AND_PRODUCTS_GUIDE.md**
Two-section training system:
- Products section (from API)
- Company Info section (from text file)
- Real-world examples
- File structure

---

## 🔧 Training Scripts

```
training/
├── train_from_shopify.py          # Shopify products
├── train_from_woocommerce.py      # WooCommerce products
├── train_from_meta.py             # Meta products
├── train_from_excel.py            # Custom/Excel products
└── train_company_info.py          # Company info from txt file
```

---

## 📖 Guide Selection

### I want to...

| Goal | Read This |
|------|-----------|
| **Get started quickly** | QUICK_START_GUIDE.md |
| **Understand the full system** | replit.md |
| **Call the API** | COMPLETE_PROJECT_API_GUIDE.md |
| **Compare platforms** | SHOPIFY_VS_WOOCOMMERCE_VS_META.md |
| **Set up Meta** | META_SETUP_GUIDE.md |
| **Understand two-section training** | COMPANY_INFO_AND_PRODUCTS_GUIDE.md |
| **Check data isolation** | SAAS_DATA_ISOLATION.md |

---

## ✅ Complete Feature List

| Feature | Platforms | Docs |
|---------|-----------|------|
| Product training | Shopify, WooCommerce, Meta, Excel | SHOPIFY_VS_WOOCOMMERCE_VS_META.md |
| Product search | All | COMPLETE_PROJECT_API_GUIDE.md |
| Order tracking | Shopify ✅, WooCommerce ✅, Meta ⚠️, Excel ⚠️ | replit.md |
| Order creation | All | COMPLETE_PROJECT_API_GUIDE.md |
| Company info | All | COMPANY_INFO_AND_PRODUCTS_GUIDE.md |
| FAQ support | All | COMPANY_INFO_AND_PRODUCTS_GUIDE.md |
| Conversation memory | All | replit.md |
| Per-client isolation | All | SAAS_DATA_ISOLATION.md |
| Multi-tenant | All | replit.md |

---

## 🚀 Setup Timeline

### First Time
1. Read: **QUICK_START_GUIDE.md** (5 min)
2. Run: Setup commands
3. Test: Chat API

### Choose Platform
1. Read: **SHOPIFY_VS_WOOCOMMERCE_VS_META.md** (5 min)
2. Run: Platform-specific setup

### For Your Platform
- **Shopify**: Use QUICK_START_GUIDE.md examples
- **WooCommerce**: Use QUICK_START_GUIDE.md examples
- **Meta**: Read **META_SETUP_GUIDE.md**

### Optional: Company Info
1. Read: **COMPANY_INFO_AND_PRODUCTS_GUIDE.md** (Section 2)
2. Create: `data/clients/{client_id}/company_info.txt`
3. Run: `train_company_info.py`

---

## 📁 Documentation Files

```
Root Documentation:
├── DOCUMENTATION_INDEX.md                  ← You are here!
├── QUICK_START_GUIDE.md                    ⭐ Start here
├── replit.md                               📖 Main guide
├── COMPLETE_PROJECT_API_GUIDE.md           📡 API reference
├── SHOPIFY_VS_WOOCOMMERCE_VS_META.md       🛍️ Platform comparison
├── META_SETUP_GUIDE.md                     📱 Meta guide
├── COMPANY_INFO_AND_PRODUCTS_GUIDE.md      📝 Two-section training
└── SAAS_DATA_ISOLATION.md                  🔒 Security model
```

---

## 🎯 Common Workflows

### I just started - give me 2 minutes
1. Read: QUICK_START_GUIDE.md
2. Run: Setup commands
3. Test: Chat

### I'm on Shopify - what do I do?
1. QUICK_START_GUIDE.md → Section 1
2. QUICK_START_GUIDE.md → Section 2 (optional)
3. Start chatting!

### I'm on Meta - what's different?
1. Read: META_SETUP_GUIDE.md
2. Get Meta credentials
3. Follow Step 2-5 in META_SETUP_GUIDE

### I want to add company info
1. Read: COMPANY_INFO_AND_PRODUCTS_GUIDE.md → Section 2
2. Create company_info.txt
3. Run training

### I need API examples
1. Read: COMPLETE_PROJECT_API_GUIDE.md
2. Copy-paste examples
3. Modify for your needs

---

## ✨ Quick Reference

**Files Created:**
- ✅ QUICK_START_GUIDE.md
- ✅ META_SETUP_GUIDE.md
- ✅ SHOPIFY_VS_WOOCOMMERCE_VS_META.md
- ✅ COMPANY_INFO_AND_PRODUCTS_GUIDE.md
- ✅ Updated replit.md

**Training Scripts:**
- ✅ train_from_shopify.py
- ✅ train_from_woocommerce.py
- ✅ train_from_meta.py
- ✅ train_from_excel.py
- ✅ train_company_info.py (NEW!)

**API Endpoints:**
- ✅ POST /chat
- ✅ POST /train/{client_id}
- ✅ POST /client/create
- ✅ GET /clients
- ✅ GET /api/products

---

**Start with QUICK_START_GUIDE.md → Pick your platform → Follow the guide!** 🚀
