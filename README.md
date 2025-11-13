# 🤖 Agentic AI Chatbot API

**Multi-client WhatsApp automation system with conversation memory, function calling, and e-commerce integration.**

## ✨ Features

### Core Capabilities
- **💬 Conversation Memory** - Remembers context across multiple messages
- **🛠️ Function Calling** - Can take actions (check orders, search products, track shipments)
- **🏪 E-commerce Integration** - Supports Shopify, WooCommerce, and custom APIs
- **🧠 RAG-based Knowledge** - Answers questions from trained website content
- **⚡ Multi-client Support** - Manage 250+ clients, each with their own configuration

### Agentic Features
- Order status checking
- Shipment tracking
- Product search and recommendations
- Return/refund initiation
- Contextual conversations
- Per-client feature toggles

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set API Key
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

### 3. Add a Client
```bash
python manage_clients.py add demo "Demo Store" "https://mayilo.com" "+123456" openai
```

### 4. Train AI on Website
```bash
python train_client.py demo 50
```

### 5. Enable Agentic Features
```bash
# Enable function calling
python setup_config.py enable demo function_calling

# Enable conversation memory
python setup_config.py enable demo conversation_memory
```

### 6. Configure E-commerce (Optional)
```bash
# For Shopify
python setup_config.py set-ecommerce demo shopify https://store.myshopify.com YOUR_API_KEY

# For WooCommerce
python setup_config.py set-ecommerce demo woocommerce https://your-store.com WC_KEY WC_SECRET

# For Custom API
python setup_config.py set-ecommerce demo general https://api.yourstore.com YOUR_API_KEY
```

### 7. Start the API
```bash
python api.py
```

### 8. Test It!
```bash
# Simple chat test
python test_agentic.py chat demo "+123" "Hello! What products do you offer?"

# Test conversation flow (memory)
python test_agentic.py flow demo "+123"

# Test with order tracking (if e-commerce configured)
python test_agentic.py chat demo "+123" "What's the status of order #12345?"
```

---

## 📡 API Endpoints

### POST /chat (NEW - Agentic AI)

**Main conversational endpoint with memory + function calling**

**Request:**
```json
{
  "client_id": "demo",
  "user_id": "+1234567890",
  "message": "What's the status of my order #12345?"
}
```

**Response:**
```json
{
  "success": true,
  "answer": "Your order #12345 is currently being shipped. The tracking number is...",
  "tools_used": [
    {
      "name": "get_order_status",
      "arguments": {"order_id": "12345"},
      "result": {...},
      "success": true
    }
  ],
  "sources": [],
  "conversation_id": 1
}
```

### POST /query (Legacy - Simple Q&A)

**Simple question-answer without memory**

**Request:**
```json
{
  "client_id": "demo",
  "question": "What products do you sell?"
}
```

**Response:**
```json
{
  "success": true,
  "answer": "We offer premium widgets including...",
  "sources": [{"url": "...", "title": "..."}]
}
```

### DELETE /chat/{client_id}/{user_id}

Clear conversation history for a user.

### GET /clients

List all clients.

### GET /client/{client_id}

Get specific client info.

---

## 🔧 Configuration

### Client Features

```bash
# Enable/disable features per client
python setup_config.py enable <client_id> <feature>
python setup_config.py disable <client_id> <feature>

# View configuration
python setup_config.py show <client_id>
```

**Available Features:**
- `conversation_memory` - Remember chat history
- `function_calling` - Enable tool calling (order tracking, etc.)
- `sales_agent` - Product recommendations (coming soon)
- `support_agent` - Advanced support features (coming soon)

### E-commerce Platforms

**Shopify:**
```bash
python setup_config.py set-ecommerce demo shopify \
  https://yourstore.myshopify.com \
  YOUR_ACCESS_TOKEN
```

**WooCommerce:**
```bash
python setup_config.py set-ecommerce demo woocommerce \
  https://yourstore.com \
  CONSUMER_KEY \
  CONSUMER_SECRET
```

**Custom API:**
```bash
python setup_config.py set-ecommerce demo general \
  https://api.yourstore.com \
  YOUR_API_KEY
```

---

## 🔌 WhatsApp Integration

```python
import requests

# When customer sends WhatsApp message
def handle_whatsapp_message(customer_number, message, client_id):
    response = requests.post("http://localhost:5000/chat", json={
        "client_id": client_id,
        "user_id": customer_number,
        "message": message
    })
    
    data = response.json()
    if data["success"]:
        # Send response back to WhatsApp
        send_whatsapp(customer_number, data["answer"])
        
        # Log if tools were used
        if data["tools_used"]:
            print(f"AI used tools: {[t['name'] for t in data['tools_used']]}")
```

---

## 📁 Project Structure

```
.
├── api.py                     # Main API server (v3.0 - Agentic)
├── chat_controller.py         # Conversational AI controller
├── conversation_memory.py     # Chat history & memory
├── client_config.py           # Per-client settings
├── ecommerce_adapter.py       # Shopify/WooCommerce/custom adapters
├── ecommerce_tools.py         # Function calling tools
├── ai_agent.py                # RAG agents (OpenAI/Gemini)
├── website_crawler.py         # Website scraper
├── content_processor.py       # Content chunking
├── client_manager.py          # Client database
├── manage_clients.py          # Add/remove clients
├── train_client.py            # Train AI on websites
├── setup_config.py            # Configure features
├── test_agentic.py            # Test agentic features
├── test_api.py                # Test simple Q&A
└── data/
    ├── conversations.db       # SQLite - Chat history
    ├── client_configs.json    # Client configurations
    ├── clients.json           # Client database
    └── clients/               # Trained AI data
        └── {client_id}/
            └── chroma_db/
```

---

## 🛠️ Available Tools

The AI can call these tools when function_calling is enabled:

### 1. get_order_status
**Check order details and status**
```
User: "What's the status of my order #12345?"
AI → Calls: get_order_status(order_id="12345")
   → Returns: Order details, status, items, total
AI → Responds: "Your order #12345 is being shipped..."
```

### 2. track_shipment
**Get tracking information**
```
User: "Where is my order?"
AI → Calls: track_shipment(order_id="12345")
   → Returns: Tracking number, carrier, status
AI → Responds: "Your package is in transit. Tracking: ABC123..."
```

### 3. search_products
**Find products by query**
```
User: "Do you have blue t-shirts?"
AI → Calls: search_products(query="blue t-shirts")
   → Returns: List of matching products
AI → Responds: "Yes! We have 3 blue t-shirts available..."
```

### 4. get_product_details
**Get detailed product info**
```
User: "Tell me more about product #789"
AI → Calls: get_product_details(product_id="789")
   → Returns: Price, description, availability
AI → Responds: "This product costs $29.99 and is currently in stock..."
```

### 5. create_return
**Initiate return request**
```
User: "I want to return my order #12345"
AI → Calls: create_return(order_id="12345", reason="customer request")
   → Returns: Return request confirmation
AI → Responds: "I've initiated a return request for order #12345..."
```

---

## 💡 Example Conversations

### With Memory (Conversation Context)
```
User: "Hello!"
Bot: "Hi! How can I help you today?"

User: "What products do you sell?"
Bot: "We offer premium widgets, gadgets, and accessories..."

User: "What's the cheapest one?"
Bot: "The most affordable option is the Basic Widget at $19.99..."
      (Remembers we were talking about products!)
```

### With Function Calling (Actions)
```
User: "Check my order #12345"
Bot: [Calls get_order_status tool]
     "Your order #12345 was placed on Jan 15th.
      Status: Shipped
      Tracking: UPS-ABC123
      Expected delivery: Jan 20th"
```

### Combined (Memory + Actions)
```
User: "I need help with my order"
Bot: "I'd be happy to help! What's your order number?"

User: "It's #12345"
Bot: [Calls get_order_status]
     "I found your order! It's currently being shipped.
      Would you like the tracking details?"

User: "Yes please"
Bot: [Uses memory - knows we're talking about #12345]
     [Calls track_shipment]
     "Here's your tracking: UPS-ABC123..."
```

---

## ⚙️ Configuration Options

### Per-Client Settings (client_configs.json)

```json
{
  "demo": {
    "platform_type": "shopify",
    "features_enabled": {
      "conversation_memory": true,
      "function_calling": true,
      "sales_agent": false,
      "support_agent": false
    },
    "ai_settings": {
      "model": "openai",
      "temperature": 0.7,
      "max_context_messages": 10
    },
    "ecommerce_config": {
      "api_url": "https://store.myshopify.com",
      "api_key": "YOUR_KEY",
      "store_name": "mystore"
    }
  }
}
```

---

## 🔒 Security Note

**⚠️ Important:** API credentials are currently stored in `data/client_configs.json`. For production:
1. Move credentials to environment variables
2. Use encrypted storage
3. Implement proper secret management

---

## 💰 Cost Optimization

- Use `gemini` model (cheaper than OpenAI)
- Reduce `max_context_messages` in config
- Disable unused features per client
- Cache responses in your application

---

## 🎯 Roadmap

- [x] Conversation memory
- [x] Function calling (orders, products, tracking)
- [x] E-commerce adapters (Shopify, WooCommerce, Custom)
- [ ] Specialized agents (Sales, Support)
- [ ] Proactive features (cart abandonment, follow-ups)
- [ ] Multi-language support
- [ ] Analytics dashboard

---

## 🧪 Testing

```bash
# Test simple Q&A
python test_api.py list
python test_api.py query demo "What do you sell?"

# Test agentic chat
python test_agentic.py chat demo "+123" "Hello!"

# Test conversation flow
python test_agentic.py flow demo "+123"

# Test with e-commerce
python test_agentic.py chat demo "+123" "Track order #12345"

# View client config
python test_agentic.py info demo

# Clear conversation
python test_agentic.py clear demo "+123"
```

---

## 📞 Support

For questions or issues, check:
- API logs: Server console
- Database: `data/conversations.db` (SQLite)
- Config: `data/client_configs.json`
- Client data: `data/clients.json`

---

Built with ❤️ for scalable WhatsApp automation
