# Per-Client Database Guide

## Overview

Your SaaS system uses **per-client databases** for complete data isolation:

```
data/clients/
├── walmart/
│   ├── conversations.db  ← Walmart's private database
│   └── chroma_db/        ← Walmart's product vectors
│
├── target/
│   ├── conversations.db  ← Target's private database
│   └── chroma_db/        ← Target's product vectors
│
└── ... (250+ more clients)
```

**Key Benefits:**
- ✅ Complete physical separation (separate files)
- ✅ No cross-client data contamination
- ✅ Easy backup per client
- ✅ Easy GDPR deletion per client
- ✅ Scalable to thousands of clients

---

## Two Ways to Create Clients

### Method 1: Pre-Registration (Recommended for SaaS)

Pre-register clients before they start using the system:

```bash
python manage_clients.py add walmart "Walmart Store" "https://walmart.com" "+1-555-0100" openai
```

**What happens:**
1. Client registered in `data/clients.json`
2. Directory created: `data/clients/walmart/`
3. Ready to start receiving messages

**Then on first chat:**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"walmart","user_id":"+1-555-0123","message":"hello"}'
```

**Result:**
- Database `data/clients/walmart/conversations.db` created
- User conversation stored

### Method 2: Auto-Creation (Simpler, Works Without Pre-Registration)

Just send a chat message - system creates the client automatically:

```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"newstore","user_id":"+1-555-0123","message":"hello"}'
```

**What happens:**
1. Directory created: `data/clients/newstore/`
2. Database created: `data/clients/newstore/conversations.db`
3. Conversation stored

**Note:** Client is NOT in `clients.json` registry (optional feature)

---

## Managing Clients

### Add a Client (Pre-Registration)

```bash
python manage_clients.py add CLIENT_ID "Client Name" "website_url" "+phone_number" [ai_model]
```

**Examples:**
```bash
# Walmart with OpenAI
python manage_clients.py add walmart "Walmart Store" "https://walmart.com" "+1-555-0100" openai

# Target with Gemini
python manage_clients.py add target "Target Store" "https://target.com" "+1-555-0200" gemini

# Local store
python manage_clients.py add local_shop "Local Shop" "https://localshop.com" "+1-555-0300"
```

### List All Registered Clients

```bash
python manage_clients.py list
```

**Output:**
```
=== Registered Clients (2) ===

ID: walmart
Name: Walmart Store
Website: https://walmart.com
WhatsApp: +1-555-0100
AI Model: openai
Database: data/clients/walmart/conversations.db
Last Crawled: Never
--------------------------------------------------
ID: target
Name: Target Store
Website: https://target.com
WhatsApp: +1-555-0200
AI Model: openai
Database: data/clients/target/conversations.db
Last Crawled: Never
--------------------------------------------------
```

### Remove a Client

```bash
python manage_clients.py remove walmart
```

**Important:** This removes from registry but keeps the database file (preserves conversation history).

To completely delete:
```bash
rm -rf data/clients/walmart/
```

---

## Data Structure per Client

### For Client "walmart":

```
data/clients/walmart/
├── conversations.db          ← SQLite database
│   ├── conversations table   ← All users' conversations
│   ├── messages table        ← All messages (user + assistant)
│   └── tool_executions table ← Tool calls logged
│
└── chroma_db/                ← Vector store for product search
    ├── (vector metadata)
    └── (embeddings)
```

### Conversations Table Schema (per client)

```sql
CREATE TABLE conversations (
    id INTEGER PRIMARY KEY,
    client_id TEXT,           ← Always "walmart" for this DB
    user_id TEXT,             ← Customer phone/ID
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    summary TEXT,
    last_intent TEXT
)
```

**Example data in walmart's DB:**
```
id | client_id | user_id       | summary | created_at
1  | walmart   | +1-555-0123   | ...     | 2024-11-22
2  | walmart   | +1-555-0124   | ...     | 2024-11-22
3  | walmart   | +1-555-0125   | ...     | 2024-11-22
```

---

## Chat Request Format

### Same request works for all clients:

```json
{
  "client_id": "store_identifier",
  "user_id": "customer_id_or_phone",
  "message": "customer message"
}
```

### Examples:

**Walmart Client:**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"walmart","user_id":"+1-555-0123","message":"Do you have Batman shirts?"}'
```

**Target Client (same user!):**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"target","user_id":"+1-555-0123","message":"Do you have Batman shirts?"}'
```

**Result:**
- Different conversations (separate databases)
- Different products (separate vector stores)
- Different histories

---

## Real Example: WhatsApp Integration

User +1-555-0123 contacts different businesses via WhatsApp:

### Contact 1: Walmart

```python
# Your WhatsApp webhook receives:
{
  "from": "+1-555-0123",
  "body": "Do you have Batman shirts?"
}

# You call your chatbot:
requests.post("http://localhost:5000/chat", json={
    "client_id": "walmart",        ← Your customer ID
    "user_id": "+1-555-0123",      ← From WhatsApp
    "message": "Do you have Batman shirts?"
})

# Chatbot stores in:
# data/clients/walmart/conversations.db
# Conversation ID: 1
```

### Contact 2: Target (Same User!)

```python
# Your WhatsApp webhook receives:
{
  "from": "+1-555-0123",  ← SAME PHONE
  "body": "Do you have Batman shirts?"
}

# You call your chatbot:
requests.post("http://localhost:5000/chat", json={
    "client_id": "target",         ← DIFFERENT customer
    "user_id": "+1-555-0123",      ← SAME phone
    "message": "Do you have Batman shirts?"
})

# Chatbot stores in:
# data/clients/target/conversations.db
# Conversation ID: 1 (different database!)
```

**Result:**
- Same user phone (+1-555-0123)
- **Completely separate conversations**
- **Completely separate message histories**
- **Completely separate product searches**

---

## Database Queries

### Check how many users a client has:

```bash
sqlite3 data/clients/walmart/conversations.db \
  "SELECT COUNT(DISTINCT user_id) FROM conversations;"

# Output: 42 (42 different WhatsApp users)
```

### List all users in walmart:

```bash
sqlite3 data/clients/walmart/conversations.db \
  "SELECT DISTINCT user_id FROM conversations ORDER BY user_id;"

# Output:
# +1-555-0100
# +1-555-0101
# +1-555-0102
# ...
```

### Get conversation count per client:

```bash
for client in data/clients/*/; do
  count=$(sqlite3 "$client/conversations.db" "SELECT COUNT(*) FROM conversations;" 2>/dev/null)
  echo "$(basename $client): $count conversations"
done
```

### See message history for one user in walmart:

```bash
sqlite3 data/clients/walmart/conversations.db << EOF
SELECT m.role, m.content, m.created_at
FROM messages m
JOIN conversations c ON m.conversation_id = c.id
WHERE c.user_id = '+1-555-0123'
ORDER BY m.created_at DESC
LIMIT 10;
EOF
```

---

## Backup & Restore

### Backup all client data:

```bash
tar -czf clients_backup_$(date +%Y%m%d).tar.gz data/clients/
```

### Backup single client:

```bash
tar -czf walmart_backup.tar.gz data/clients/walmart/
```

### Restore:

```bash
tar -xzf clients_backup_20241122.tar.gz
```

---

## GDPR: Delete User Data

### Delete one user from one client:

```bash
# Using API
curl -X DELETE http://localhost:5000/chat/walmart/+1-555-0123

# Result: All conversations & messages for (walmart, +1-555-0123) deleted
```

### Delete using SQL (if needed):

```bash
sqlite3 data/clients/walmart/conversations.db << EOF
DELETE FROM messages 
WHERE conversation_id IN (
  SELECT id FROM conversations 
  WHERE user_id = '+1-555-0123'
);
DELETE FROM conversations 
WHERE user_id = '+1-555-0123';
EOF
```

### Delete entire client (last resort):

```bash
# Remove from registry
python manage_clients.py remove walmart

# Delete database
rm -rf data/clients/walmart/
```

---

## Monitoring & Health

### Check if client has data:

```bash
ls -lah data/clients/walmart/conversations.db
```

### Check database size:

```bash
du -sh data/clients/*/
```

### Count total conversations across all clients:

```bash
for client in data/clients/*/; do
  count=$(sqlite3 "$client/conversations.db" "SELECT COUNT(*) FROM conversations;" 2>/dev/null || echo "0")
  echo "$(basename $client): $count"
done | awk '{total+=$2} END {print "Total: " total}'
```

---

## Summary

| Aspect | Per-Client Database |
|--------|-------------------|
| **Location** | `data/clients/{client_id}/conversations.db` |
| **Isolation** | Complete (separate files) |
| **Scalability** | Unlimited clients |
| **Backup** | Easy per-client |
| **GDPR Delete** | Easy per-user |
| **Management** | `manage_clients.py` script |
| **Auto-Create** | Yes (optional pre-registration) |

Ready to serve 250+ clients with complete data separation! 🚀

