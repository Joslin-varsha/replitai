# Quick API Reference - Meta Platform

## Single API Endpoint

```
POST http://localhost:5000/chat
```

That's it! All queries go through this ONE endpoint.

---

## Request Format

```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Your query here"
}
```

---

## Types of Queries

### 1. Product Search
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Do you have Batman shirts?"
}
```

**Response:** Products with prices, descriptions, availability

### 2. Multiple Products Search
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Show me all shirts and hoodies"
}
```

**Response:** List of matching products

### 3. Order Status
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```

**Response:** Order details and status

### 4. Product with Variants
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "What sizes available for Batman T-Shirt?"
}
```

**Response:** All variants with prices and stock

### 5. Product Selection
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "I want 2 Batman shirts in medium"
}
```

**Response:** Selected items with total price

### 6. Create Order
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Create order. Name: John Doe, Email: john@example.com, Phone: 555-0123, Address: 123 Main St, City: NYC, State: NY, Zip: 10001"
}
```

**Response:** Order ID and confirmation

---

## Frontend Code (Minimal)

### JavaScript Fetch
```javascript
const response = await fetch('http://localhost:5000/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    client_id: 'meta_shop',
    user_id: 'customer_123',
    message: 'Do you have Batman shirts?'
  })
});

const result = await response.json();
console.log(result.message);    // AI response
console.log(result.products);   // Products (if search)
```

### Axios
```javascript
axios.post('http://localhost:5000/chat', {
  client_id: 'meta_shop',
  user_id: 'customer_123',
  message: 'Do you have Batman shirts?'
}).then(res => {
  console.log(res.data.message);
  console.log(res.data.products);
});
```

### jQuery
```javascript
$.post('http://localhost:5000/chat', {
  client_id: 'meta_shop',
  user_id: 'customer_123',
  message: 'Do you have Batman shirts?'
}, function(result) {
  console.log(result.message);
});
```

---

## Response Format

### Successful Search Response
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "We have Batman shirts available...",
  "products": [
    {
      "id": "1",
      "title": "Batman T-Shirt",
      "price": "$29.99",
      "description": "Classic Batman design"
    }
  ]
}
```

### Successful Order Status Response
```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "Your order #META-2024-9999...",
  "order_status": {
    "order_id": "9999",
    "status": "pending",
    "date": "2024-11-21"
  }
}
```

---

## Error Response
```json
{
  "success": false,
  "error": "Invalid client_id"
}
```

---

## Setup Requirements

✅ Meta database with products synced
✅ `data/client_configs.json` with meta_shop config
✅ FastAPI server running: `python api.py`
✅ OPENAI_API_KEY or GEMINI_API_KEY set

---

## Testing

### cURL
```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"meta_shop","user_id":"user1","message":"Do you have Batman shirts?"}'
```

### Postman
1. Set Method: POST
2. URL: http://localhost:5000/chat
3. Headers: Content-Type: application/json
4. Body (JSON):
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Do you have Batman shirts?"
}
```

---
