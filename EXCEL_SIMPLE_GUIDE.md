# Simple Excel Product Catalog - Quick Guide

## 📊 **Shopify-Style Format**

**One row = One variant** (with its own price)

---

## 📝 **Excel Template Structure**

### **Products Sheet:**

| Product ID | Title | Variant | Price | Sale Price | Description | Category | SKU | In Stock | Stock |
|------------|-------|---------|-------|------------|-------------|----------|-----|----------|-------|
| TSHIRT-001 | Classic T-Shirt | Small / Red | 29.99 | 24.99 | Cotton t-shirt | Clothing | TS-SM-RD | TRUE | 50 |
| TSHIRT-001 | Classic T-Shirt | Medium / Blue | 29.99 |  | Cotton t-shirt | Clothing | TS-MD-BL | TRUE | 40 |
| TSHIRT-001 | Classic T-Shirt | Large / White | 34.99 |  | Cotton t-shirt | Clothing | TS-LG-WH | TRUE | 30 |

**That's it!** Simple as a spreadsheet.

---

## ✅ **Column Definitions:**

| Column | Required | Description | Example |
|--------|----------|-------------|---------|
| **Product ID** | ✅ Yes | Same for all variants of one product | TSHIRT-001 |
| **Title** | ✅ Yes | Product name (same for all variants) | Classic T-Shirt |
| **Variant** | ✅ Yes | Size, color, or "Default" | Small / Red |
| **Price** | ✅ Yes | Regular price for this variant | 29.99 |
| **Sale Price** | No | Discount price (leave blank if none) | 24.99 |
| **Description** | ✅ Yes | Product description | Comfortable cotton... |
| **Category** | No | Product category | Clothing |
| **SKU** | No | Stock keeping unit | TS-SM-RD |
| **Image URL** | No | Product image link | https://... |
| **In Stock** | No | TRUE or FALSE | TRUE |
| **Stock** | No | Number in stock | 50 |

---

## 🚀 **Quick Start:**

### **1. Generate Template:**
```bash
python create_excel_template.py
```

### **2. Fill Your Products:**
Open `Product_Catalog_Template.xlsx` and:
- Each variant = one row
- Same Product ID for all variants of one product
- Different prices for different variants

### **3. Train AI:**
```bash
python train_from_excel.py your-client-id
```

**Done!** ✅

---

## 💡 **Examples:**

### **Example 1: Product with No Variants**
| Product ID | Title | Variant | Price |
|------------|-------|---------|-------|
| BOOK-001 | Cookbook | Default | 25.00 |

### **Example 2: Product with Size Variants**
| Product ID | Title | Variant | Price |
|------------|-------|---------|-------|
| SHIRT-001 | T-Shirt | Small | 29.99 |
| SHIRT-001 | T-Shirt | Medium | 29.99 |
| SHIRT-001 | T-Shirt | Large | 34.99 |
| SHIRT-001 | T-Shirt | XL | 39.99 |

### **Example 3: Product with Size + Color**
| Product ID | Title | Variant | Price |
|------------|-------|---------|-------|
| POLO-001 | Polo Shirt | Small / Red | 45.00 |
| POLO-001 | Polo Shirt | Small / Blue | 45.00 |
| POLO-001 | Polo Shirt | Large / Red | 50.00 |
| POLO-001 | Polo Shirt | Large / Blue | 50.00 |

**Just like Shopify CSV export!** 🎯

---

## 🎨 **How AI Uses It:**

**Customer:** "What's the price of Large White T-Shirt?"

**AI searches and finds:**
- Product ID: TSHIRT-001
- Variant: Large / White
- Price: $34.99

**AI responds:** "The Large White T-Shirt is $34.99"

---

## ✅ **Advantages:**

- ✅ Simple to understand (like Excel inventory)
- ✅ Easy to edit prices (just change the number)
- ✅ No complex formulas or calculations
- ✅ Works exactly like Shopify CSV
- ✅ Copy-paste friendly

---

## 📂 **Other Sheets:**

### **Company Info:**
| Field | Value |
|-------|-------|
| Company Name | Your Store Name |
| Phone | +1-555-0123 |
| Email | support@store.com |
| Return Policy | 30-day returns... |

### **FAQs:**
| Question | Answer |
|----------|--------|
| Do you ship internationally? | Yes, we ship... |
| What payment methods? | Visa, Mastercard... |

---

## 🎯 **Summary:**

**Old way:** Complex attribute pricing with calculations ❌
**New way:** Simple rows, one variant per row ✅

**Perfect for:**
- Non-technical clients
- Quick catalog setup
- Easy price updates
- Shopify-style familiarity

🚀 **Simple is better!**
