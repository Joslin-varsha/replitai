# API Integration Template for Clients

**Share this with clients who want to integrate their custom e-commerce platform**

---

## What You Need to Provide

1. **API Base URL**: `https://your-store.com/api/v1`
2. **API Key**: For authentication (we'll use `Bearer` token)

---

## Endpoints You Need to Implement

All requests will include header: `Authorization: Bearer YOUR_API_KEY`

---

### 1️⃣ Get Order Details
```
GET /orders/{order_id}

Example: GET /orders/12345

Response:
{
  "id": "12345",
  "order_number": "ORD-001", 
  "status": "completed",
  "total": "99.99",
  "currency": "USD",
  "created_at": "2025-11-13T10:00:00Z",
  "items": [
    {
      "name": "Blue T-Shirt",
      "quantity": 2,
      "price": "29.99"
    }
  ]
}
```

---

### 2️⃣ Search Products
```
GET /products/search?q={query}&limit={limit}

Example: GET /products/search?q=shirt&limit=5

Response:
{
  "products": [
    {
      "id": "prod-123",
      "title": "Blue T-Shirt",
      "description": "Classic blue tee",
      "price": "29.99",
      "currency": "USD",
      "in_stock": true,
      "image_url": "https://example.com/image.jpg"
    }
  ]
}
```

---

### 3️⃣ Get Product Details
```
GET /products/{product_id}

Example: GET /products/prod-123

Response:
{
  "id": "prod-123",
  "title": "Blue T-Shirt",
  "description": "Classic blue cotton tee",
  "price": "29.99",
  "currency": "USD",
  "in_stock": true,
  "image_url": "https://example.com/image.jpg"
}
```

---

### 4️⃣ Track Shipment
```
GET /orders/{order_id}/tracking

Example: GET /orders/12345/tracking

Response:
{
  "status": "in_transit",
  "tracking_number": "1Z999AA10123456784",
  "tracking_url": "https://ups.com/track?num=...",
  "carrier": "UPS",
  "estimated_delivery": "2025-11-15"
}
```

---

### 5️⃣ Create Order
```
POST /orders
Content-Type: application/json

Request Body:
{
  "customer": {
    "name": "John Smith",
    "email": "john@example.com",
    "phone": "+1234567890"
  },
  "shipping_address": {
    "address": "123 Main St",
    "city": "New York",
    "zip": "10001",
    "country": "USA"
  },
  "items": [
    {
      "product_id": "prod-123",
      "quantity": 2
    }
  ]
}

Response:
{
  "success": true,
  "id": "12345",
  "order_number": "ORD-001",
  "total": "59.98",
  "message": "Order created successfully"
}
```

---

### 6️⃣ Create Return
```
POST /returns
Content-Type: application/json

Request Body:
{
  "order_id": "12345",
  "reason": "Wrong size",
  "items": ["item-1"]
}

Response:
{
  "success": true,
  "return_id": "RET-12345",
  "status": "pending",
  "message": "Return request submitted"
}
```

---

## Error Responses

Use standard HTTP codes:
- `200`: Success
- `201`: Created
- `400`: Bad Request
- `401`: Unauthorized (invalid API key)
- `404`: Not Found
- `500`: Server Error

Error format:
```json
{
  "error": "Order not found"
}
```

---

## Quick Setup Checklist

- [ ] Implement all 6 endpoints above
- [ ] Generate API key for authentication
- [ ] Test endpoints with tools like Postman
- [ ] Share API URL + API key with us
- [ ] We configure your chatbot
- [ ] Done! Your WhatsApp AI chatbot is live ✅

---

## Optional: Testing Your API

Use curl to test:

```bash
# Test get order
curl -H "Authorization: Bearer YOUR_API_KEY" \
  https://your-store.com/api/v1/orders/12345

# Test search products  
curl -H "Authorization: Bearer YOUR_API_KEY" \
  https://your-store.com/api/v1/products/search?q=shirt&limit=5

# Test create order
curl -X POST -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"customer": {"name": "John"...}}' \
  https://your-store.com/api/v1/orders
```

---

## Questions?

Contact us with:
1. Your API base URL
2. Sample API responses (for testing)
3. Any custom field names or special requirements

We'll handle the rest! 🚀
