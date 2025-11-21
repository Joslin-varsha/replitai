# WhatsApp AI Chatbot Automation

## Overview

A Python-based agentic AI chatbot system that provides intelligent, conversational customer support. Beyond simple Q&A, the system now features conversation memory, function calling, and e-commerce integration. Supports multi-client management (up to 250+ clients), each with their own trained AI agent that can answer questions AND take actions.

**Core Purpose**: Enable businesses to automate WhatsApp customer support with agentic AI that:
- Remembers conversation context across messages
- Takes actions (check orders, track shipments, search products)
- Learns from client websites via RAG
- Supports Shopify, WooCommerce, and custom e-commerce platforms

**Recent Upgrade (v3.0)**: Evolved from simple Q&A to full agentic capabilities with conversation memory and function calling.

## User Preferences

- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\jsonchat), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Excel format**: Simple Shopify-style one-row-per-variant format (NOT complex attribute calculations)

## System Architecture

### Application Architecture
- **Framework**: FastAPI server (v3.0) with conversational endpoints
- **Deployment Model**: Monolithic application with modular components
- **Processing Flow**: 
  - **Legacy**: /query → RAG Agent → Response
  - **Agentic**: /chat → ChatController → Memory + Tools + RAG → Response
- **Single-Agent Design**: One conversational agent per request with tool-calling capabilities (not multi-agent orchestration)

### AI & Machine Learning Stack
- **RAG Implementation**: Retrieval Augmented Generation using LangChain framework
- **LLM Providers**: Dual support for OpenAI GPT and Google Gemini models
- **Vector Storage**: ChromaDB for efficient semantic search and content retrieval
- **Embedding Strategy**: Per-client vector stores with configurable chunk sizes (default: 1000 tokens, 200 overlap)
- **Text Processing**: RecursiveCharacterTextSplitter for intelligent content chunking

### Data Processing Pipeline
1. **Web Crawling**: Custom crawler supporting multiple website types (Shopify, WooCommerce, general sites)
2. **Content Extraction**: BeautifulSoup-based HTML parsing with metadata extraction
3. **Document Processing**: Title, description, and content aggregation with product information handling
4. **Vector Indexing**: Automatic embedding generation and storage per client
5. **Excel Upload**: Simple Shopify-style CSV format (one row per variant)

### Multi-Client Architecture
- **Client Isolation**: Separate vector stores per client (stored in `./data/clients/<client_id>/`)
- **Client Registry**: JSON-based client database (`./data/clients.json`)
- **Client Configuration**: Per-client settings in `./data/client_configs.json` with feature toggles
- **AI Agent Management**: Dynamic agent initialization with per-client model selection
- **Storage Pattern**: 
  - ChromaDB for vector stores (RAG knowledge)
  - SQLite for conversation memory (`./data/conversations.db`)
  - JSON for client configs and credentials (MVP - migrate to encrypted secrets for production)

### Data Source Strategies
- **Shopify**: API-based automatic sync (preferred)
- **WooCommerce**: API-based automatic sync (preferred)
- **Custom Platforms**: Simple Excel upload (Shopify CSV style)
- **Hybrid**: API for products + Excel for FAQs/policies

### Authentication & Security
- **WhatsApp Verification**: Webhook verification token for Meta Business API
- **API Authentication**: Bearer token authentication for WhatsApp Business API calls
- **Credential Management**: Environment variable-based configuration

### Key Design Decisions

**Why RAG over Fine-tuning?**
- Enables real-time content updates without retraining
- More cost-effective for frequently changing website content
- Provides source attribution for responses

**Why ChromaDB?**
- Lightweight, embeddable vector database
- No separate database server required
- Easy persistence to disk for multi-client scenarios

**Why Dual LLM Support?**
- Cost optimization (Gemini as lower-cost alternative)
- Fallback options for API availability
- Client-specific model preferences

**Why Simple Excel Format?**
- Clients understand Shopify-style CSV
- No complex calculations needed
- Easy to edit and update
- One row = one variant with its own price
- Copy-paste friendly from existing systems

**Client Management Strategy**
- File-based storage chosen over database for simplicity and portability
- Supports up to 250+ clients without performance degradation
- Easy backup and migration

**Agentic AI Approach (v3.0)**
- Single conversational agent with tool-calling capabilities
- Chosen over multi-agent orchestration for MVP simplicity
- Function calling integrated into main conversation loop
- Tool execution logged in conversation memory for debugging

### Scalability Considerations
- Configurable page limits per crawl (default: 50 pages)
- Rate limiting with configurable delays between requests
- Stateless API design for horizontal scaling potential

## External Dependencies

### Core APIs & Services
- **WhatsApp Business API** (Meta Graph API v18.0)
  - Purpose: Send/receive messages via WhatsApp
  - Authentication: Access token and Phone Number ID
  - Webhook integration for real-time message handling

- **OpenAI API** (Optional)
  - Purpose: GPT-based language model and embeddings
  - Required for clients using OpenAI model
  - Used for both chat completion and text embeddings

- **Google Gemini API** (Optional)
  - Purpose: Alternative LLM provider
  - Required for clients using Gemini model
  - Cost-effective alternative to OpenAI

### Python Framework Dependencies
- **FastAPI**: Web framework for REST API and webhook endpoints
- **LangChain**: Framework for RAG implementation and LLM orchestration
- **LangChain Community**: Vector store and additional integrations
- **ChromaDB**: Vector database for semantic search
- **BeautifulSoup4**: HTML parsing for web crawling
- **Requests**: HTTP client for API calls and web scraping
- **Pydantic**: Data validation for API models
- **python-dotenv**: Environment variable management
- **pandas**: Excel file parsing
- **openpyxl**: Excel file reading/writing

### Data Storage
- **Vector Store**: ChromaDB (file-based, stored in `./data/clients/<client_id>/chroma_db/`)
- **Conversation Memory**: SQLite (`./data/conversations.db`) with tables for conversations, messages, and tool executions
- **Client Database**: JSON file (`./data/clients.json`)
- **Client Configurations**: JSON file (`./data/client_configs.json`)
- **Lightweight Design**: SQLite + JSON + ChromaDB, no complex database setup required

### Configuration Requirements
Environment variables needed:
- `OPENAI_API_KEY`: For OpenAI GPT and embeddings (if using OpenAI)
- `GEMINI_API_KEY`: For Google Gemini models (if using Gemini)
- `WHATSAPP_ACCESS_TOKEN`: Meta Business API access token
- `WHATSAPP_PHONE_NUMBER_ID`: WhatsApp phone number identifier
- `WHATSAPP_VERIFY_TOKEN`: Custom webhook verification token

### Platform Support
- Designed for Replit deployment
- Python 3.x runtime environment
- No external database server required
- File system access for ChromaDB and SQLite persistence

## Meta Commerce Integration (v4.0 - November 2025)

### Multi-Channel Product Sync System
1. **Meta Catalog API Integration** (`meta_commerce/MetaCommerceAPI.php`)
   - Fetches products and catalogs from Meta API
   - Handles pagination and cursor-based navigation
   - Supports product attributes and metadata

2. **Product Database** (`meta_commerce/db_schema.sql`)
   - PostgreSQL schema with 8 optimized tables
   - Supports basic and advanced product configurations
   - Full-text search indexing
   - Variant and category management

3. **Product Sync Manager** (`meta_commerce/ProductSync.php`)
   - Syncs products from Meta API to PostgreSQL
   - Handles basic attributes (name, price, description)
   - Supports advanced configs (variants, categories, custom attributes)
   - Automatic search cache generation
   - Detailed sync logging and statistics

4. **AI-Powered Search** (`meta_commerce/ProductSearch.php`)
   - Full-text search in PostgreSQL
   - AI-enhanced semantic search (OpenAI/Gemini ready)
   - Relevance ranking and scoring
   - Advanced filtering (price, category, variants)
   - Search caching for performance

5. **REST API** (`meta_commerce/api.php`)
   - `/search?q=...` - Product search
   - `/product/{id}` - Product details
   - `/catalog/products` - List all products
   - `/sync/stats` - Sync statistics

6. **Sync Script** (`meta_commerce/sync.php`)
   - Command-line product synchronization
   - Environment variable or CLI argument configuration
   - Real-time sync logging
   - Error handling and reporting

---

## Recent Changes (November 2025)

### Multi-Item Selection & Ordering System (v3.3 - November 2025)
1. **Multi-Product Selection** (`chat_controller.py`, `conversation_memory.py`)
   - Customers can select multiple products at once using comma-separated numbers ("2,3")
   - Displays numbered list with emojis (1️⃣ 2️⃣ 3️⃣) for easy selection
   - Calculates and shows total price for all selected products
   - Supports both single ("2") and multi ("2,3" or "1,2,3") selection
   - Validates selections and provides helpful error messages

2. **Multi-Item Order Creation** (`ecommerce_tools.py`)
   - New `create_multi_item_order` tool for orders with multiple line items
   - Creates single order containing all selected products
   - Supports variants (size, color) and quantities per product
   - Validates items array before submitting to platform
   - Works with Shopify, WooCommerce APIs (single order with multiple items)

3. **Cart Management** (`conversation_memory.py`)
   - `store_order_cart()` - Stores multiple products during order collection
   - `get_order_cart()` - Retrieves current cart state
   - `update_cart_item()` - Updates variant/quantity for specific items
   - `clear_cart()` - Clears cart after order completion
   - Uses conversation memory (last_intent field) for temporary storage

4. **Conversational Order Flow**
   - Collects variants/sizes for each selected product individually
   - Collects shipping address once for all products (assumes same destination)
   - Shows order summary with all items before confirmation
   - AI automatically uses create_multi_item_order for multi-product orders
   - Backward compatible: single selection still uses create_order

5. **Smart Selection Detection**
   - Single product (1 result): Shows details, asks if customer wants to order
   - Multiple products (2+ results): Formats as numbered list with multi-select option
   - Controller-side automatic interception and total calculation
   - Text-based selection also supported ("batman logo")

### Excel Integration System (v3.1 - Simplified)
1. **Simple Excel Format** (`excel_parser.py`)
   - Shopify-style CSV format: one row per variant
   - Each variant has its own price (no complex calculations)
   - Columns: Product ID, Title, Variant, Price, Sale Price, etc.
   - Easy for non-technical clients to understand

2. **Template Generator** (`create_excel_template.py`)
   - Creates ready-to-use template with examples
   - Includes Products, Company Info, FAQs, Instructions sheets
   - Clients can copy-paste from existing systems

3. **Training Integration** (`train_from_excel.py`)
   - Parses Excel and trains AI automatically
   - Creates vector database from product catalog
   - Same RAG system as API-based clients

### Agentic AI Upgrade (v3.0)
1. **Conversation Memory** (`conversation_memory.py`)
   - SQLite-backed chat history per user
   - Tracks conversations, messages, and tool executions
   - Configurable context window (default: 10 recent messages)

2. **Client Configuration System** (`client_config.py`)
   - Per-client feature toggles (function_calling, conversation_memory)
   - E-commerce platform settings (Shopify, WooCommerce, custom)
   - AI model settings (temperature, max context)

3. **E-commerce Integration** (`ecommerce_adapter.py`, `ecommerce_tools.py`)
   - Generic adapter pattern supporting multiple platforms
   - Shopify, WooCommerce, and custom API support
   - Tools: order status, shipment tracking, product search, returns

4. **Chat Controller** (`chat_controller.py`)
   - Single conversational agent orchestrator
   - Integrates memory, RAG, and function calling
   - OpenAI tool calling with proper logging

5. **New API Endpoint** (`/chat` in `api.py`)
   - Agentic conversation endpoint with memory
   - Returns answer + tools_used + sources
   - Conversation clearing endpoint

6. **Testing & Setup Scripts**
   - `test_agentic.py`: Test conversations and tool calling
   - `setup_config.py`: Configure client features and e-commerce

### API Evolution
- **v1.0**: Simple /query endpoint (RAG only)
- **v2.0**: Multi-client support + management tools
- **v3.0**: Agentic AI with /chat endpoint (memory + function calling)
- **v3.1**: Simple Excel integration for custom platforms

### Security Note
- E-commerce credentials currently in `client_configs.json` (MVP)
- Production deployment should migrate to encrypted secrets
- Environment variables for API keys (OpenAI, Gemini)
