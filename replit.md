# WhatsApp AI Chatbot Automation

## Overview
This project is a Python-based agentic AI chatbot system designed to provide intelligent, conversational customer support via WhatsApp. It offers multi-client management, with each client having a dedicated AI agent capable of answering questions, remembering conversation context, and performing actions like checking orders, tracking shipments, and searching products. The system supports integration with various e-commerce platforms, including Shopify, WooCommerce, and custom solutions, and can learn from client websites using Retrieval Augmented Generation (RAG). The primary goal is to automate WhatsApp customer support with advanced agentic AI capabilities.

## User Preferences
- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\jsonchat), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Excel format**: Simple Shopify-style one-row-per-variant format (NOT complex attribute calculations)

## System Architecture

### Application Architecture
The system uses a FastAPI server with conversational endpoints, operating as a monolithic application with modular components. The processing flow for agentic conversations involves a `ChatController` integrating memory, tools, and RAG to generate responses. It utilizes a single-agent design with tool-calling capabilities.

### AI & Machine Learning Stack
- **RAG Implementation**: LangChain framework
- **LLM Providers**: Dual support for OpenAI GPT and Google Gemini models
- **Vector Storage**: ChromaDB for per-client vector stores, configurable chunk sizes, and persistent storage in `./data/clients/<client_id>/`
- **Text Processing**: `RecursiveCharacterTextSplitter`

### Data Processing Pipeline
1.  **Web Crawling**: Custom crawler for Shopify, WooCommerce, and general websites.
2.  **Content Extraction**: BeautifulSoup-based HTML parsing.
3.  **Document Processing**: Aggregation of title, description, content, and product info.
4.  **Vector Indexing**: Automatic embedding generation and storage per client.
5.  **Excel Upload**: Supports Shopify-style CSV format for product data.

### Multi-Client Architecture
-   **Client Isolation**: Separate ChromaDB vector stores per client.
-   **Client Registry**: JSON-based client database (`./data/clients.json`).
-   **Client Configuration**: Per-client settings and feature toggles in `./data/client_configs.json`.
-   **Storage**: ChromaDB for RAG knowledge, SQLite for conversation memory (`./data/conversations.db`), and JSON for client configurations.

### Data Source Strategies
The system supports four data source types for e-commerce:
1.  **Shopify**: API-based automatic sync via `ShopifyAdapter`.
2.  **WooCommerce**: API-based automatic sync via `WooCommerceAdapter`.
3.  **Custom/Excel**: Upload CSV and train RAG via `GenericAdapter`.
4.  **Meta Commerce**: MySQL database search via `MetaAdapter` with product and variant support.

### Key Design Decisions
-   **RAG over Fine-tuning**: For real-time content updates, cost-effectiveness, and source attribution.
-   **ChromaDB**: Lightweight, embeddable, and persistent vector database.
-   **Dual LLM Support**: For cost optimization, fallback, and client-specific preferences.
-   **Simple Excel Format**: User-friendly, Shopify-style CSV for easy data management.
-   **Agentic AI**: Single conversational agent with integrated tool-calling for simplicity and effectiveness.
-   **Multi-Item Selection & Ordering**: Allows customers to select multiple products, calculates total prices, and supports multi-item order creation through a new `create_multi_item_order` tool. Cart management is handled in conversation memory.

## External Dependencies

### Core APIs & Services
-   **WhatsApp Business API** (Meta Graph API v18.0): For sending/receiving messages and webhook integration.
-   **OpenAI API** (Optional): For GPT-based language models and embeddings.
-   **Google Gemini API** (Optional): As an alternative LLM provider.

### Python Framework Dependencies
-   **FastAPI**: Web framework.
-   **LangChain**: RAG and LLM orchestration.
-   **LangChain Community**: Vector store and integrations.
-   **ChromaDB**: Vector database.
-   **BeautifulSoup4**: HTML parsing.
-   **Requests**: HTTP client.
-   **Pydantic**: Data validation.
-   **python-dotenv**: Environment variable management.
-   **pandas**, **openpyxl**: Excel file handling.

### Data Storage
-   **Vector Store**: ChromaDB (file-based, `./data/clients/<client_id>/chroma_db/`).
-   **Conversation Memory**: SQLite (`./data/conversations.db`).
-   **Client Database**: JSON file (`./data/clients.json`).
-   **Client Configurations**: JSON file (`./data/client_configs.json`).

### Configuration Requirements
Environment variables for API keys and tokens:
-   `OPENAI_API_KEY`
-   `GEMINI_API_KEY`
-   `WHATSAPP_ACCESS_TOKEN`
-   `WHATSAPP_PHONE_NUMBER_ID`
-   `WHATSAPP_VERIFY_TOKEN`