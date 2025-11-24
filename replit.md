# WhatsApp AI Chatbot - Per-Client Database Architecture

## Overview

This is an **enterprise-ready SaaS chatbot** designed to serve **250+ customers** with complete data isolation. Each customer (client) gets their own database with complete separation of:
- Conversation history (SQLite DB)
- Product vectors (ChromaDB)
- User data (isolated by client_id + user_id)

## User Preferences
- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\jsonchat), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Database structure**: **Per-client databases** (separate DB file per client, not shared)
- **Client management**: Manual pre-registration via `manage_clients.py` script (also supports auto-creation)
- **Documentation**: Single comprehensive guide (COMPLETE_PROJECT_API_GUIDE.md)

## Recent Changes (Session: Nov 24, 2025)

✅ **Order Tracking - Platform API Integration**
- Shopify/WooCommerce orders checked via platform API
- Meta/Custom orders checked from our database only
- No product sources in order tracking responses (fixed bug)

✅ **Product URLs & Images**
- All training scripts now capture product URLs
- All training scripts now capture first product image
- Sources include: `product`, `price`, `vendor`, `url`, `image`, `product_id`

✅ **Order Tracking Detection**
- Automatically detects order tracking requests
- Extracts order ID from multiple formats (#123456, order 123456, just 123456)
- Routes to correct data source (platform API or database)

✅ **Conversation State Tracking**
- System remembers when waiting for order ID
- Prevents follow-up numbers from triggering product search
- Clean conversation flow for order tracking

✅ **Company Info Training (NEW!)**
- New script: `python training/train_company_info.py {client_id}`
- Reads from text file: `data/clients/{client_id}/company_info.txt`
- Train company details, hours, policies, FAQs
- Separate from products (clean two-section approach)
- Update anytime by editing txt file and retraining

## Project Architecture

### Core Files
```
├── api.py                         # FastAPI server (main entry point)
├── chat_controller.py             # RAG router + agentic AI core + order tracking
├── conversation_memory.py         # Per-client SQLite persistence
├── client_config.py               # Client configuration manager
├── client_manager.py              # Client registry + platform/credentials
├── ai_agent.py                    # AI agent wrapper (OpenAI/Gemini)
├── ecommerce_tools.py             # E-commerce tools utilities
├── ecommerce_adapter.py           # Platform routing & order status API
├── manage_clients.py              # CLI tool to pre-register clients WITH platform tracking
├── training/
│   ├── train_from_shopify.py      # Shopify product ingestion (with URLs & images)
│   ├── train_from_woocommerce.py  # WooCommerce product ingestion (with URLs & images)
│   ├── train_from_meta.py         # Meta product ingestion (with URLs & images)
│   └── train_from_excel.py        # Custom Excel ingestion
├── requirements.txt               # Python dependencies
└── replit.md                      # This file
```

### Data Structure
```
data/
├── clients.json                   # Client registry (metadata only)
├── clients/
│   ├── walmart/
│   │   ├── conversations.db       ← Walmart's PRIVATE database
│   │   └── chroma_db/             ← Walmart's product vectors
│   ├── target/
│   │   ├── conversations.db       ← Target's PRIVATE database
│   │   └── chroma_db/             ← Target's product vectors
│   └── ... (250+ more clients)
```

### Training Scripts (Two Sections)
```
training/
├── train_from_shopify.py          # Train products from Shopify API
├── train_from_woocommerce.py      # Train products from WooCommerce API
├── train_from_meta.py             # Train products from Meta API
├── train_from_excel.py            # Train products from Excel file
└── train_company_info.py          # Train company info from txt file (NEW!)
```

### Documentation
```
├── SAAS_DATA_ISOLATION.md         # Enterprise security model
├── CLIENT_AND_DATABASE_SETUP.md   # How clients & databases work
├── PER_CLIENT_DATABASE_GUIDE.md   # Complete reference
├── COMPLETE_PROJECT_API_GUIDE.md  # Full API reference
├── SAAS_QUICK_START.md            # 30-second overview
└── PROJECT_STATUS.md              # Status & verification
```

## Key Features

### ✅ Per-Client Database (Complete Isolation)
- Each client_id gets separate database file at `data/clients/{client_id}/conversations.db`
- Each user_id creates conversation within client's database
- Same user_id in different clients = **completely separate conversations**
- Zero cross-contamination between clients

**Can I Share Databases?**
- ✅ YES! Each client's database is a standalone SQLite file
- ✅ **Share**: Copy `data/clients/{client_id}/conversations.db` anywhere
- ✅ **Backup**: `tar -czf client_backup.tar.gz data/clients/{client_id}/`
- ✅ **Restore**: `tar -xzf client_backup.tar.gz`
- ✅ **Migrate**: Move database files between servers
- ✅ **GDPR Delete**: `rm data/clients/{client_id}/conversations.db` deletes all user data

### ✅ Two Ways to Create Clients

**Option 1: Pre-Register WITH Platform & Credentials (RECOMMENDED for SaaS)**
```bash
python manage_clients.py add-with-creds shopify1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_..."}'
```

**Option 2: Pre-Register WITHOUT Credentials (Add Later)**
```bash
python manage_clients.py add walmart "Walmart Store" "https://walmart.com" "+1-555-0100" openai
```

**Option 3: Auto-Create (Simple)**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"newstore","user_id":"+1-555-0123","message":"hello"}'
# Automatically creates data/clients/newstore/conversations.db
```

### ✅ Simple API (One Endpoint)
```
POST http://localhost:5000/chat

{
  "client_id": "walmart",
  "user_id": "+1-555-0123",
  "message": "Do you have Batman shirts?"
}
```

### ✅ Multi-Tenant Data Isolation
- Database-level enforcement (UNIQUE(client_id, user_id))
- Separate vector stores per client
- Separate conversation contexts per (client_id, user_id) pair
- No global state sharing

### ✅ Scalable to 250+ Customers
- Each customer = separate database file
- Easy to backup per customer
- Easy to delete per customer (GDPR)
- Unlimited users per customer

## API Usage

### Single Endpoint
```
POST http://localhost:5000/chat
```

### Request Format
```json
{
  "client_id": "walmart",
  "user_id": "+1-555-0123",
  "message": "customer message"
}
```

### Response
```json
{
  "success": true,
  "answer": "AI response here",
  "sources": [...],
  "conversation_id": 42
}
```

## Setup & Configuration

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
export OPENAI_API_KEY=sk-...
# or
export GEMINI_API_KEY=AI...
```

### 3. Create Clients WITH Platform & Credentials

**Create Shopify Client:**
```bash
python manage_clients.py add-with-creds shopify1 "My Store" "https://mystore.myshopify.com" "+1-555-0100" shopify openai '{"store_url":"https://mystore.myshopify.com","access_token":"shppa_..."}'
```

**Create WooCommerce Client:**
```bash
python manage_clients.py add-with-creds woo1 "My Store" "https://mystore.com" "+1-555-0100" woocommerce openai '{"site_url":"https://mystore.com","consumer_key":"ck_...","consumer_secret":"cs_..."}'
```

**Create Meta Client:**
```bash
python manage_clients.py add-with-creds meta1 "My Store" "https://meta.com" "+1-555-0100" meta openai '{"access_token":"...","catalog_id":"..."}'
```

**Create Custom Client:**
```bash
python manage_clients.py add custom1 "My Store" "https://mystore.com" "+1-555-0100" custom openai
# Then place products.xlsx in data/clients/custom1/
```

### 4. Start Server
```bash
python api.py
```

Server runs at `http://localhost:5000`

### 5. Train Data
Credentials are automatically loaded from client registry:

```bash
python training/train_from_shopify.py shopify1
python training/train_from_woocommerce.py woo1
python training/train_from_meta.py meta1
python training/train_from_excel.py custom1
```

## Database Details

### Per-Client Database Schema

Each client database has:

**conversations table:**
```sql
CREATE TABLE conversations (
    id INTEGER PRIMARY KEY,
    client_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    summary TEXT,
    last_intent TEXT,
    UNIQUE(client_id, user_id)  ← Enforces isolation!
)
```

**messages table:**
```sql
CREATE TABLE messages (
    id INTEGER PRIMARY KEY,
    conversation_id INTEGER NOT NULL,
    role TEXT,
    content TEXT,
    metadata TEXT,
    created_at TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
)
```

### Example: Same User, Different Clients

User phone: +1-555-0123

**In walmart/conversations.db:**
```
id | client_id | user_id       | summary
1  | walmart   | +1-555-0123   | ...
```

**In target/conversations.db:**
```
id | client_id | user_id       | summary
1  | target    | +1-555-0123   | ...
```

**Completely separate!** ✅

## Query Types

### 1. Product Search
```json
{
  "client_id": "walmart",
  "user_id": "customer_123",
  "message": "Do you have red dresses?"
}
```

### 2. Order Creation
```json
{
  "client_id": "walmart",
  "user_id": "customer_123",
  "message": "Create order. Name: Jane Smith, Email: jane@example.com, Phone: +1-555-0123, Address: 456 Oak Street, City: Los Angeles, State: CA, Zip: 90001"
}
```

### 3. Order Status
```json
{
  "client_id": "walmart",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```

## Client Management Commands

### List all clients:
```bash
python manage_clients.py list
```

### Add a client:
```bash
python manage_clients.py add client_id "Client Name" "website_url" "+phone_number" [ai_model]
```

### Remove a client:
```bash
python manage_clients.py remove client_id
```

## Data Isolation Security

| Layer | Implementation | Strength |
|-------|----------------|----------|
| **Database** | UNIQUE(client_id, user_id) constraint | ⭐⭐⭐ |
| **Storage** | Separate file per client | ⭐⭐⭐ |
| **Application** | Both identifiers required | ⭐⭐⭐ |
| **Vectors** | Separate ChromaDB per client | ⭐⭐⭐ |

## Monitoring & Management

### Check database size:
```bash
du -sh data/clients/*/
```

### View conversation count per client:
```bash
for client in data/clients/*/; do
  count=$(sqlite3 "$client/conversations.db" "SELECT COUNT(*) FROM conversations;" 2>/dev/null || echo "0")
  echo "$(basename $client): $count conversations"
done
```

### Backup a client:
```bash
tar -czf walmart_backup.tar.gz data/clients/walmart/
```

### Delete a user's data (GDPR):
```bash
curl -X DELETE http://localhost:5000/chat/walmart/+1-555-0123
```

## Project Status

✅ **Complete Build with Per-Client Databases**
- Per-client isolated SQLite databases
- Auto-creation support
- Pre-registration via manage_clients.py
- Conversation memory system
- Order tracking
- Multi-platform product training
- Agentic AI capabilities

✅ **Data Isolation Verified**
- Database UNIQUE constraints
- Foreign key relationships
- Separate vector stores
- Complete user isolation

✅ **SaaS Ready**
- Unlimited clients
- Unlimited users per client
- Easy backup/restore
- GDPR-compliant
- Scalable architecture

## Dependencies

### Python Packages (see requirements.txt)
- **FastAPI** - Web framework
- **LangChain** - RAG orchestration
- **ChromaDB** - Vector database
- **OpenAI** - LLM provider
- **Google Gemini** - Alternative LLM
- **Pydantic** - Data validation
- **SQLite3** - Database (built-in)

## Next Steps

1. **Create Clients**
   - Option A: `python manage_clients.py add walmart ...`
   - Option B: Just send first chat request

2. **Test Locally**: Run `python api.py` and send chat requests

3. **Integrate WhatsApp**: Hook `/chat` endpoint to WhatsApp webhook

4. **Train Products** (optional): Run training scripts for product search

5. **Deploy**: Push to production server

## Platform Integration Defaults

### Architecture Pattern (SET IN CODE)
- **Shopify**: Direct API call (training script fetches from Shopify)
- **WooCommerce**: Direct API call (training script fetches from WooCommerce)  
- **Meta**: Backend API call (training script calls YOUR `/api/products`, backend calls Meta)

**Why?**
- Shopify/WooCommerce have public REST APIs → fetch directly
- Meta requires authentication → backend handles it, training script uses backend API

See `data/PLATFORM_DEFAULTS.md` for detailed flow diagrams.

## Support

For complete information, see:
- **data/PLATFORM_DEFAULTS.md** - Architecture & platform flow diagrams (SET DEFAULT)
- **PLATFORM_AND_CREDENTIALS.md** - Platform tracking & credential storage
- **PER_CLIENT_DATABASE_GUIDE.md** - Complete database & client reference
- **COMPLETE_PROJECT_API_GUIDE.md** - Full API endpoints and examples
- **SAAS_QUICK_START.md** - Quick overview
- **CLIENT_AND_DATABASE_SETUP.md** - Client creation options
- **TRAINING_GUIDE.md** - How to train clients
- **COMMANDS_TO_RUN_LOCALLY.md** - Exact commands for your PC

---

**Status: Production-Ready for 250+ Customers with Complete Data Isolation** 🚀
