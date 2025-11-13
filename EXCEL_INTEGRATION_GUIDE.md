# Excel Product Catalog Integration Guide

## 🎯 Overview

Upload your product catalog via **Excel template** - perfect for businesses without APIs or with custom platforms!

**Supports:**
- ✅ Multiple attributes (Size, Color, Material, etc.)
- ✅ Attribute-based pricing (different price per variant)
- ✅ Regular price + Sale price
- ✅ Company information
- ✅ FAQs
- ✅ Works alongside Shopify/WooCommerce APIs

---

## 📊 **Excel Template Structure**

The template has **4 sheets:**

### **Sheet 1: Products** (Main catalog)
| Column | Description | Example |
|--------|-------------|---------|
| Product ID | Unique identifier | TSHIRT-001 |
| Title | Product name | Classic Cotton T-Shirt |
| Description | Full description | Comfortable 100% cotton... |
| Base Price | Starting price | 29.99 |
| Sale Price | Discount price (optional) | 24.99 |
| Currency | Currency code | USD |
| Category | Product category | Clothing |
| Image URL | Product image link | https://... |
| In Stock | Is available? | TRUE |
| Stock Quantity | Inventory count | 150 |

### **Attributes (Up to 5 attributes per product):**
| Column | Description | Example |
|--------|-------------|---------|
| Attribute 1 Name | First attribute | Size |
| Attribute 1 Values | Comma-separated | Small, Medium, Large, XL |
| Attribute 2 Name | Second attribute | Color |
| Attribute 2 Values | Comma-separated | Red, Blue, Black, White |

### **Attribute Pricing** (Price adjustments):
| Column | Description | Example |
|--------|-------------|---------|
| Size Small Price | Adjustment for Small | 0 |
| Size Medium Price | Adjustment for Medium | 0 |
| Size Large Price | Adjustment for Large | +2 |
| Size XL Price | Adjustment for XL | +5 |
| Color Red Price | Adjustment for Red | 0 |
| Color White Price | Adjustment for White | +2 |

**How it works:**
- Base Price = $29.99
- Size XL (+$5) + Color White (+$2) = **$36.99**

---

### **Sheet 2: Company Info**
| Field | Value |
|-------|-------|
| Company Name | Awesome Store Inc. |
| Phone | +1-555-0123 |
| Email | support@store.com |
| Return Policy | 30-day money back... |
| Shipping Info | Free shipping over $50... |

---

### **Sheet 3: FAQs**
| Question | Answer |
|----------|--------|
| Do you ship internationally? | Yes, we ship to 50+ countries... |
| What payment methods? | Visa, Mastercard, PayPal... |

---

### **Sheet 4: Instructions**
Contains help text for filling the template.

---

## 🚀 **Quick Start**

### **Step 1: Generate Template**
```bash
python create_excel_template.py Product_Catalog_Template.xlsx
```

**Result:** Excel file with examples ready to customize

---

### **Step 2: Fill Your Data**

Open `Product_Catalog_Template.xlsx` and:
1. Replace example products with your products
2. Add your company information
3. Add your FAQs
4. Save the file

**Tips:**
- Keep Product IDs unique (e.g., PROD-001, PROD-002)
- Use comma separation for attribute values
- Price adjustments can be 0, positive, or negative
- Leave Sale Price blank if no sale

---

### **Step 3: Upload to Client Folder**

```bash
# Create client folder if doesn't exist
mkdir -p data/clients/your-client-id

# Copy Excel file
cp Your_Products.xlsx data/clients/your-client-id/products.xlsx
```

---

### **Step 4: Parse and Train**

```bash
# Parse Excel to JSON
python excel_parser.py data/clients/your-client-id/products.xlsx \
  data/clients/your-client-id/excel_data.json

# Train AI with Excel data
python train_from_excel.py your-client-id
```

---

## 📝 **Real Example:**

### **Excel Input:**

**Products Sheet:**
| Product ID | Title | Base Price | Attribute 1 Name | Attribute 1 Values | Size Small Price | Size Large Price |
|------------|-------|------------|------------------|--------------------|------------------|------------------|
| TEE-001 | Blue T-Shirt | 29.99 | Size | Small, Medium, Large | 0 | 5 |

**Result - AI Understanding:**
```
Product: Blue T-Shirt
- Small: $29.99 (base + 0)
- Medium: $29.99 (base + 0)
- Large: $34.99 (base + 5)
```

When customer asks: "How much is the Large Blue T-Shirt?"
AI responds: "$34.99"

---

## 🔧 **Pricing Logic Examples**

### **Example 1: Size-Based Pricing**
```
Base: $50
Small: +0 = $50
Medium: +0 = $50
Large: +5 = $55
XL: +10 = $60
```

### **Example 2: Multiple Attributes**
```
Base: $100
Size Small (+0) + Color Blue (+0) = $100
Size Large (+10) + Color Red (+5) = $115
```

### **Example 3: Negative Adjustments**
```
Base: $80
Size XS: -10 = $70 (clearance pricing)
Size Regular: +0 = $80
```

---

## 🎨 **Customer Conversation Example**

```
Customer: "I want the Blue T-Shirt in Large"

AI: "Great choice! The Blue T-Shirt in Large is $34.99. 
     Would you like to order it?"

Customer: "Yes"

AI: "Perfect! To complete your order, I'll need:
     - Your full name
     - Email address
     - Phone number
     - Shipping address"

[Collects details conversationally]

AI: "Order confirmed! Your Blue T-Shirt (Large) for $34.99 
     will ship to [address]. Order #12345."
```

**The AI automatically:**
- ✅ Knows all variants and prices
- ✅ Searches products from Excel
- ✅ Calculates correct price based on attributes
- ✅ Handles order creation

---

## 🔄 **Update Workflow**

When client updates their catalog:

```bash
# 1. Client sends updated Excel file
# 2. You replace the old file
cp New_Products.xlsx data/clients/client-id/products.xlsx

# 3. Re-parse
python excel_parser.py data/clients/client-id/products.xlsx \
  data/clients/client-id/excel_data.json

# 4. Re-train AI
python train_from_excel.py client-id

# 5. Done! AI updated in minutes
```

---

## 💡 **When to Use Excel vs API**

### **Use Excel When:**
- ✅ Client has small/medium catalog (< 1000 products)
- ✅ No e-commerce platform or custom platform
- ✅ Client wants full control over data
- ✅ Fast setup needed (10 minutes)
- ✅ Client is non-technical

### **Use API When:**
- ✅ Client has Shopify/WooCommerce
- ✅ Large catalog (1000+ products)
- ✅ Real-time inventory sync needed
- ✅ Client is technical

### **Hybrid Approach:**
- ✅ API for product catalog (automatic sync)
- ✅ Excel for FAQs and policies
- ✅ Best of both worlds!

---

## 📂 **File Structure**

```
data/clients/client-id/
├── products.xlsx           ← Original Excel file
├── excel_data.json        ← Parsed JSON data
└── chroma_db/             ← Vector database (AI training)
```

---

## 🧪 **Testing**

```bash
# Test parser
python excel_parser.py Product_Catalog_Template.xlsx

# Test with AI
python test_agentic.py chat client-id "+1234567890" \
  "What's the price of the Blue T-Shirt in Large?"

# Expected: AI responds with $34.99
```

---

## ✅ **Advantages**

| Feature | Excel | API |
|---------|-------|-----|
| Setup Time | 10 min | 1 hour |
| Technical Knowledge | None | Medium |
| Works for Any Platform | ✅ Yes | Shopify/WooCommerce only |
| Client Control | ✅ Full | Limited |
| Real-time Sync | Manual | ✅ Automatic |
| Attribute Pricing | ✅ Yes | ✅ Yes |
| Supports 250+ clients | ✅ Yes | ✅ Yes |

---

## 🎯 **Summary**

**Excel Integration:**
1. Generate template: `python create_excel_template.py`
2. Client fills it out
3. Upload to `data/clients/client-id/`
4. Parse and train: `python train_from_excel.py client-id`
5. Done! ✅

**Perfect for:**
- Non-technical clients
- Custom platforms
- Quick onboarding
- Full data control

**Your complete system now supports:**
- ✅ Shopify (API)
- ✅ WooCommerce (API)
- ✅ Custom platforms (Excel)
- ✅ Any combination!

🚀 **Scalable solution for all 250+ clients!**
