# RAG Router Guide

How requests are classified and routed to the right platform.

---

## Architecture

```
User Message
    ↓
Chat API (/chat)
    ↓
RAG Router (chat_controller.py)
    ├─ Intent Classification (RAG)
    │
    ├─ General Query
    │  └─ RAG Search Agent
    │
    ├─ Ecommerce Search
    │  ├─ Product Search (RAG)
    │  └─ Platform-Specific (Shopify/WooCommerce/Meta/Excel)
    │
    ├─ Order Status Check
    │  └─ Order Management Tools
    │
    ├─ Create Order
    │  ├─ Multi-Item Selection
    │  └─ Order Creation (Platform-specific)
    │
    └─ Order Update/Other
       └─ Conversation Memory
```

---

## How Requests Are Routed

### 1. Intent Classification

User message is analyzed using RAG to classify intent:

```
User: "Do you have Batman shirts?"
    ↓
RAG Classification
    ↓
Intent: "ECOMMERCE_SEARCH"
    ↓
Route: Product Search Tool
```

---

### 2. Intent Types

#### Type 1: GENERAL_QUERY
User asking general questions about products, policies, etc.

**Examples:**
- "Tell me about your products"
- "What's your return policy?"
- "Do you have wireless headphones?"

**Routing:**
```
RAG Search Agent
    ↓
Load ChromaDB Vector Store
    ↓
Semantic Search
    ↓
AI Answer based on trained data
```

#### Type 2: ECOMMERCE_SEARCH
User searching for specific products.

**Examples:**
- "Do you have Batman shirts?"
- "Show me red running shoes"
- "What products do you have?"

**Routing:**
```
Ecommerce Tool
    ↓
Load Client Config (platform_type)
    ↓
Route to Platform Adapter
    ├─ Shopify → ShopifyAdapter → RAG Search
    ├─ WooCommerce → WooCommerceAdapter → RAG Search
    ├─ Meta → MetaAdapter → RAG Search
    └─ General → GenericAdapter → RAG Search
    ↓
Semantic Search in Product Data
    ↓
Return Matching Products
```

#### Type 3: ORDER_STATUS
User checking order status.

**Examples:**
- "What's the status of my order?"
- "When will order 12345 arrive?"
- "Has my order shipped?"

**Routing:**
```
Order Management Tool
    ↓
Lookup Order ID in Conversation Memory
    ↓
Fetch Order from Platform
    ├─ Shopify API
    ├─ WooCommerce API
    ├─ Meta Database
    └─ Local Memory
    ↓
Return Order Status
```

#### Type 4: CREATE_ORDER
User creating order with products selected.

**Examples:**
- "Create my order"
- "I want to buy these products"
- "Process my order"

**Routing:**
```
Order Creation Tool
    ↓
Get Selected Products from Memory
    ↓
Get Customer Info from Message
    ↓
Create Order via Platform
    ├─ Shopify Draft Order API
    ├─ WooCommerce Order API
    ├─ Meta Commerce System
    └─ Local Database
    ↓
Save Order ID to Memory
    ↓
Return Confirmation
```

#### Type 5: PRODUCT_SELECTION
User selecting products to buy.

**Examples:**
- "I want the Batman shirt and hoodie"
- "2 small and 1 large"
- "Add these to my order"

**Routing:**
```
Selection Tool
    ↓
Parse Product Numbers/Names
    ↓
Save to Conversation Memory
    ↓
Calculate Total
    ↓
Confirm Selection
```

---

## Request Examples by Type

### Example 1: General Query

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What products do you have in stock?"
}
```

**Flow:**
1. RAG classifies as GENERAL_QUERY
2. Loads ChromaDB from `./data/clients/shopify_client/chroma_db`
3. Performs semantic search
4. Returns all available products

**Response:**
```json
{
  "success": true,
  "intent": "general_query",
  "message": "We have the following products in stock...",
  "products": [...]
}
```

---

### Example 2: Ecommerce Search

**Request:**
```json
{
  "client_id": "woocommerce_client",
  "user_id": "customer_456",
  "message": "Do you have red running shoes?"
}
```

**Flow:**
1. RAG classifies as ECOMMERCE_SEARCH
2. Gets client config (platform_type: "woocommerce")
3. Creates WooCommerceAdapter
4. Loads ChromaDB vector store
5. Performs semantic search for "red running shoes"
6. Returns matching products

**Response:**
```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "woocommerce",
  "message": "Yes! We have red running shoes...",
  "products": [
    {
      "id": "123",
      "title": "Nike Red Runner Pro",
      "price": "$129.99"
    }
  ]
}
```

---

### Example 3: Product Selection

**Request:**
```json
{
  "client_id": "meta_client",
  "user_id": "customer_789",
  "message": "I want 2 Batman shirts in medium and 1 hoodie in large"
}
```

**Flow:**
1. RAG classifies as PRODUCT_SELECTION
2. Parses item numbers/names and quantities
3. Saves to conversation memory
4. Calculates total price
5. Returns confirmation

**Response:**
```json
{
  "success": true,
  "intent": "product_selection",
  "message": "Great! You've selected...",
  "selected_products": [
    {
      "id": "bat-001",
      "quantity": 2,
      "variant": "Medium",
      "subtotal": "$59.98"
    },
    {
      "id": "bat-002",
      "quantity": 1,
      "variant": "Large",
      "subtotal": "$49.99"
    }
  ],
  "total": "$109.97"
}
```

---

### Example 4: Create Order

**Request:**
```json
{
  "client_id": "custom_client",
  "user_id": "customer_001",
  "message": "Create order. Customer: John Doe, Email: john@example.com, Phone: 555-0123, Address: 123 Main St, City: New York, State: NY, Zip: 10001"
}
```

**Flow:**
1. RAG classifies as CREATE_ORDER
2. Gets selected products from conversation memory
3. Extracts customer info from message
4. Gets platform type (general)
5. Creates order in local database
6. Saves order ID to memory
7. Returns confirmation

**Response:**
```json
{
  "success": true,
  "intent": "create_order",
  "platform": "general",
  "order_id": "CUSTOM-2024-001",
  "message": "Order created successfully!",
  "order": {
    "order_id": "CUSTOM-2024-001",
    "total": "$109.97",
    "items": 3
  }
}
```

---

### Example 5: Order Status

**Request:**
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What's the status of my order?"
}
```

**Flow:**
1. RAG classifies as ORDER_STATUS
2. Gets order ID from conversation memory
3. Queries Shopify API
4. Returns order status

**Response:**
```json
{
  "success": true,
  "intent": "order_status",
  "message": "Your order #ORD-2024-001 is Processing...",
  "order_status": {
    "order_id": "987654321",
    "order_number": "#ORD-2024-001",
    "status": "processing"
  }
}
```

---

## Implementation Details

### chat_controller.py

Main file that implements the RAG router:

```python
class ChatController:
    def process_message(self, client_id, user_id, message):
        # 1. Load client config
        config = ClientConfig().get_config(client_id)
        
        # 2. Get conversation memory
        memory = ConversationMemory(client_id, user_id)
        history = memory.get_history()
        
        # 3. Classify intent using RAG
        intent = self.classify_intent(message, history)
        
        # 4. Route to appropriate handler
        if intent == "general_query":
            return self.handle_general_query(message, client_id)
        elif intent == "ecommerce_search":
            return self.handle_product_search(message, client_id)
        elif intent == "product_selection":
            return self.handle_product_selection(message, client_id, user_id)
        elif intent == "create_order":
            return self.handle_create_order(message, client_id, user_id)
        elif intent == "order_status":
            return self.handle_order_status(message, client_id, user_id)
        else:
            return self.handle_general_query(message, client_id)
```

---

## Platform Selection

Platform is selected automatically based on `platform_type` in client config:

```python
# In ecommerce_tools.py
def search_products(client_id, query):
    config = ClientConfig().get_config(client_id)
    platform_type = config.get("platform_type", "general")
    
    # Get platform-specific adapter
    adapter = get_adapter(platform_type, config.get("ecommerce_config", {}))
    
    # Load RAG agent with vector store
    vector_store_path = f"./data/clients/{client_id}/chroma_db"
    agent = RAGAgent(vector_store_path, model="openai")
    
    # Search using RAG
    results = agent.search(query)
    
    return results
```

---

## Conversation Memory

Tracks user selections across messages:

```python
# Stored in SQLite: ./data/conversations.db
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "conversation_id": "conv_001",
  "messages": [
    {"role": "user", "content": "Do you have Batman shirts?"},
    {"role": "assistant", "content": "Yes! We have..."},
    {"role": "user", "content": "I want 2 in medium"},
    {"role": "assistant", "content": "You've selected..."}
  ],
  "selected_products": [
    {"id": "bat-001", "quantity": 2, "variant": "Medium"}
  ],
  "current_order": null
}
```

---

## Testing Flow

1. **Start Server:**
   ```bash
   python api.py
   ```

2. **Send Test Message:**
   ```bash
   curl -X POST http://localhost:5000/chat \
     -H "Content-Type: application/json" \
     -d '{
       "client_id": "test_client",
       "user_id": "user_123",
       "message": "Do you have Batman shirts?"
     }'
   ```

3. **Follow the Classification:**
   - Message → RAG Classification → Intent → Handler → Platform → Response

4. **Verify Response:**
   - Check intent classification
   - Verify correct platform was used
   - Validate product results

---

## Debugging

### Enable Debug Logging

Check `api.py` for:
- `print(f"[ROUTER] Intent: {intent}")` - Shows intent classification
- `print(f"[ADAPTER] Using {platform_type}")` - Shows adapter selection
- `print(f"[RAG] Searching: {query}")` - Shows RAG search query

### Check Platform Selection

Add this to request:
```bash
"debug": true
```

Response will include:
```json
{
  "debug": {
    "intent": "ecommerce_search",
    "platform": "shopify",
    "adapter": "ShopifyAdapter",
    "vector_store": "./data/clients/shopify_client/chroma_db"
  }
}
```

---
