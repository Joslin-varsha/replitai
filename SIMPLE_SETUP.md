# Simplified Setup - No Configuration Needed!

## That's It! 🎉

Just **3 simple steps**:

### Step 1: Start Server
```bash
python api.py
```

Server runs at: `http://localhost:5000`

---

### Step 2: Train Your Data (Optional but Recommended)

If you have products, train the bot:

```bash
# For your Meta store
python training/train_from_meta.py myshop http://your-backend.com
```

This creates the vector store for product search.

---

### Step 3: Chat! 🚀

Send a message:

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "myshop",
    "user_id": "+1234567890", 
    "message": "Do you have Batman shirts?"
  }'
```

Response:
```json
{
  "success": true,
  "answer": "Yes! We have black Batman shirts, red Batman shirts...",
  "sources": [
    {"product_name": "Black Batman T-Shirt", "price": "$29.99"},
    {"product_name": "Red Batman T-Shirt", "price": "$29.99"}
  ]
}
```

---

## That's Really It!

No configuration files needed. No pre-setup.

- **client_id** = Your business/store name (e.g., "myshop", "walmart", "ebay")
- **user_id** = Customer ID (phone number, WhatsApp ID, whatever you use)
- **message** = Customer's message

The system automatically:
- ✅ Creates client if doesn't exist
- ✅ Remembers conversation history per user
- ✅ Searches products (if trained)
- ✅ Responds with AI

---

## Multiple Clients? No Problem!

Same endpoint, different client_id:

```bash
# Store 1
curl -X POST http://localhost:5000/chat \
  -d '{"client_id": "store1", "user_id": "user_1", "message": "hello"}'

# Store 2  
curl -X POST http://localhost:5000/chat \
  -d '{"client_id": "store2", "user_id": "user_1", "message": "hello"}'

# Same user, different stores - separate conversations!
```

---

## Multiple Users for One Client? No Problem!

Same client_id, different user_id:

```bash
# User 1
curl -X POST http://localhost:5000/chat \
  -d '{"client_id": "myshop", "user_id": "+1111111111", "message": "hello"}'

# User 2
curl -X POST http://localhost:5000/chat \
  -d '{"client_id": "myshop", "user_id": "+2222222222", "message": "hello"}'

# Each user has separate conversation history!
```

---

## WhatsApp Integration Example

```python
# When WhatsApp message comes in:
message = {
    "client_id": "myshop",
    "user_id": message.sender,  # WhatsApp phone number
    "message": message.body
}

response = requests.post(
    "http://localhost:5000/chat",
    json=message
).json()

whatsapp_api.send_message(
    message.sender,
    response["answer"]
)
```

---

## Data Storage

Conversation history saved automatically:
```
data/conversations.db     ← All conversations stored here
```

Clear a conversation if needed:
```bash
curl -X DELETE http://localhost:5000/chat/myshop/+1234567890
```

---

## That's Literally All You Need! 

No clients.json, no configuration, no setup.

Just:
1. Run server
2. (Optional) Train with your data
3. Chat!

Simple. Clean. Done. ✨
