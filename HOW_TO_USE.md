# How to Use Your SaaS Chatbot System

## Quick Start (30 seconds)

### 1. Pre-Register a Client (Optional)
```bash
python manage_clients.py add walmart "Walmart Store" "https://walmart.com" "+1-555-0100"
```

### 2. Send Chat Request
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"walmart","user_id":"+1-555-0123","message":"hello"}'
```

**Done!** System automatically creates:
- `data/clients/walmart/conversations.db` (walmart's private database)
- Stores conversation for user `+1-555-0123`

---

## Key Concepts

### client_id
- **What**: Your customer's business identifier
- **Examples**: "walmart", "target", "myshop"
- **Used for**: Creating separate database per client
- **Database location**: `data/clients/{client_id}/conversations.db`

### user_id
- **What**: Customer's WhatsApp phone or unique ID
- **Examples**: "+1-555-0123", "user_456", "john@example.com"
- **Used for**: Tracking conversations per user within client's database
- **Key point**: Same user_id can have different conversations in different clients!

### message
- **What**: Customer's actual message
- **Example**: "Do you have Batman shirts?"

---

## Real Example: WhatsApp Integration

Your WhatsApp webhook receives a message from phone `+1-555-0123` to your Walmart business account:

```python
# Your WhatsApp webhook
@app.post("/webhook/whatsapp")
async def whatsapp_webhook(data):
    # Extract info
    phone = data['messages'][0]['from']        # +1-555-0123
    message = data['messages'][0]['text']       # "Do you have Batman shirts?"
    business_id = data['business_account_id']   # "walmart"
    
    # Call chatbot
    response = requests.post(
        "http://localhost:5000/chat",
        json={
            "client_id": business_id,    # "walmart"
            "user_id": phone,            # "+1-555-0123"
            "message": message           # "Do you have Batman shirts?"
        }
    ).json()
    
    # Send response back to WhatsApp
    send_whatsapp_message(phone, response['answer'])
```

**What happens inside:**
1. System looks up/creates conversation for (walmart, +1-555-0123)
2. Stores message in `data/clients/walmart/conversations.db`
3. Returns AI response
4. Stores response in same database
5. All data isolated to walmart's database only!

---

## Step-by-Step: 3 Ways to Use

### Way 1: Auto-Create (Simplest)

Just send chat, system creates everything:

```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"newstore","user_id":"user1","message":"hello"}'

# Result: Creates data/clients/newstore/conversations.db automatically
```

**Pros:**
- No setup needed
- Works immediately

**Cons:**
- Client not in registry

### Way 2: Pre-Register Only

Register client first:

```bash
# Step 1: Pre-register
python manage_clients.py add myshop "My Shop" "https://myshop.com" "+1-555-0200"

# Step 2: Send chat (database auto-created)
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"myshop","user_id":"user1","message":"hello"}'
```

**Pros:**
- Client tracked in registry
- Easy to list all clients
- Good for SaaS management

**Cons:**
- One extra step

### Way 3: Full Management

Manage clients using script:

```bash
# List all clients
python manage_clients.py list

# Add client
python manage_clients.py add client1 "Client 1" "https://client1.com" "+555-0300"

# Remove client (keeps database)
python manage_clients.py remove client1
```

---

## API Reference

### POST /chat

**Request:**
```json
{
  "client_id": "string",
  "user_id": "string", 
  "message": "string"
}
```

**Response:**
```json
{
  "success": true,
  "answer": "AI response here",
  "sources": [],
  "conversation_id": 1
}
```

### DELETE /chat/{client_id}/{user_id}

**Delete user's data (GDPR):**
```bash
curl -X DELETE http://localhost:5000/chat/walmart/+1-555-0123
```

---

## Data Isolation Examples

### Example 1: Same User, Different Clients

**Walmart request:**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"walmart","user_id":"+1-555-0123","message":"Sell Batman shirts?"}'
```

**Target request (same phone!):**
```bash
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"target","user_id":"+1-555-0123","message":"Sell Batman shirts?"}'
```

**Databases created:**
- `data/clients/walmart/conversations.db` - conversation for walmart
- `data/clients/target/conversations.db` - conversation for target

**Result:**
- Same user phone
- **Completely separate conversations**
- **Different message histories**
- **Different products searched**
- **Zero cross-contamination** ✅

---

## Testing Locally

### Start server:
```bash
python api.py
```

### Test with curl:
```bash
# Test 1: Simple message
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"test","user_id":"user1","message":"hello"}'

# Test 2: Different client, same user
curl -X POST http://localhost:5000/chat \
  -d '{"client_id":"test2","user_id":"user1","message":"hello"}'

# Test 3: Check databases created
ls -la data/clients/*/conversations.db
```

---

## Monitoring

### List all clients:
```bash
python manage_clients.py list
```

### Check client has data:
```bash
# List databases
ls -lh data/clients/*/conversations.db

# Check how many users
python3 << 'EOF'
import sqlite3
for client in ['walmart', 'target']:
    conn = sqlite3.connect(f'data/clients/{client}/conversations.db')
    count = conn.execute("SELECT COUNT(DISTINCT user_id) FROM conversations").fetchone()[0]
    print(f"{client}: {count} users")
    conn.close()
EOF
```

---

## Common Questions

### Q: Do I need to pre-register clients?
**A:** No! Optional. Use manage_clients.py only for tracking/management.

### Q: Can same user_id talk to different clients?
**A:** Yes! Each has separate conversation history:
- Walmart: User+1-555-0123 → Conversation in walmart DB
- Target: User+1-555-0123 → Conversation in target DB

### Q: How do I delete a user's data?
**A:** Use API:
```bash
curl -X DELETE http://localhost:5000/chat/walmart/+1-555-0123
```

### Q: How do I backup a client?
**A:** Simple:
```bash
tar -czf walmart_backup.tar.gz data/clients/walmart/
```

### Q: How many clients can I have?
**A:** Unlimited! Each gets own database.

---

## Next Steps

1. **Test locally** (you are here)
2. **Integrate with WhatsApp** using the chat endpoint
3. **Train products** (optional):
   ```bash
   python training/train_from_meta.py walmart http://your-backend.com
   ```
4. **Deploy to production** when ready

---

## Files to Know

| File | Purpose |
|------|---------|
| `api.py` | FastAPI server (running now) |
| `manage_clients.py` | Add/list/remove clients |
| `data/clients.json` | Client registry |
| `data/clients/{id}/conversations.db` | Client's database |
| `PER_CLIENT_DATABASE_GUIDE.md` | Complete database guide |
| `SAAS_DATA_ISOLATION.md` | Security details |

That's it! Your SaaS chatbot is ready to serve 250+ customers! 🚀

