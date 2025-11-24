# FAQ & Company Info Training Guide

Train your chatbot with company details and frequently asked questions using our API or command-line tools.

---

## 🚀 Quick Start (3 Options)

### Option 1: Via API (Recommended - Easiest)

```bash
curl -X POST http://localhost:5000/train/shopify_store_1/faq \
  -H "Content-Type: application/json" \
  -d '{
    "company_info": {
      "name": "My Awesome Store",
      "hours": "9am-6pm Mon-Fri, 10am-4pm Sat",
      "phone": "+1-555-0100",
      "email": "support@mystore.com",
      "return_policy": "30-day returns on all items",
      "shipping": "Free shipping over $50, 3-5 business days",
      "payment": "We accept all major credit cards and PayPal"
    },
    "faqs": [
      {
        "question": "How long does shipping take?",
        "answer": "Standard shipping: 3-5 business days. Express shipping: 1-2 business days."
      },
      {
        "question": "What is your return policy?",
        "answer": "You can return items within 30 days of purchase for a full refund, no questions asked."
      },
      {
        "question": "Do you offer international shipping?",
        "answer": "Yes! We ship to most countries. Shipping costs vary by location."
      },
      {
        "question": "What payment methods do you accept?",
        "answer": "We accept Visa, Mastercard, American Express, and PayPal."
      }
    ]
  }'
```

**Response:**
```json
{
  "success": true,
  "client_id": "shopify_store_1",
  "message": "FAQ training started for shopify_store_1. Storing company info and FAQ items."
}
```

---

### Option 2: Via JSON File

**Step 1: Create `data/clients/{client_id}/faq.json`**

```json
{
  "company_info": {
    "name": "My Store",
    "hours": "9am-6pm Mon-Fri",
    "phone": "+1-555-0100",
    "email": "support@mystore.com",
    "return_policy": "30 days",
    "shipping": "Free shipping over $50"
  },
  "faqs": [
    {
      "question": "How long is shipping?",
      "answer": "3-5 business days"
    },
    {
      "question": "Do you offer returns?",
      "answer": "Yes, within 30 days"
    }
  ]
}
```

**Step 2: Run training script**

```bash
python training/train_from_faq.py shopify_store_1
```

---

### Option 3: From Command Line

```bash
python training/train_from_faq.py shopify_store_1 /path/to/faq.json
```

---

## 📋 Supported Company Info Fields

You can include any company information. Common fields:

```json
{
  "company_info": {
    "name": "Business name",
    "address": "Physical address",
    "phone": "Contact number",
    "email": "Support email",
    "website": "Website URL",
    "hours": "Business hours",
    "social_media": "Social media handles",
    "return_policy": "Returns and refunds",
    "shipping": "Shipping information",
    "payment": "Accepted payment methods",
    "warranty": "Warranty information",
    "privacy": "Privacy policy summary",
    "exchange_policy": "Exchange policy",
    "discount_info": "Current promotions",
    "loyalty_program": "Loyalty program details"
  }
}
```

---

## ❓ FAQ Format

Each FAQ item must have `question` and `answer`:

```json
{
  "faqs": [
    {
      "question": "How do I track my order?",
      "answer": "You can track your order using the tracking number sent to your email."
    },
    {
      "question": "Can I change my order?",
      "answer": "Yes, contact us within 1 hour of placing your order to make changes."
    }
  ]
}
```

---

## 🧪 Test It Works

After training, ask your chatbot about company info:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "shopify_store_1",
    "user_id": "+1-555-0123",
    "message": "What are your hours?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "answer": "We are open 9am-6pm Mon-Fri, 10am-4pm Sat",
  "sources": []
}
```

---

## 🔄 Update FAQ Anytime

Just call the training endpoint again with updated data. It will overwrite previous FAQ training:

```bash
curl -X POST http://localhost:5000/train/shopify_store_1/faq \
  -H "Content-Type: application/json" \
  -d '{
    "company_info": { ... },
    "faqs": [ ... ]
  }'
```

---

## 📊 How FAQ Training Works

1. **Convert to Text**: Company info and FAQ Q&A pairs are converted to structured text
2. **Split into Chunks**: Text is split into 500-character chunks with overlap
3. **Create Embeddings**: Each chunk gets an embedding using your AI model (OpenAI/Gemini)
4. **Store in Vector DB**: Embeddings stored in ChromaDB with `type: "faq"` tag
5. **RAG Retrieval**: When customer asks, chatbot searches both:
   - **Products**: If trained from Shopify/WooCommerce/Meta/Excel
   - **FAQ & Company Info**: If trained via this endpoint

---

## 🎯 Real-World Example

**Setup:**
1. Train Shopify products: `python training/train_from_shopify.py shopify_store_1`
2. Train FAQs: See Option 1 above

**Customer Interactions:**

| Question | Source | Answer |
|----------|--------|--------|
| "Do you have red dresses?" | Products | Shows product matches |
| "What are your hours?" | FAQ/Company | "9am-6pm Mon-Fri..." |
| "How long is shipping?" | FAQ | "3-5 business days" |
| "Can I return items?" | FAQ | "Yes, 30 days" |
| "I want to order the red dress" | Products + Order Tool | Helps create order |

---

## ✨ Features

✅ Store unlimited FAQ items  
✅ Store any company information  
✅ Update anytime without retraining products  
✅ Works alongside product training  
✅ Per-client isolation (each client has separate FAQs)  
✅ Background training (API returns immediately)  
✅ No product sources in FAQ responses (clean answers)  

---

## 📁 Files Created

After training, you'll have:

```
data/clients/{client_id}/
├── faq_data.json          ← Saved FAQ data (reference only)
└── chroma_db/             ← Vector database (includes FAQ vectors)
    └── (embedding files)
```

---

## 🚨 Troubleshooting

**Q: FAQ training says "success" but chatbot doesn't answer company questions?**  
A: Wait a few seconds for background training to complete. Then test again.

**Q: Can I have FAQ for multiple clients?**  
A: Yes! Each client has separate FAQs. Call the endpoint for each client_id.

**Q: Does FAQ training affect product training?**  
A: No! FAQ training adds to ChromaDB without affecting products. They coexist.

**Q: Can I train FAQ without training products?**  
A: Yes! Train FAQ alone and chatbot will only know company info. Or train products first.

---

## 📚 Full API Reference

### Train FAQ

```
POST /train/{client_id}/faq
```

**Request:**
```json
{
  "company_info": {
    "field_name": "field_value"
  },
  "faqs": [
    {"question": "...", "answer": "..."}
  ]
}
```

**Response:**
```json
{
  "success": true,
  "client_id": "shopify_store_1",
  "message": "FAQ training started for shopify_store_1..."
}
```

---

That's it! Your chatbot now knows both products AND company information! 🎉
