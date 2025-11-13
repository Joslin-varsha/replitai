# 🧪 Complete E-commerce Testing Flow Guide

This guide shows how to test the full customer journey with your agentic AI chatbot.

---

## Prerequisites

1. **Server running**: `python api.py`
2. **Shopify configured**: E-commerce credentials set up
3. **Features enabled**: 
   - `function_calling` = enabled
   - `conversation_memory` = enabled

---

## Test Flow 1: General Product Inquiry → Product Search → Details

### Step 1: General Greeting
```bash
python test_agentic.py chat demo "+123456" "Hello! I'm looking for a gift"
```

**Expected:**
- AI responds with greeting and offers to help
- No tools called yet
- Just conversational response

---

### Step 2: Product Search (Triggers search_products tool)
```bash
python test_agentic.py chat demo "+123456" "Do you have any blue t-shirts?"
```

**Expected Console Output:**
```
[TOOL CALL] search_products(query=blue t-shirts, limit=5)
[SHOPIFY API] GET .../products.json?title=blue+t-shirts&limit=5
[SHOPIFY API] Status: 200
[TOOL] Adapter returned: [list of products]
```

**AI Response:**
```
"Yes! We have 3 blue t-shirts available:
1. Classic Blue Tee - $29.99
2. Navy Blue V-Neck - $34.99
3. Sky Blue Cotton Shirt - $24.99
Would you like more details about any of these?"
```

**Tools Used:** `search_products`

---

### Step 3: Get Product Details (Triggers get_product_details tool)
```bash
python test_agentic.py chat demo "+123456" "Tell me more about the Classic Blue Tee"
```

**Expected Console Output:**
```
[TOOL CALL] get_product_details(product_id=12345)
[SHOPIFY API] GET .../products/12345.json
[SHOPIFY API] Status: 200
```

**AI Response:**
```
"The Classic Blue Tee is priced at $29.99.
Description: [product description from Shopify]
Available sizes: S, M, L, XL
In stock: Yes
Would you like to place an order?"
```

**Tools Used:** `get_product_details`

---

## Test Flow 2: Order Status & Tracking

### Step 1: Check Order Status (Triggers get_order_status tool)
```bash
python test_agentic.py chat demo "+987654" "What's the status of my order #5738289152?"
```

**Note:** Use a REAL order ID from your Shopify admin!

**Expected Console Output:**
```
[TOOL CALL] get_order_status(order_id=5738289152)
[SHOPIFY API] GET .../orders/5738289152.json
[SHOPIFY API] Status: 200
[SHOPIFY API] Full Response:
{
  "order": {
    "id": 5738289152,
    "name": "#1001",
    "financial_status": "paid",
    "fulfillment_status": "fulfilled",
    "total_price": "99.99",
    "created_at": "2024-01-15T10:30:00Z",
    "line_items": [...]
  }
}
```

**AI Response:**
```
"Your order #1001 was placed on January 15th, 2024.
Status: Paid and Fulfilled
Total: $99.99
Items: [list of items]
Would you like tracking information?"
```

**Tools Used:** `get_order_status`

---

### Step 2: Get Tracking Info (Triggers track_shipment tool)
```bash
python test_agentic.py chat demo "+987654" "Yes, please give me the tracking number"
```

**Expected Console Output:**
```
[TOOL CALL] track_shipment(order_id=5738289152)
[SHOPIFY API] GET .../orders/5738289152.json
[SHOPIFY API] Status: 200
```

**AI Response:**
```
"Your package is on the way!
Tracking Number: 1Z999AA10123456784
Carrier: UPS
Status: In Transit
Estimated Delivery: January 20th
You can track it here: [tracking URL]"
```

**Tools Used:** `track_shipment`

---

## Test Flow 3: Complete Customer Journey with Memory

This tests that the AI remembers context across messages:

```bash
# Message 1: Start conversation
python test_agentic.py chat demo "+111222" "Hi there!"

# Message 2: Ask about products (remembers greeting)
python test_agentic.py chat demo "+111222" "What products do you sell?"

# Message 3: Search specific item
python test_agentic.py chat demo "+111222" "Do you have wireless headphones?"

# Message 4: Ask followup (AI remembers we're talking about headphones)
python test_agentic.py chat demo "+111222" "What's the price of the cheapest one?"

# Message 5: Check order
python test_agentic.py chat demo "+111222" "Also, can you check my order #5738289152?"

# Message 6: Ask followup about order (AI remembers the order number)
python test_agentic.py chat demo "+111222" "When will it arrive?"
```

---

## Test Flow 4: Returns/Refunds

```bash
python test_agentic.py chat demo "+555666" "I want to return my order #5738289152"
```

**Expected Console Output:**
```
[TOOL CALL] create_return(order_id=5738289152, reason=customer request)
```

**AI Response:**
```
"I've initiated a return request for order #5738289152.
Return ID: RET-5738289152
Status: Pending
You'll receive a return shipping label via email within 24 hours.
Is there anything specific wrong with the item?"
```

**Tools Used:** `create_return`

---

## How to Find Real Data for Testing

### Get Real Order IDs:
1. Go to Shopify admin → Orders
2. Click any order
3. URL will be: `https://admin.shopify.com/store/YOUR_STORE/orders/5738289152`
4. Use `5738289152` as the order ID

### Get Real Product IDs:
1. Go to Shopify admin → Products
2. Click any product
3. URL will be: `https://admin.shopify.com/store/YOUR_STORE/products/8765432109`
4. Use `8765432109` as the product ID

---

## Testing Checklist

### ✅ Product Features
- [ ] Search products by keyword
- [ ] Get product details by ID
- [ ] Get product details by name
- [ ] Handle "product not found"

### ✅ Order Features
- [ ] Check order status (valid order)
- [ ] Check order status (invalid order)
- [ ] Get tracking information
- [ ] Initiate return request

### ✅ Conversation Memory
- [ ] AI remembers previous messages
- [ ] AI understands context references ("the blue one", "my order", etc.)
- [ ] Conversation flows naturally

### ✅ Error Handling
- [ ] Invalid order numbers
- [ ] Products out of stock
- [ ] API errors (check console logs)

---

## Expected Tool Behavior

### search_products
**When called:** User asks about products, searching for items
**Keywords trigger:** "do you have", "looking for", "search for", "show me"
**Returns:** List of matching products

### get_product_details
**When called:** User asks about specific product
**Keywords trigger:** "tell me about", "details on", "price of", specific product name
**Returns:** Full product info (price, description, stock)

### get_order_status
**When called:** User mentions order number
**Keywords trigger:** "order #123", "my order", "order status", "check order"
**Returns:** Order details (status, items, total, date)

### track_shipment
**When called:** User asks about shipping/delivery
**Keywords trigger:** "tracking", "where is my order", "when will it arrive", "delivery"
**Returns:** Tracking number, carrier, status

### create_return
**When called:** User wants to return item
**Keywords trigger:** "return", "refund", "send back", "not happy with"
**Returns:** Return request confirmation

---

## Debugging Tips

### If tools aren't being called:

1. **Check feature is enabled:**
   ```bash
   python setup_config.py show demo
   # Verify: "function_calling": true
   ```

2. **Check console logs:**
   - Look for `[TOOL CALL]` lines
   - Check Shopify API responses
   - Verify HTTP status codes

3. **Test with explicit order numbers:**
   ```bash
   # Instead of: "Check my order"
   # Use: "Check order #5738289152"
   ```

### If API returns errors:

- **404 Not Found** = Order/Product doesn't exist (use real IDs)
- **401 Unauthorized** = API key wrong or expired
- **403 Forbidden** = Missing API permissions (add `read_orders`, `read_products`)

---

## Quick Test Script

Copy and paste this to test everything at once:

```bash
# Test 1: Product search
python test_agentic.py chat demo "+TEST123" "Do you have blue shirts?"

# Test 2: Order status (REPLACE with real order ID!)
python test_agentic.py chat demo "+TEST123" "What's my order #YOUR_REAL_ORDER_ID status?"

# Test 3: Tracking
python test_agentic.py chat demo "+TEST123" "Where is my package?"

# Test 4: Memory test
python test_agentic.py chat demo "+TEST456" "Hello"
python test_agentic.py chat demo "+TEST456" "What products do you have?"
python test_agentic.py chat demo "+TEST456" "Tell me about the first one"

# Clear conversation
python test_agentic.py clear demo "+TEST123"
```

---

## Success Indicators

✅ **Tool calling is working:**
- Console shows `[TOOL CALL]` logs
- Shopify API returns 200 status
- AI response includes real data from Shopify

✅ **Memory is working:**
- AI remembers context from previous messages
- Can reference "it", "that one", "my order" without repeating

✅ **Integration is correct:**
- Real product data appears in responses
- Real order information is retrieved
- Tracking numbers are displayed

---

Need help? Check the console logs where you run `python api.py` - they show the complete API flow!
