# WhatsApp AI Chatbot Automation - Project Clean Build

## Overview
This project is a Python-based agentic AI chatbot system designed to provide intelligent, conversational customer support via WhatsApp. It offers multi-client management, with each client having a dedicated AI agent capable of answering questions, remembering conversation context, and performing actions like checking orders, tracking shipments, and searching products. The system supports integration with four e-commerce platforms (Shopify, WooCommerce, Meta Commerce, Custom Excel), and uses Retrieval Augmented Generation (RAG) for intelligent product search across all platforms.

## User Preferences
- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\jsonchat), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Excel format**: Simple Shopify-style one-row-per-variant format (NOT complex attribute calculations)
- **Documentation**: Single comprehensive guide (COMPLETE_PROJECT_API_GUIDE.md)

## Project Architecture

### Core Files
```
├── api.py                         # FastAPI server (main entry point)
├── chat_controller.py             # RAG router + agentic AI core
├── conversation_memory.py         # Conversation & order memory system
├── ecommerce_adapter.py           # Platform routing & search adapter
├── meta_ecommerce_adapter.py      # Meta database adapter for product search
├── requirements.txt               # Python dependencies
└── replit.md                      # This file
```

### Training Scripts
```
training/
├── train_from_shopify.py          # Shopify product training
├── train_from_woocommerce.py      # WooCommerce product training
├── train_from_meta.py             # Meta database product training
└── train_from_excel.py            # Excel/CSV product training
```

### Infrastructure
```
├── meta_commerce/
│   ├── meta.php                   # Meta database backend (local)
│   └── schema.sql                 # Meta database schema
└── data/
    ├── clients.json               # Client registry
    ├── client_configs.json        # Client configurations
    ├── conversations.db           # SQLite conversation store
    └── clients/{client_id}/chroma_db/  # Vector stores per client
```

### Documentation
```
└── COMPLETE_PROJECT_API_GUIDE.md  # MASTER GUIDE - All APIs, all platforms
```

## System Architecture

### Application Flow
1. **Request** → FastAPI `/chat` endpoint
2. **RAG Router** (chat_controller.py) classifies intent
3. **Platform Router** (ecommerce_adapter.py) routes to correct platform
4. **Search** → Platform-specific vector store search
5. **Response** → JSON with AI response + products/order data

### Supported Platforms
| Platform | Training Script | Data Source | Order Creation | Status Tracking |
|----------|-----------------|-------------|-----------------|-----------------|
| **Shopify** | training/train_from_shopify.py | Shopify API | ✓ Shopify API | ✓ Shopify API |
| **WooCommerce** | training/train_from_woocommerce.py | WooCommerce API | ✓ WooCommerce API | ✓ WooCommerce API |
| **Meta Commerce** | training/train_from_meta.py | Meta MySQL DB | ✓ MySQL DB | ✓ SQLite Memory |
| **Custom (Excel)** | training/train_from_excel.py | Excel/CSV File | ✓ SQLite DB | ✓ SQLite Memory |

### RAG System
- **Vector Store**: ChromaDB (file-based, per-client in `data/clients/{client_id}/chroma_db/`)
- **Embeddings**: OpenAI or Google Gemini
- **LLM**: OpenAI GPT or Google Gemini
- **Memory**: SQLite conversation store + conversation memory system
- **Search**: Semantic similarity search + natural language understanding

### Key Design Decisions
- **All platforms use RAG/trained data search** - NOT direct API calls
- **Single `/chat` endpoint** - Handles all query types via intent classification
- **Multi-client isolation** - Separate vector stores per client
- **Agentic AI** - Single agent with integrated tool-calling for orders/tracking
- **Multi-item selection** - Customers can select 2-3 products with variants

## API Usage

### Single Endpoint
```
POST http://localhost:5000/chat
```

### Request Format (All Platforms)
```json
{
  "client_id": "platform_client",
  "user_id": "unique_customer_id",
  "message": "Customer's natural language query"
}
```

### Response Includes
- `message` - AI response
- `products` - Search results (if product search)
- `order` - Order details (if order created)
- `order_status` - Order status (if status check)
- `tracking` - Tracking info (if tracking check)

## Setup & Configuration

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Set Environment Variables
```bash
export OPENAI_API_KEY=sk-...
# or
export GEMINI_API_KEY=AI...
```

### 3. Configure Client
**File: `data/client_configs.json`**

```json
{
  "shopify_client": {
    "client_id": "shopify_client",
    "platform_type": "shopify",
    "ecommerce_config": {
      "store_name": "myshop",
      "api_key": "your_api_key"
    }
  },
  "woo_client": {
    "client_id": "woo_client",
    "platform_type": "woocommerce",
    "ecommerce_config": {
      "api_url": "https://store.com/wp-json/wc/v3",
      "consumer_key": "...",
      "consumer_secret": "..."
    }
  },
  "meta_client": {
    "client_id": "meta_client",
    "platform_type": "meta",
    "ecommerce_config": {
      "db_host": "localhost",
      "db_port": 8001
    }
  },
  "excel_client": {
    "client_id": "excel_client",
    "platform_type": "general",
    "ecommerce_config": {
      "type": "excel",
      "file_path": "data/clients/excel_client/products.xlsx"
    }
  }
}
```

### 4. Train Data (Choose One Platform)
```bash
# Shopify
python training/train_from_shopify.py shopify_client myshop api_key

# WooCommerce
python training/train_from_woocommerce.py woo_client https://store.com/wp-json/wc/v3 key secret

# Meta (requires sync first)
curl "http://localhost:8001/meta.php?action=sync"
python training/train_from_meta.py meta_client

# Excel
# Place file at: data/clients/excel_client/products.xlsx
python training/train_from_excel.py excel_client
```

### 5. Start Server
```bash
python api.py
```

Server runs at `http://localhost:5000`

## Query Types

### 1. Product Search
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Do you have red dresses?"
}
```
**Returns**: Product list with prices, descriptions

### 2. Product Details
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What sizes available for the dress?"
}
```
**Returns**: Variants, colors, sizes, availability

### 3. Product Selection
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "I want 2 dresses in Medium and 1 in Large"
}
```
**Returns**: Selected items with total price

### 4. Create Order
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Create order. Name: Jane Smith, Email: jane@example.com, Phone: +1-555-0123, Address: 456 Oak Street, City: Los Angeles, State: CA, Zip: 90001"
}
```
**Returns**: Order ID, total, confirmation

### 5. Order Status
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```
**Returns**: Order status, date, total

### 6. Order Tracking (Shopify Only)
```json
{
  "client_id": "shopify_client",
  "user_id": "customer_123",
  "message": "Can you track my order?"
}
```
**Returns**: Carrier, tracking number, URL

## Documentation

**See COMPLETE_PROJECT_API_GUIDE.md for:**
- Complete API reference for all 4 platforms
- Step-by-step workflows with JSON examples
- cURL request examples
- Error responses
- Testing checklist

## Dependencies

### Python Packages (see requirements.txt)
- **FastAPI** - Web framework
- **LangChain** - RAG orchestration
- **ChromaDB** - Vector database
- **OpenAI** - LLM provider
- **Google Gemini** - Alternative LLM
- **Pydantic** - Data validation
- **BeautifulSoup4** - HTML parsing
- **Requests** - HTTP client

### External Services (Optional)
- **OpenAI API** - GPT models
- **Google Gemini API** - Gemini models
- **Shopify API** - Shopify integration
- **WooCommerce API** - WooCommerce integration

## Project Status

✅ **Complete Build with All 4 Platforms**
- Shopify product search & ordering
- WooCommerce product search & ordering
- Meta Commerce MySQL database integration
- Excel/CSV custom product upload
- Conversation memory system
- Order status tracking
- Agentic AI with multi-item selection

✅ **Clean Project Structure**
- 53 redundant files removed
- Single API guide document (COMPLETE_PROJECT_API_GUIDE.md)
- Organized core files, training scripts, infrastructure

## Next Steps

1. **Test locally**: Run `python api.py` and test with cURL
2. **Deploy**: Use WhatsApp Business API webhook integration
3. **Scale**: Add more clients via `data/client_configs.json`
4. **Monitor**: Check `data/conversations.db` for user sessions

## Support

For complete API documentation, see **COMPLETE_PROJECT_API_GUIDE.md** - contains all endpoints, requests, responses, and examples for all 4 platforms.
