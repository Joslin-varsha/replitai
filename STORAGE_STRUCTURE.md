# Storage Structure - Where Everything Lives

## 📁 Complete File System Layout

```
your-project/
│
├── 📂 data/                           ← ALL CLIENT DATA HERE
│   │
│   ├── 📄 clients.json                ← Client directory (names, websites)
│   │   {
│   │     "client-id": {
│   │       "name": "Store Name",
│   │       "website_url": "https://...",
│   │       "whatsapp_number": "+1234567890",
│   │       "ai_model": "openai",
│   │       "created_at": "2025-11-13"
│   │     }
│   │   }
│   │
│   ├── 📄 client_configs.json         ← API CREDENTIALS & SETTINGS (MAIN FILE!)
│   │   {
│   │     "client-id": {
│   │       "features_enabled": {
│   │         "function_calling": true,
│   │         "conversation_memory": true
│   │       },
│   │       "ecommerce_platform": {
│   │         "platform_type": "shopify",
│   │         "credentials": {
│   │           "api_url": "https://store.myshopify.com",
│   │           "api_key": "shpat_...",
│   │           "store_name": "store"
│   │         }
│   │       },
│   │       "ai_settings": {
│   │         "model": "openai",
│   │         "temperature": 0.7
│   │       }
│   │     }
│   │   }
│   │
│   ├── 📄 conversations.db           ← SQLite database (chat history)
│   │   Tables:
│   │   - conversations (client_id, phone_number, created_at)
│   │   - messages (conversation_id, role, content, timestamp)
│   │   - tool_executions (tool_name, arguments, result)
│   │
│   └── 📂 clients/                   ← Per-client trained data
│       │
│       ├── 📂 demo/
│       │   └── 📂 chroma_db/        ← Vector database (embedded website content)
│       │       ├── index files
│       │       └── metadata
│       │
│       ├── 📂 awesome-store/
│       │   └── 📂 chroma_db/
│       │
│       └── 📂 another-client/
│           └── 📂 chroma_db/
│
├── 📂 email_templates/               ← Ready-to-send client emails
│   ├── shopify_client.txt
│   ├── woocommerce_client.txt
│   └── custom_platform_client.txt
│
├── 📄 api.py                         ← Main FastAPI server
├── 📄 chat_controller.py             ← Agentic AI orchestrator
├── 📄 ecommerce_adapter.py           ← Platform integrations
├── 📄 ecommerce_tools.py             ← Tool definitions
├── 📄 conversation_memory.py         ← Chat history manager
├── 📄 client_config.py               ← Config file manager
├── 📄 client_manager.py              ← Client CRUD operations
├── 📄 train_client.py                ← Website crawler & trainer
│
└── 📄 setup_config.py                ← Easy configuration CLI
```

---

## 🎯 Where API Credentials Are Stored

### **Primary Storage: `data/client_configs.json`**

This is the **MAIN FILE** where you store all API credentials:

```json
{
  "client-id": {
    "ecommerce_platform": {
      "platform_type": "shopify",  ← or "woocommerce" or "custom"
      "credentials": {
        "api_url": "https://store.myshopify.com",  ← Store URL
        "api_key": "shpat_abc123...",              ← API Token
        "api_secret": "secret_xyz789...",          ← (Optional) Secret
        "store_name": "store"                      ← (Auto-extracted)
      }
    }
  }
}
```

---

## 🔄 Data Flow: From Client Email to Storage

```
1. Client sends email with API details
   ↓
2. You receive:
   - Platform type (Shopify/WooCommerce/Custom)
   - API URL
   - API Key
   - (Optional) API Secret
   ↓
3. You run command:
   python setup_config.py set-ecommerce client-id shopify api-url api-key
   ↓
4. Script updates:
   data/client_configs.json
   ↓
5. System reads config and creates adapter:
   ShopifyAdapter(api_url, api_key)
   ↓
6. Chatbot calls Shopify API automatically
   ✅ Done!
```

---

## 📝 Real Example: Adding a New Shopify Client

### **Client Email:**
```
From: john@awesome-store.com
Subject: Re: WhatsApp AI Setup

Hi!

Here are my Shopify details:
- Store: awesome-boutique.myshopify.com
- API Token: shpat_abc123xyz789def456

Thanks!
John
```

### **You Execute:**
```bash
# Add to client database
python client_manager.py add awesome-boutique \
  "Awesome Boutique" \
  "https://awesome-boutique.myshopify.com"

# Set API credentials
python setup_config.py set-ecommerce awesome-boutique shopify \
  https://awesome-boutique.myshopify.com \
  shpat_abc123xyz789def456

# Enable features
python setup_config.py enable awesome-boutique function_calling
python setup_config.py enable awesome-boutique conversation_memory

# Train AI
python train_client.py awesome-boutique https://awesome-boutique.com
```

### **Result in `data/client_configs.json`:**
```json
{
  "awesome-boutique": {
    "features_enabled": {
      "function_calling": true,
      "conversation_memory": true
    },
    "ecommerce_platform": {
      "platform_type": "shopify",
      "credentials": {
        "api_url": "https://awesome-boutique.myshopify.com",
        "api_key": "shpat_abc123xyz789def456",
        "store_name": "awesome-boutique"
      }
    },
    "ai_settings": {
      "model": "openai",
      "temperature": 0.7
    }
  }
}
```

### **Test It:**
```bash
python test_agentic.py chat awesome-boutique "+1234567890" \
  "What products do you have?"
```

**Done!** ✅ Client is live!

---

## 🔒 Security Considerations

### **⚠️ Current Status:**
- API keys stored in **plain text** in `client_configs.json`
- **OK for development/testing**
- **NOT production-ready**

### **Add to `.gitignore`:**
```
# Sensitive data
data/client_configs.json
data/conversations.db
data/clients/

# Keep structure but not actual data
!data/.gitkeep
```

### **Before Production:**
1. Encrypt `client_configs.json` with a master key
2. Use environment variables per client
3. Store in secure vault (AWS Secrets Manager, HashiCorp Vault)
4. Implement API key rotation

---

## 📊 Quick Reference

| What | Where | Format |
|------|-------|--------|
| **API Credentials** | `data/client_configs.json` | JSON |
| **Client Info** | `data/clients.json` | JSON |
| **Chat History** | `data/conversations.db` | SQLite |
| **Trained Knowledge** | `data/clients/{id}/chroma_db/` | Vector DB |

---

## 🎯 Commands Cheat Sheet

```bash
# View client config
python setup_config.py show CLIENT_ID

# Add API credentials
python setup_config.py set-ecommerce CLIENT_ID PLATFORM API_URL API_KEY

# Enable features
python setup_config.py enable CLIENT_ID function_calling

# List all clients
python client_manager.py list

# Add new client
python client_manager.py add CLIENT_ID "Name" "https://website.com"

# Train AI
python train_client.py CLIENT_ID https://website.com

# Test chatbot
python test_agentic.py chat CLIENT_ID "+phone" "message"
```

---

## 💡 Summary

**Question:** "How to ask clients for API details?"
**Answer:** Use email templates in `email_templates/` folder

**Question:** "Where is it stored?"
**Answer:** Main file is `data/client_configs.json`

**One-liner setup:**
```bash
python setup_config.py set-ecommerce CLIENT_ID PLATFORM API_URL API_KEY
```

That's it! 🚀
