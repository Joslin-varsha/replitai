# API Reference - Complete Endpoints Documentation

## ✅ Server Status
- **URL:** `http://localhost:5000` (Development)
- **Status:** Running ✅
- **Framework:** FastAPI
- **Version:** 3.0.0

---

## Endpoints Summary

| Method | Endpoint | Description | Response |
|--------|----------|-------------|----------|
| GET | `/` | API status & info | JSON |
| GET | `/clients` | List all clients | JSON |
| GET | `/client/{client_id}` | Get client details | JSON |
| POST | `/query` | Simple Q&A (RAG) | JSON |
| **POST** | **`/chat`** | **Agentic AI (Memory + Tools)** | **JSON** |
| DELETE | `/chat/{client_id}/{user_id}` | Clear conversation | JSON |

---

## 1. GET `/` - API Status

### Description
Get API status and available features.

### Response (200 OK)
```json
{
  "name": "AI Query API - Agentic",
  "version": "3.0.0",
  "status": "running",
  "features": [
    "conversation_memory",
    "function_calling",
    "ecommerce_tools"
  ],
  "clients": 5
}
```

---

## 2. GET `/clients` - List All Clients

### Description
Get list of all registered clients.

### Response (200 OK)
```json
{
  "success": true,
  "clients": [
    {
      "client_id": "demo_store",
      "name": "Demo Store",
      "platform": "shopify",
      "ai_model": "openai",
      "created_at": "2025-11-21"
    },
    {
      "client_id": "custom_shop",
      "name": "Custom Shop",
      "platform": "custom",
      "ai_model": "gemini",
      "created_at": "2025-11-20"
    }
  ]
}
```

---

## 3. GET `/client/{client_id}` - Get Client Info

### Description
Get detailed information for a specific client.

### Parameters
- `client_id` (string, required): Client identifier

### Example
```
GET /client/demo_store
```

### Response (200 OK)
```json
{
  "success": true,
  "client": {
    "client_id": "demo_store",
    "name": "Demo Store",
    "platform": "shopify",
    "ai_model": "openai",
    "created_at": "2025-11-21",
    "vector_store_path": "data/clients/demo_store"
  }
}
```

### Response (404 Not Found)
```json
{
  "detail": "Client not found"
}
```

---

## 4. POST `/query` - Simple Q&A

### Description
Simple RAG-based question answering (no memory, no function calling).

### Request Body
```json
{
  "client_id": "demo_store",
  "question": "What's your return policy?"
}
```

### Response (200 OK)
```json
{
  "success": true,
  "client_id": "demo_store",
  "question": "What's your return policy?",
  "answer": "We accept returns within 30 days of purchase with original receipt and tags attached.",
  "sources": [
    {
      "page": "policies.html",
      "content": "Return policy text..."
    }
  ]
}
```

### Response (Error)
```json
{
  "success": false,
  "client_id": "demo_store",
  "question": "What's your return policy?",
  "answer": "",
  "sources": [],
  "error": "Client not found or vector store not trained"
}
```

---

## 5. POST `/chat` - Agentic AI (MAIN) ⭐

### Description
Main conversation endpoint with memory and function calling.
- Remembers conversation history (last 10 messages)
- Can call e-commerce tools (search, order, track, etc.)
- Multi-turn conversations

### Request Body
```json
{
  "client_id": "demo_store",
  "user_id": "+1234567890",
  "message": "I need batman shirts"
}
```

### Parameters
- `client_id` (string, required): Client identifier
- `user_id` (string, required): Customer phone/ID (unique per customer)
- `message` (string, required): Customer message

### Response (200 OK - Success)
```json
{
  "success": true,
  "answer": "I found 3 Batman Blue T-Shirts for you:\n\n1️⃣ Batman Classic - $29.99\n2️⃣ Batman Logo - $34.99\n3️⃣ Batman Premium - $39.99\n\nReply with number to choose!",
  "tools_used": [
    {
      "name": "search_products",
      "arguments": {
        "query": "batman shirts",
        "limit": 5
      },
      "result": {
        "success": true,
        "products": [
          {
            "id": "BAT-001",
            "title": "Batman Classic",
            "price": 29.99,
            "description": "Classic logo"
          },
          {
            "id": "BAT-002",
            "title": "Batman Logo",
            "price": 34.99,
            "description": "Large symbol"
          },
          {
            "id": "BAT-003",
            "title": "Batman Premium",
            "price": 39.99,
            "description": "Premium graphics"
          }
        ]
      }
    }
  ],
  "sources": [],
  "conversation_id": 1
}
```

### Response (200 OK - Error)
```json
{
  "success": false,
  "answer": "I apologize, but I encountered an error processing your message.",
  "tools_used": [],
  "sources": [],
  "error": "Vector store not found for client"
}
```

### Tools Available in `/chat`

The AI can call these tools automatically:

#### `search_products`
Search for products.
```json
{
  "name": "search_products",
  "arguments": {
    "query": "batman shirts",
    "limit": 5
  }
}
```

#### `get_product_details`
Get detailed information about a product.
```json
{
  "name": "get_product_details",
  "arguments": {
    "product_id": "BAT-001"
  }
}
```

#### `get_order_status`
Check order status.
```json
{
  "name": "get_order_status",
  "arguments": {
    "order_id": "12345"
  }
}
```

#### `track_shipment`
Track shipment status.
```json
{
  "name": "track_shipment",
  "arguments": {
    "order_id": "12345"
  }
}
```

#### `create_order` (Single Item)
Create order for one product.
```json
{
  "name": "create_order",
  "arguments": {
    "customer_name": "John Doe",
    "customer_email": "john@email.com",
    "customer_phone": "+1-555-0123",
    "shipping_address": "123 Main St",
    "shipping_city": "New York",
    "shipping_zip": "10001",
    "shipping_country": "USA",
    "product_id": "BAT-001",
    "quantity": 1
  }
}
```

#### `create_multi_item_order` (Multiple Items) ⭐ NEW
Create order with multiple products.
```json
{
  "name": "create_multi_item_order",
  "arguments": {
    "customer_name": "Jane Smith",
    "customer_email": "jane@email.com",
    "customer_phone": "+1-555-0456",
    "shipping_address": "456 Park Ave",
    "shipping_city": "Los Angeles",
    "shipping_zip": "90001",
    "shipping_country": "USA",
    "items": [
      {
        "product_id": "BAT-001",
        "quantity": 1,
        "variant": "Large"
      },
      {
        "product_id": "BAT-002",
        "quantity": 1,
        "variant": "XL"
      }
    ]
  }
}
```

#### `create_return`
Initiate a return.
```json
{
  "name": "create_return",
  "arguments": {
    "order_id": "12345",
    "reason": "Item not as described"
  }
}
```

---

## 6. DELETE `/chat/{client_id}/{user_id}` - Clear Conversation

### Description
Clear conversation history for a specific user.

### Parameters
- `client_id` (string, required): Client identifier
- `user_id` (string, required): User/customer identifier

### Example
```
DELETE /chat/demo_store/+1234567890
```

### Response (200 OK)
```json
{
  "success": true,
  "message": "Conversation history cleared"
}
```

### Response (Error)
```json
{
  "success": false,
  "error": "Error clearing conversation"
}
```

---

## Response Format Standards

All API responses follow this format:

### Success Response
```json
{
  "success": true,
  "data": {...}
}
```

### Error Response
```json
{
  "success": false,
  "error": "Error description"
}
```

---

## HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad Request |
| 404 | Not Found |
| 500 | Server Error |

---

## Rate Limiting
No rate limiting currently configured.

## Authentication
None required for development. Add Bearer tokens for production.

## CORS
Enabled for all origins (*)

---

## Testing with cURL

### Test Status
```bash
curl http://localhost:5000/
```

### Test Chat
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "demo",
    "user_id": "+1234567890",
    "message": "I need batman shirts"
  }'
```

### List Clients
```bash
curl http://localhost:5000/clients
```

---

## Complete Integration Example

```javascript
// JavaScript/Node.js example
async function chat(clientId, userId, message) {
  const response = await fetch('http://localhost:5000/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      client_id: clientId,
      user_id: userId,
      message: message
    })
  });
  
  return await response.json();
}

// Usage
const result = await chat('demo_store', '+1234567890', 'I need batman shirts');
console.log(result.answer); // AI response
console.log(result.tools_used); // Tools called
console.log(result.conversation_id); // Conversation ID
```

---

## Summary

✅ **All endpoints return JSON**  
✅ **Message route `/chat` is available and working**  
✅ **All flows documented with complete JSON examples**  
✅ **Ready for WhatsApp integration**
