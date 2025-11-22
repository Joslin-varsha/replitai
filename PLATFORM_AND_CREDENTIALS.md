# Platform-Aware Client System with Stored Credentials

## Overview

Each client now stores:
- **Platform**: Where it sells (Shopify, WooCommerce, Meta, Custom, etc.)
- **Credentials**: Platform-specific API keys and tokens (stored securely in client registry)

You only provide credentials **once** when creating the client. After that, the system automatically uses them.

---

## Client Structure

```json
{
  "shopify_store_1": {
    "client_id": "shopify_store_1",
    "name": "My Shopify Store",
    "website_url": "https://mystore.myshopify.com",
    "whatsapp_number": "+1-555-0100",
    "ai_model": "openai",
    "platform": "shopify",
    "platform_credentials": {
      "store_url": "https://mystore.myshopify.com",
      "access_token": "shppa_1234567890abcdef"
    },
    "created_at": "2025-11-22T16:49:37.403812",
    "last_crawled": null,
    "database_path": "data/clients/shopify_store_1/conversations.db"
  }
}
```

---

## Creating Clients With Platform + Credentials

### Option 1: Add Client WITHOUT Credentials (For Later Setup)

```bash
python manage_clients.py add shopify_store_1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai
```

**Output:**
```
✓ Client 'shopify_store_1' added successfully!

Client Details:
  - Platform: shopify
  - Credentials: ✗ Not stored
  
Next step: Train the AI agent (need to provide credentials when training)
Run: python training/train_from_shopify.py shopify_store_1 <store_url> <access_token>
```

---

### Option 2: Add Client WITH Credentials (RECOMMENDED)

Store credentials when you create the client:

```bash
python manage_clients.py add-with-creds shopify_store_1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_1234567890abcdef"}'
```

**Output:**
```
✓ Client 'shopify_store_1' added successfully with credentials!

Client Details:
  - Platform: shopify
  - Credentials: ✓ Stored
  
Next step: Train the AI agent (credentials already stored)
Run: python training/train_from_shopify.py shopify_store_1
```

---

## Platform-Specific Setup

### Shopify Client

**Create with credentials:**
```bash
python manage_clients.py add-with-creds shopify_store_1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_YOUR_TOKEN"}'
```

**Get Shopify credentials:**
1. Go to Shopify Admin
2. Apps & Integrations → Apps & sales channels
3. Develop apps → Create an app
4. Choose "Custom App"
5. Under "Admin API access scopes":
   - Check: `read_products`
   - Check: `read_product_listings`
6. Install and copy the **Access Token**
7. Get your **Store URL** from settings

**Train (credentials auto-loaded):**
```bash
python training/train_from_shopify.py shopify_store_1
```

---

### WooCommerce Client

**Create with credentials:**
```bash
python manage_clients.py add-with-creds woo_store_1 "My Store" "https://mystore.com" "+1-555-0100" woocommerce openai '{"site_url":"https://mystore.com","consumer_key":"ck_YOUR_KEY","consumer_secret":"cs_YOUR_SECRET"}'
```

**Get WooCommerce credentials:**
1. Go to WooCommerce Settings → Advanced → REST API
2. Create a new REST API key
3. Set "User" to your admin account
4. Set "Permissions" to "Read"
5. Copy:
   - **Site URL**: Your store URL (e.g., `https://mystore.com`)
   - **Consumer Key**: `ck_...`
   - **Consumer Secret**: `cs_...`

**Train (credentials auto-loaded):**
```bash
python training/train_from_woocommerce.py woo_store_1
```

---

### Meta Commerce Client

**Create with credentials:**
```bash
python manage_clients.py add-with-creds meta_store_1 "My Store" "https://meta.com" "+1-555-0100" meta openai '{"access_token":"YOUR_META_TOKEN","catalog_id":"YOUR_CATALOG_ID"}'
```

**Get Meta credentials:**
1. Go to Meta Business Suite
2. Settings → Business Integrations
3. Create/Select your app
4. Under Catalog Settings:
   - Copy your **Catalog ID**
5. Generate an **Access Token** (long-lived)

**Train (credentials auto-loaded):**
```bash
python training/train_from_meta.py meta_store_1
```

---

### Custom Website Client

**Create client (no credentials needed):**
```bash
python manage_clients.py add custom_store_1 "My Store" "https://mystore.com" "+1-555-0100" custom openai
```

**Place Excel file:**
- Put `products.xlsx` in: `data/clients/custom_store_1/products.xlsx`

**Train:**
```bash
python training/train_from_excel.py custom_store_1
```

---

## List All Clients

See which clients have credentials stored:

```bash
python manage_clients.py list
```

**Output:**
```
=== Registered Clients (4) ===

ID: shopify_store_1
Name: My Shopify Store
Platform: shopify
Credentials: ✓ Stored
...
---

ID: woo_store_1
Name: My WooCommerce Store
Platform: woocommerce
Credentials: ✓ Stored
...
---

ID: custom_store_1
Name: My Custom Store
Platform: custom
Credentials: ✗ Not stored
...
```

---

## Database Structure

Each client gets its own isolated database:

```
data/clients/
├── shopify_store_1/
│   ├── conversations.db          ← Conversations for this client only
│   ├── products.xlsx             ← Training data (for custom)
│   └── chroma_db/                ← Vector store for products
├── woo_store_1/
│   ├── conversations.db
│   └── chroma_db/
├── meta_store_1/
│   ├── conversations.db
│   └── chroma_db/
└── custom_store_1/
    ├── conversations.db
    └── chroma_db/
```

**Complete Isolation:**
- Same user_id in different clients = **completely separate conversations**
- No cross-contamination between clients
- Each client has its own product database

---

## Quick Reference: Complete Setup Flow

### 1. Add Client WITH Credentials

```bash
python manage_clients.py add-with-creds shopify1 "Store Name" "https://store.myshopify.com" "+1234567890" shopify openai '{"store_url":"https://store.myshopify.com","access_token":"shppa_..."}'
```

### 2. Train (Uses Stored Credentials)

```bash
python training/train_from_shopify.py shopify1
```

### 3. Test Chat

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"shopify1","user_id":"user1","message":"What products do you have?"}'
```

### 4. Verify

```bash
# List all clients
python manage_clients.py list

# Check vector store was created
dir data/clients/shopify1/chroma_db/
```

---

## Benefits

✅ **Credentials stored once** - No need to pass them repeatedly  
✅ **Platform identification** - System knows which platform each client uses  
✅ **Easy training** - Run training scripts without credential parameters  
✅ **Secure storage** - Credentials in registry file (can be encrypted later)  
✅ **Multi-tenant ready** - 250+ clients, each with their own platform & credentials  

---

## Examples

### Example 1: Shopify Store

```bash
# Add with credentials
python manage_clients.py add-with-creds shoptastic "Shoptastic Store" "https://shoptastic.myshopify.com" "+1-555-1234" shopify openai '{"store_url":"https://shoptastic.myshopify.com","access_token":"shppa_e23a8f7bc123"}'

# Train (automatic - uses stored credentials)
python training/train_from_shopify.py shoptastic

# Test
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" -d '{"client_id":"shoptastic","user_id":"user1","message":"Show me blue shirts"}'

# Check
python manage_clients.py list
```

### Example 2: WooCommerce Store

```bash
# Add with credentials
python manage_clients.py add-with-creds mycart "My Cart" "https://mycart.com" "+1-555-5678" woocommerce openai '{"site_url":"https://mycart.com","consumer_key":"ck_30cd123abc456","consumer_secret":"cs_987def654321"}'

# Train
python training/train_from_woocommerce.py mycart

# Test
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" -d '{"client_id":"mycart","user_id":"user2","message":"Do you have laptops?"}'
```

### Example 3: Custom Website (Excel)

```bash
# Add client
python manage_clients.py add myshop "My Shop" "https://myshop.com" "+1-555-9999" custom openai

# Place Excel file
# (Create data/clients/myshop/products.xlsx with products)

# Train
python training/train_from_excel.py myshop

# Test
curl -X POST http://localhost:5000/chat -H "Content-Type: application/json" -d '{"client_id":"myshop","user_id":"user3","message":"What do you sell?"}'
```

---

## Troubleshooting

**Q: Where are credentials stored?**
A: In `data/clients.json` - each client has a `platform_credentials` field

**Q: How do I update credentials?**
A: Edit `data/clients.json` directly or remove/re-add the client with new credentials

**Q: Can I add a client without a platform?**
A: Yes - use `python manage_clients.py add` without platform parameter

**Q: Do credentials get passed to WhatsApp?**
A: No - credentials stay in your database. WhatsApp only gets the chat response.

---

## Next: WhatsApp Integration

Once training is complete, hook your `/chat` endpoint to WhatsApp:

```
WhatsApp Message
    ↓
POST /chat (with client_id, user_id, message)
    ↓
AI Response (using trained products + credentials)
    ↓
WhatsApp Reply
```

See `COMPLETE_PROJECT_API_GUIDE.md` for full API details.

