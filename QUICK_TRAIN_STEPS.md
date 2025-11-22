# Quick Training - 3 Steps

## Step 1: Create Your Products File

Your file should be named `products.xlsx` (Excel format) with these columns:

**File: `products.xlsx`**
```
name | description | price | category | sku | variants
Batman Blue T-Shirt | Classic blue shirt | 29.99 | Apparel | BAT001 | S,M,L,XL
Batman Black T-Shirt | Premium black design | 34.99 | Apparel | BAT002 | M,L,XL
Batman Baseball Cap | Adjustable cap | 19.99 | Accessories | BAT003 | One Size
Batman Hoodie | Comfortable hoodie | 49.99 | Apparel | BAT004 | S,M,L,XL,XXL
Batman Poster | Wall decoration | 12.99 | Decor | BAT005 | None
```

**You can:**
- Create in Excel and save as `.xlsx`
- Or download template from online
- Or I can help you create it

---

## Step 2: Train Walmart

Once you have `products.xlsx`, place it in the client folder:

```bash
# Copy your Excel file to the client directory
cp products.xlsx data/clients/walmart/products.xlsx

# Then train
python training/train_from_excel.py walmart
```

**Expected output:**
```
======================================================================
Training AI for walmart from Excel
======================================================================

📂 Excel file: ./data/clients/walmart/products.xlsx

[1/4] Parsing Excel...
  ✓ Products: 5
  ✓ Company info fields: 0
  ✓ FAQs: 0
  ✓ Total product variants: 15

[2/4] Converting to text for embedding...
  ✓ Generated 2500+ characters of text

[3/4] Splitting into chunks...
  ✓ Created 3 chunks

[4/4] Creating vector database...
  ✓ Using OpenAI embeddings
  📊 Storing in: ./data/clients/walmart/chroma_db

✅ Training completed successfully!
```

---

## Step 3: Test Chat

Now your AI knows about Walmart's products!

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"walmart","user_id":"customer1","message":"Do you have Batman shirts?"}'
```

**Expected response:**
```json
{
  "success": true,
  "answer": "Yes! We have several Batman t-shirts available:

1️⃣ Batman Blue T-Shirt - $29.99
   Classic blue shirt with batman logo
   Available sizes: S, M, L, XL

2️⃣ Batman Black T-Shirt - $34.99
   Premium black design with bat symbol
   Available sizes: M, L, XL

Would you like more details about either shirt or would you like to place an order?"
}
```

---

## That's It!

Your chatbot now:
- ✅ Knows your products
- ✅ Can answer customer questions
- ✅ Can help with orders
- ✅ Has complete data isolation per client

---

## Train Target (Same Process)

```bash
# 1. Create target_products.xlsx with Target's products
# 2. Copy to Target folder
cp target_products.xlsx data/clients/target/products.xlsx

# 3. Train Target
python training/train_from_excel.py target

# 4. Test
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"target","user_id":"customer1","message":"What do you sell?"}'
```

---

## Ready?

**Do you have your products file ready, or should I help you create one?**

If you need me to create a sample Excel file with Batman products for Walmart, just say "yes" and I'll do it!

