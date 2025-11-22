# WhatsApp AI Chatbot Automation - Project Clean Build

## Overview
This project is a Python-based agentic AI chatbot system designed to provide intelligent, conversational customer support via WhatsApp. It offers multi-client management, with each client having a dedicated AI agent capable of answering questions, remembering conversation context, and performing actions like checking orders, tracking shipments, and searching products. The system supports integration with four e-commerce platforms (Shopify, WooCommerce, Meta Commerce, Custom Excel), and uses Retrieval Augmented Generation (RAG) for intelligent product search across all platforms.

## User Preferences
- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\jsonchat), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Excel format**: Simple Shopify-style one-row-per-variant format (NOT complex attribute calculations)
- **Documentation**: Single comprehensive guide (COMPLETE_PROJECT_API_GUIDE.md)
- **Training architecture**: **UNIFIED API APPROACH** - All platforms (Shopify, WooCommerce, Meta) call your backend API (not platform APIs directly)

## Project Architecture

### Core Files
```
├── api.py                         # FastAPI server (main entry point)
├── chat_controller.py             # RAG router + agentic AI core
├── conversation_memory.py         # Conversation & order memory system
├── ecommerce_adapter.py           # Platform routing & search adapter
├── meta_ecommerce_adapter.py      # Meta database adapter for product search
├── client_config.py               # Client configuration manager
├── client_manager.py              # Client registry manager
├── ai_agent.py                    # AI agent wrapper (OpenAI/Gemini)
├── ecommerce_tools.py             # E-commerce tools utilities
├── requirements.txt               # Python dependencies
└── replit.md                      # This file
```

### Training Scripts (Unified API Approach)
```
training/
├── train_from_shopify.py          # Calls your backend API (not Shopify API)
├── train_from_woocommerce.py      # Calls your backend API (not WooCommerce API)
├── train_from_meta.py             # Calls your backend API (not Meta API)
└── train_from_excel.py            # Excel/CSV file upload (no API needed)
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
├── COMPLETE_PROJECT_API_GUIDE.md  # MASTER GUIDE - All APIs, all platforms
├── API_CONTRACT.md                # Backend API contract (required implementation)
└── PROJECT_STATUS.md              # Project status & verification
```

## System Architecture

### New: Unified API Training Flow
1. **Your Backend Server** syncs products from all platforms → stores in your database
2. **Training Script** calls `GET /api/products?client_id=...&platform=...`
3. **Your Backend API** returns products in standardized JSON format
4. **Training Script** receives data → trains ChromaDB vector store
5. **No platform API keys** needed in training scripts (kept on your backend only)

### Application Flow (Chat)
1. **Request** → FastAPI `/chat` endpoint
2. **RAG Router** (chat_controller.py) classifies intent
3. **Platform Router** (ecommerce_adapter.py) routes to correct platform
4. **Search** → Platform-specific vector store search
5. **Response** → JSON with AI response + products/order data

### Supported Platforms
| Platform | Training Script | Data Source | Order Creation | Status Tracking |
|----------|-----------------|-------------|-----------------|-----------------|
| **Shopify** | training/train_from_shopify.py | Your Backend API | ✓ Shopify API | ✓ Shopify API |
| **WooCommerce** | training/train_from_woocommerce.py | Your Backend API | ✓ WooCommerce API | ✓ WooCommerce API |
| **Meta Commerce** | training/train_from_meta.py | Your Backend API | ✓ MySQL DB | ✓ SQLite Memory |
| **Custom (Excel)** | training/train_from_excel.py | Excel/CSV File | ✓ SQLite DB | ✓ SQLite Memory |

### RAG System
- **Vector Store**: ChromaDB (file-based, per-client in `data/clients/{client_id}/chroma_db/`)
- **Embeddings**: OpenAI or Google Gemini
- **LLM**: OpenAI GPT or Google Gemini
- **Memory**: SQLite conversation store + conversation memory system
- **Search**: Semantic similarity search + natural language understanding

### Key Design Decisions
- **Unified API training** - All platforms call YOUR backend API (not platform APIs directly)
- **Single `/chat` endpoint** - Handles all query types via intent classification
- **Multi-client isolation** - Separate vector stores per client
- **Agentic AI** - Single agent with integrated tool-calling for orders/tracking
- **Multi-item selection** - Customers can select 2-3 products with variants
- **No API keys in training scripts** - All credentials stay on your backend server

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

### 4. Implement Your Backend API
**See `API_CONTRACT.md` for complete specification**

Your backend must expose:
```
GET /api/products?client_id={client_id}&platform={platform}
```

Returns standardized product JSON with fields: id, name, price, description, sku, variants, etc.

### 5. Train Data (New Unified Approach)
```bash
# Shopify - calls YOUR backend API
python training/train_from_shopify.py shopify_client http://your-backend.com

# WooCommerce - calls YOUR backend API
python training/train_from_woocommerce.py woo_client http://your-backend.com

# Meta - calls YOUR backend API
python training/train_from_meta.py meta_client http://your-backend.com

# Excel - file upload (no API needed)
# Place file at: data/clients/excel_client/products.xlsx
python training/train_from_excel.py excel_client
```

### 6. Start Server
```bash
python api.py
```

Server runs at `http://localhost:5000`

## Training Architecture Changes (New)

### OLD Approach (Removed)
- Training scripts called platform APIs directly (Shopify, WooCommerce, Meta)
- Required platform API keys in training scripts
- Hardcoded API credentials in code

### NEW Approach (Current)
- Your backend server syncs all platform data to its database
- Training scripts call YOUR backend API only
- Your backend API returns standardized JSON format
- Training scripts never see platform API keys
- Single unified training flow for all platforms

**Benefits:**
- ✅ No platform API credentials in training scripts
- ✅ Single training flow for all platforms
- ✅ Flexible backend - you control data source
- ✅ Easy to add new platforms or data sources
- ✅ Your server acts as data aggregation layer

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

### API Implementation Guide
**See `API_CONTRACT.md` for:**
- ✅ API request format (query parameters)
- ✅ API response format (JSON structure)
- ✅ Field descriptions (required vs optional)
- ✅ Example PHP implementation
- ✅ Usage examples with cURL

### Complete Chat API
**See `COMPLETE_PROJECT_API_GUIDE.md` for:**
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
- **Shopify API** - Shopify integration (on your backend only)
- **WooCommerce API** - WooCommerce integration (on your backend only)

## Project Status

✅ **Complete Build with All 4 Platforms**
- Shopify product search & ordering
- WooCommerce product search & ordering
- Meta Commerce MySQL database integration
- Excel/CSV custom product upload
- Conversation memory system
- Order status tracking
- Agentic AI with multi-item selection

✅ **Unified API Training Architecture**
- Training scripts call your backend API (not platform APIs)
- Standardized product data format
- No platform credentials in training code
- Flexible data source handling

✅ **Clean Project Structure**
- 53 redundant files removed
- Single API guide document (COMPLETE_PROJECT_API_GUIDE.md)
- API contract document (API_CONTRACT.md)
- Organized core files, training scripts, infrastructure
- All imports verified working

## Next Steps

1. **Implement Backend API** - Follow `API_CONTRACT.md` to build your `/api/products` endpoint
2. **Test locally**: Run `python api.py` and train with `python training/train_from_meta.py meta_client http://your-backend`
3. **Deploy**: Use WhatsApp Business API webhook integration
4. **Scale**: Add more clients via `data/client_configs.json`
5. **Monitor**: Check `data/conversations.db` for user sessions

## Support

For complete information, see:
- **API_CONTRACT.md** - How to implement your backend API
- **COMPLETE_PROJECT_API_GUIDE.md** - Chat API endpoints and examples
- **PROJECT_STATUS.md** - Current verification status

