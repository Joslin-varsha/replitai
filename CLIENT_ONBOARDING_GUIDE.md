# Client Onboarding Guide
## How to Ask for API Details & Where Everything is Stored

---

## 📋 **Step-by-Step Client Onboarding Process**

### **Step 1: Initial Client Contact**

**Email/Message Template to Send to New Client:**

```
Subject: WhatsApp AI Chatbot Setup - Information Needed

Hi [Client Name],

Thanks for choosing our WhatsApp AI Chatbot service! To get your chatbot up and running, 
I need a few details about your e-commerce platform.

Please answer these questions:

1. What e-commerce platform do you use?
   [ ] Shopify
   [ ] WooCommerce  
   [ ] Custom/Other (please specify: _____________)

2. Your store URL: _________________________________

If you selected SHOPIFY:
   - Shopify Store Name: _________________.myshopify.com
   - Admin API Access Token: _______________________________
   - (See attached guide: "How to Get Shopify API Token")

If you selected WOOCOMMERCE:
   - WooCommerce API URL: https://yourstore.com/wp-json/wc/v3
   - Consumer Key: ___________________________________
   - Consumer Secret: _________________________________
   - (See attached guide: "How to Get WooCommerce API Keys")

If you selected CUSTOM/OTHER:
   - API Base URL: ___________________________________
   - API Key/Token: __________________________________
   - (See attached: "Custom API Requirements" for what endpoints you need)

Reply with these details and we'll have your chatbot live within 24 hours!

Best regards,
[Your Name]
```

---

### **Step 2: Receive Client Information**

Client replies with something like:

```
Platform: Shopify
Store Name: awesome-store
API URL: https://awesome-store.myshopify.com
API Token: shpat_abc123xyz789...
```

---

### **Step 3: Store the Information**

You have **3 ways** to store it:

#### **Method 1: Using Setup Script** (Recommended)

```bash
# For Shopify
python setup_config.py set-ecommerce awesome-store shopify \
  https://awesome-store.myshopify.com \
  shpat_abc123xyz789

# For WooCommerce
python setup_config.py set-ecommerce awesome-store woocommerce \
  https://awesome-store.com/wp-json/wc/v3 \
  ck_abc123 \
  cs_xyz789

# For Custom Platform
python setup_config.py set-ecommerce awesome-store custom \
  https://awesome-store.com/api/v1 \
  their_api_key_here
```

#### **Method 2: Manually Edit JSON File**

Edit `data/client_configs.json`:

```json
{
  "awesome-store": {
    "features_enabled": {
      "function_calling": true,
      "conversation_memory": true
    },
    "ecommerce_platform": {
      "platform_type": "shopify",
      "credentials": {
        "api_url": "https://awesome-store.myshopify.com",
        "api_key": "shpat_abc123xyz789",
        "store_name": "awesome-store"
      }
    },
    "ai_settings": {
      "model": "openai",
      "temperature": 0.7
    }
  }
}
```

#### **Method 3: Using Python Code**

```python
from client_config import ClientConfig

config = ClientConfig()

# Set platform and credentials
config.update_config("awesome-store", {"platform_type": "shopify"})
config.set_ecommerce_credentials(
    "awesome-store",
    api_url="https://awesome-store.myshopify.com",
    api_key="shpat_abc123xyz789"
)

# Enable features
config.enable_feature("awesome-store", "function_calling")
config.enable_feature("awesome-store", "conversation_memory")
```

---

## 📁 **Where Everything is Stored**

### **Storage Locations:**

```
your-project/
├── data/
│   ├── clients.json                    # Client database (name, website, etc.)
│   ├── client_configs.json            # API credentials & settings ← MAIN FILE
│   ├── conversations.db               # SQLite: Chat history
│   └── clients/
│       ├── awesome-store/
│       │   └── chroma_db/            # Vector database (trained knowledge)
│       ├── another-client/
│       │   └── chroma_db/
│       └── ...
```

### **1. client_configs.json** (API Credentials & Settings)

**Location:** `data/client_configs.json`

**Contains:**
- E-commerce platform type (Shopify/WooCommerce/Custom)
- API URLs and keys
- Feature toggles (function calling, memory, etc.)
- AI settings (model, temperature)

**Example:**
```json
{
  "client_id": {
    "features_enabled": {
      "function_calling": true,
      "conversation_memory": true
    },
    "ecommerce_platform": {
      "platform_type": "shopify",
      "credentials": {
        "api_url": "https://store.myshopify.com",
        "api_key": "shpat_...",
        "store_name": "store"
      }
    }
  }
}
```

### **2. clients.json** (Client Directory)

**Location:** `data/clients.json`

**Contains:**
- Client name
- Website URL
- Created date
- Metadata

**Example:**
```json
{
  "client_id": {
    "name": "Awesome Store",
    "website": "https://awesome-store.com",
    "created_at": "2025-11-13"
  }
}
```

### **3. conversations.db** (Chat History)

**Location:** `data/conversations.db`

**Contains:** (SQLite database)
- All conversations per client + phone number
- Message history
- Tool execution logs

**Tables:**
- `conversations`: conversation_id, client_id, phone_number, created_at
- `messages`: message_id, conversation_id, role, content, timestamp
- `tool_executions`: execution_id, conversation_id, tool_name, arguments, result

### **4. Vector Database** (Trained Knowledge)

**Location:** `data/clients/{client_id}/chroma_db/`

**Contains:**
- Embedded website content
- Product information
- FAQ knowledge base
- Crawled data from client's website

---

## 🔒 **Security Notes**

### **⚠️ Important: API Keys are Sensitive!**

**Current Setup (MVP):**
- ❌ API keys stored in plain JSON (`client_configs.json`)
- ⚠️ This is OK for development/testing
- ❌ NOT production-ready

**Before Production:**
1. Migrate to encrypted secrets storage
2. Use environment variables per client
3. Or use Replit Secrets (if deploying on Replit)
4. Never commit `client_configs.json` to Git

**Add to `.gitignore`:**
```
data/client_configs.json
data/*.db
data/clients/
```

---

## 🧪 **Verify Client Configuration**

After adding client, test it:

```bash
# View configuration
python setup_config.py show awesome-store

# Test API connection
python test_agentic.py chat awesome-store "+1234567890" "Search for products"

# Check if credentials work
python test_agentic.py chat awesome-store "+1234567890" "What's the status of order #12345?"
```

---

## 📊 **Client Management Commands**

### **View All Clients:**
```bash
python client_manager.py list
```

### **Add New Client:**
```bash
python client_manager.py add awesome-store "Awesome Store" "https://awesome-store.com"
```

### **Train Client's AI:**
```bash
python train_client.py awesome-store https://awesome-store.com
```

### **Enable Features:**
```bash
python setup_config.py enable awesome-store function_calling
python setup_config.py enable awesome-store conversation_memory
```

### **View Client Config:**
```bash
python setup_config.py show awesome-store
```

---

## 📝 **Quick Checklist for Each New Client**

```
[ ] 1. Get platform type (Shopify/WooCommerce/Custom)
[ ] 2. Get API credentials (URL, key, secret)
[ ] 3. Add to clients.json (name, website)
[ ] 4. Add to client_configs.json (credentials, features)
[ ] 5. Train chatbot on their website
[ ] 6. Enable features (function_calling, conversation_memory)
[ ] 7. Test with sample questions
[ ] 8. Test order creation flow
[ ] 9. Verify API calls work
[ ] 10. Go live! ✅
```

**Estimated time per client:** 15-30 minutes

---

## 🚀 **Automated Onboarding Script**

Want to automate? Create `onboard_client.py`:

```python
import sys
from client_manager import ClientManager
from train_client import train_client
from client_config import ClientConfig

def onboard_client(client_id, name, website, platform, api_url, api_key, api_secret=None):
    """Automated client onboarding."""
    
    # Step 1: Add to client database
    manager = ClientManager()
    manager.add_client(client_id, name, website)
    print(f"✓ Added {name} to database")
    
    # Step 2: Set e-commerce credentials
    config = ClientConfig()
    config.update_config(client_id, {"platform_type": platform})
    config.set_ecommerce_credentials(client_id, api_url, api_key, api_secret)
    print(f"✓ Configured {platform} integration")
    
    # Step 3: Enable features
    config.enable_feature(client_id, "function_calling")
    config.enable_feature(client_id, "conversation_memory")
    print(f"✓ Enabled agentic features")
    
    # Step 4: Train AI
    train_client(client_id, website)
    print(f"✓ Trained AI on {website}")
    
    print(f"\n🎉 {name} is now live!")

# Usage:
# python onboard_client.py awesome-store "Awesome Store" \
#   https://awesome-store.com shopify \
#   https://awesome-store.myshopify.com shpat_abc123
```

---

## 💡 **Summary**

### **How to Ask:**
- Send email template requesting platform type + API credentials
- Use attached guides (Shopify/WooCommerce/Custom) to help them

### **Where to Store:**
- `data/client_configs.json` ← Main file with API credentials
- `data/clients.json` ← Client directory
- `data/conversations.db` ← Chat history
- `data/clients/{client_id}/` ← Trained knowledge

### **Quick Command:**
```bash
python setup_config.py set-ecommerce CLIENT_ID PLATFORM API_URL API_KEY
```

**That's it!** New client onboarded in minutes! 🚀
