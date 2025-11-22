# Client & Database Setup Guide

## Two Approaches Explained

### Approach 1: SHARED DATABASE (Current - Simple)
```
ONE conversations.db
├── Client A
│   ├── User 1 → conversation_id: 1
│   └── User 2 → conversation_id: 2
└── Client B
    ├── User 1 → conversation_id: 3
    └── User 2 → conversation_id: 4

Data Isolation: UNIQUE(client_id, user_id) constraint
Pros: Simple, single database
Cons: All data in one file
```

### Approach 2: PER-CLIENT DATABASE (Recommended - Complete Separation)
```
data/clients/
├── client_a/
│   └── conversations.db ← Client A's private database
│       ├── User 1 → conversation_id: 1
│       └── User 2 → conversation_id: 2
├── client_b/
│   └── conversations.db ← Client B's private database
│       ├── User 1 → conversation_id: 1
│       └── User 2 → conversation_id: 2
└── ...

Data Isolation: Physical separation (separate files)
Pros: Complete physical isolation, safer
Cons: Multiple database files
```

---

## Implementation: PER-CLIENT DATABASE (Recommended)

### How It Works

1. **You send client_id + user_id**
   ```json
   {
     "client_id": "walmart",
     "user_id": "+1-555-0123",
     "message": "hello"
   }
   ```

2. **System automatically:**
   - Creates `data/clients/walmart/conversations.db` if not exists
   - Creates conversation for this user
   - Stores messages in walmart's private database

3. **Result:**
   ```
   data/clients/walmart/conversations.db
   ├── conversations table (only walmart's data)
   └── messages table (only walmart's messages)
   
   data/clients/target/conversations.db
   ├── conversations table (only target's data)
   └── messages table (only target's messages)
   ```

---

## What To Send: client_id vs user_id

### client_id (Required)
- **What it is:** Your customer's business/store name
- **Examples:**
  - "walmart" 
  - "target"
  - "myshop_store1"
  - "shopify_account_123"
- **Used for:** Creating separate database per client
- **No spaces:** Use underscores (walmart_store, not "walmart store")
- **Min length:** 1 character

### user_id (Required)
- **What it is:** The WhatsApp user/customer's ID
- **Examples:**
  - "+1-555-0123" (phone number)
  - "user_123"
  - "whatsapp_abc123"
  - Email or username
- **Used for:** Creating separate conversation per user within client's database
- **No spaces:** Use underscores or dashes
- **Min length:** 1 character

---

## How Clients Are Created

### Automatic Creation
You **don't need to create clients beforehand**!

When you make first request:
```bash
curl -X POST http://localhost:5000/chat \
  -d '{
    "client_id": "walmart",
    "user_id": "+1-555-0123",
    "message": "hello"
  }'
```

**System automatically:**
1. Creates `data/clients/walmart/` directory
2. Creates `data/clients/walmart/conversations.db` file
3. Creates conversation table in walmart's database
4. Stores this user's conversation

Next request from same client with different user:
```bash
curl -X POST http://localhost:5000/chat \
  -d '{
    "client_id": "walmart",
    "user_id": "+1-555-0124",  ← Different user
    "message": "hello"
  }'
```

**System:**
1. Uses existing `data/clients/walmart/conversations.db`
2. Creates conversation for new user in walmart's database
3. Keeps separate from other users

---

## Directory Structure After Some Usage

```
data/
├── clients/
│   ├── walmart/
│   │   ├── conversations.db
│   │   │   ├── Conversation 1 (user: +1-555-0123)
│   │   │   ├── Conversation 2 (user: +1-555-0124)
│   │   │   └── Conversation 3 (user: +1-555-0125)
│   │   └── chroma_db/  ← walmart's products (if trained)
│   │
│   ├── target/
│   │   ├── conversations.db
│   │   │   ├── Conversation 1 (user: +1-555-0123)  ← SAME user, DIFFERENT conversation!
│   │   │   └── Conversation 2 (user: +2-666-0200)
│   │   └── chroma_db/  ← target's products
│   │
│   └── ebay/
│       ├── conversations.db
│       └── chroma_db/
│
├── client_configs.json  ← Optional settings per client
└── clients.json         ← Optional registry (auto-created)
```

---

## Example: 250 Customers with Per-Client Databases

```
data/clients/
├── customer_001/conversations.db (has User A, B, C)
├── customer_002/conversations.db (has User A, D, E)
├── customer_003/conversations.db (has User F, G, H)
...
└── customer_250/conversations.db (has User X, Y, Z)

Total: 250 separate database files
Each client has complete data isolation!
```

---

## How to Create Clients: The Simple Way

### Option 1: First Chat Request (Easiest)
```bash
# First request from any client - automatically creates it!
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"newclient","user_id":"user1","message":"hi"}'

# Result: data/clients/newclient/conversations.db created!
```

### Option 2: Manual Registration (Optional)
If you want to register clients first, add to `data/clients.json`:
```json
{
  "clients": [
    {
      "client_id": "walmart",
      "created_at": "2024-11-22",
      "platform": "shopify"
    },
    {
      "client_id": "target",
      "created_at": "2024-11-22",
      "platform": "woocommerce"
    }
  ]
}
```

**But this is optional!** System works fine without pre-registration.

### Option 3: Bulk Import (CSV)
```csv
client_id,platform,contact_email
walmart,shopify,walmart@example.com
target,woocommerce,target@example.com
ebay,custom,ebay@example.com
```

Then load into system (can implement if needed).

---

## What Gets Stored Per Client

### Per Client Database (`data/clients/{client_id}/conversations.db`)
```
conversations table:
├── id (auto-increment per client)
├── user_id
├── created_at
├── conversation_summary
└── last_intent

messages table:
├── id (auto-increment per client)
├── conversation_id
├── role (user/assistant)
├── content
└── metadata

tool_executions table:
├── id (auto-increment per client)
├── conversation_id
├── tool_name
├── arguments
└── result
```

Each client **ONLY has their own data** - zero cross-contamination!

---

## Real Example: Same User, Different Clients

### Customer enters Walmart
```bash
POST /chat
{
  "client_id": "walmart",
  "user_id": "+1-555-0123",
  "message": "Do you have Batman shirts?"
}
```

**File created:**
- `data/clients/walmart/conversations.db`
- Conversation 1: User +1-555-0123

### SAME Customer enters Target
```bash
POST /chat
{
  "client_id": "target",
  "user_id": "+1-555-0123",
  "message": "Do you have Batman shirts?"
}
```

**File created:**
- `data/clients/target/conversations.db`
- Conversation 1: User +1-555-0123 (DIFFERENT conversation!)

### Data Isolation Verified
```
walmart/conversations.db
├── Conversation 1: User +1-555-0123
│   └── Messages about Walmart products

target/conversations.db
├── Conversation 1: User +1-555-0123
    └── Messages about Target products
```

Same phone number, **completely separate conversations** ✅

---

## API Contract: What To Send

### Minimum Required
```json
{
  "client_id": "string (required, unique per customer)",
  "user_id": "string (required, unique per end-user)",
  "message": "string (required, customer's message)"
}
```

### Valid Examples
```json
{
  "client_id": "walmart",
  "user_id": "+1-555-0123",
  "message": "hello"
}

{
  "client_id": "shopify_store_123",
  "user_id": "customer_456",
  "message": "what's the price?"
}

{
  "client_id": "my_business",
  "user_id": "john@example.com",
  "message": "can you help?"
}
```

### Invalid Examples
```json
{
  "client_id": "",              ← Empty!
  "user_id": "+1-555-0123",
  "message": "hello"
}

{
  "client_id": "walmart",
  "user_id": "",                ← Empty!
  "message": "hello"
}

{
  "client_id": "walmart",
  "user_id": "+1-555-0123"
  ← Missing message!
}
```

---

## Summary Table

| Aspect | What To Send | Where It Goes | What Happens |
|--------|--------------|---------------|--------------|
| **client_id** | "walmart" | File: `data/clients/walmart/` | Creates separate folder + DB |
| **user_id** | "+1-555-0123" | Table: conversations | Creates entry in client's DB |
| **message** | "hello" | Table: messages | Stored in client's DB |

---

## Getting Client List

### View All Clients
```bash
ls -la data/clients/
```

Output:
```
data/clients/
├── walmart/              ← Client 1
├── target/               ← Client 2
├── ebay/                 ← Client 3
└── shopify_store1/       ← Client 4
```

### View Clients Programmatically
```python
import os

clients = [d for d in os.listdir('data/clients/') 
           if os.path.isdir(f'data/clients/{d}')]
print(f"Total clients: {len(clients)}")
print(f"Clients: {clients}")
```

### Get Client's Conversations
```bash
# Check how many users in walmart
sqlite3 data/clients/walmart/conversations.db \
  "SELECT user_id FROM conversations;"

# Output:
# +1-555-0123
# +1-555-0124
# +2-666-0200
```

---

## Best Practices

### ✅ DO
1. Use client_id as customer identifier
   ```json
   {"client_id": "customer_123"}
   ```

2. Use user_id as end-user identifier
   ```json
   {"user_id": "+1-555-0123"}
   ```

3. Let system create clients automatically
   ```bash
   # Just send request - it creates client!
   ```

4. Track client_id in your system
   ```python
   # Your backend keeps mapping:
   # customer_id → client_id
   # user_phone → user_id
   ```

### ❌ DON'T
1. Mix up client_id and user_id
   ```json
   {"client_id": "+1-555-0123"} ← Wrong! This is user_id format
   ```

2. Use spaces in identifiers
   ```json
   {"client_id": "my shop"}  ← Wrong! Use: "my_shop"
   ```

3. Share database between clients
   ```
   ✗ All clients in one DB
   ✓ Each client has own DB
   ```

4. Pre-register clients (optional!)
   ```
   ✗ Register clients first
   ✓ Let system auto-create them
   ```

---

## Migration: From Shared DB to Per-Client DB

If you had shared database before, migration is easy:

```python
# This script exports old data to per-client databases
import sqlite3
import os

# Read from old shared database
conn_old = sqlite3.connect('data/conversations_old.db')
cursor = conn_old.cursor()

# Get all conversations
cursor.execute("SELECT * FROM conversations")
rows = cursor.fetchall()

for row in rows:
    conv_id, client_id, user_id, created_at, summary = row
    
    # Create per-client database
    client_dir = f'data/clients/{client_id}'
    os.makedirs(client_dir, exist_ok=True)
    
    # Copy data to client's database
    conn_new = sqlite3.connect(f'{client_dir}/conversations.db')
    # ... copy data ...
    conn_new.close()

print("Migration complete!")
```

---

## Summary

| Aspect | Detail |
|--------|--------|
| **How to create client** | Just send first request! Auto-created |
| **What is client_id** | Your customer's business name/ID |
| **What is user_id** | End-user's WhatsApp/phone number |
| **Where data stored** | `data/clients/{client_id}/conversations.db` |
| **Data isolation** | Each client has separate database file |
| **Total clients** | Unlimited! 250+ supported easily |
| **Per-client users** | Unlimited per client |
| **Pre-registration** | Optional (system auto-creates) |

Ready to use! Just send **client_id + user_id + message** 🚀

