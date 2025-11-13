# Quick Start: 3-Step Client Setup

## 🚀 Add a New Client in 3 Simple Steps

---

## Step 1️⃣: Ask Client for API Details

**Send them this email:** (Choose based on their platform)

📧 **For Shopify:** Use `email_templates/shopify_client.txt`
📧 **For WooCommerce:** Use `email_templates/woocommerce_client.txt`  
📧 **For Custom Platform:** Use `email_templates/custom_platform_client.txt`

**They reply with:**
- Platform type (Shopify/WooCommerce/Custom)
- API URL
- API Key (and Secret if WooCommerce)

---

## Step 2️⃣: Store in System

**Run ONE command:**

```bash
# For Shopify
python setup_config.py set-ecommerce awesome-store shopify \
  https://awesome-store.myshopify.com \
  shpat_abc123xyz

# For WooCommerce  
python setup_config.py set-ecommerce awesome-store woocommerce \
  https://awesome-store.com \
  ck_consumer_key \
  cs_consumer_secret

# For Custom Platform
python setup_config.py set-ecommerce awesome-store custom \
  https://awesome-store.com/api \
  their_api_key
```

**Where does it store?**
→ `data/client_configs.json` ← This file contains all API credentials

---

## Step 3️⃣: Activate & Test

```bash
# Enable features
python setup_config.py enable awesome-store function_calling
python setup_config.py enable awesome-store conversation_memory

# Train AI on their website
python train_client.py awesome-store https://awesome-store.com

# Test it
python test_agentic.py chat awesome-store "+1234567890" "Search for blue shirts"
```

**Done!** ✅ Client is live!

---

## 📁 Where Everything is Stored

```
data/
├── client_configs.json      ← API credentials (Shopify/WooCommerce/Custom)
├── clients.json             ← Client names and websites
├── conversations.db         ← Chat history (SQLite)
└── clients/
    └── awesome-store/
        └── chroma_db/       ← Trained AI knowledge
```

**Main file:** `data/client_configs.json` contains all API keys

---

## 📧 Example Email Exchange

**You send:**
```
Hi John!

To activate your WhatsApp AI chatbot, I need your Shopify store details:
1. Store URL: https://_______.myshopify.com
2. API Token: shpat_________________

Reply with these and we'll have you live in 24 hours!
```

**Client replies:**
```
Hi!
Store: awesome-boutique.myshopify.com
Token: shpat_abc123xyz789

Thanks!
```

**You execute:**
```bash
python setup_config.py set-ecommerce awesome-boutique shopify \
  https://awesome-boutique.myshopify.com \
  shpat_abc123xyz789
```

**Result:**
New entry added to `data/client_configs.json`:
```json
{
  "awesome-boutique": {
    "ecommerce_platform": {
      "platform_type": "shopify",
      "credentials": {
        "api_url": "https://awesome-boutique.myshopify.com",
        "api_key": "shpat_abc123xyz789"
      }
    }
  }
}
```

---

## ✅ Quick Checklist

```
[ ] Send email requesting API details
[ ] Receive client response with credentials
[ ] Run setup command to store credentials
[ ] Enable features (function_calling, memory)
[ ] Train AI on client website
[ ] Test with sample chat
[ ] Client goes live! 🎉
```

**Time per client:** 15-30 minutes

---

## 🔍 View Configuration

```bash
# See what's stored for a client
python setup_config.py show awesome-store

# Output:
{
  "features_enabled": {
    "function_calling": true,
    "conversation_memory": true
  },
  "ecommerce_platform": {
    "platform_type": "shopify",
    "credentials": {
      "api_url": "https://awesome-store.myshopify.com",
      "api_key": "shpat_***"
    }
  }
}
```

---

## 🎯 That's It!

**How to ask:** Email templates in `email_templates/`
**Where stored:** `data/client_configs.json`
**One command:** `python setup_config.py set-ecommerce ...`

Simple! 🚀
