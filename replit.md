# WhatsApp AI Chatbot Automation

## Overview

A Python-based WhatsApp chatbot automation system that provides AI-powered customer support by crawling client websites and responding to queries with contextual information. The system supports multi-client management (up to 250+ clients), each with their own trained AI agent that can answer questions based on their website content.

**Core Purpose**: Enable businesses to automate WhatsApp customer support using AI agents trained on their website content, supporting various e-commerce platforms (Shopify, WooCommerce) and general websites.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Application Architecture
- **Framework**: FastAPI server with webhook endpoints for real-time WhatsApp message handling
- **Deployment Model**: Monolithic application with modular components
- **Processing Flow**: Webhook → Message Router → Client Lookup → AI Agent → Response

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

### Multi-Client Architecture
- **Client Isolation**: Separate vector stores per client (stored in `./data/<client_id>/`)
- **Client Registry**: JSON-based client database (`./data/clients.json`)
- **AI Agent Management**: Dynamic agent initialization with per-client model selection
- **Storage Pattern**: Persistent ChromaDB instances with file-based storage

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

**Client Management Strategy**
- File-based storage chosen over database for simplicity and portability
- Supports up to 250+ clients without performance degradation
- Easy backup and migration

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

### Data Storage
- **Vector Store**: ChromaDB (file-based, stored in `./data/`)
- **Client Database**: JSON file (`./data/clients.json`)
- **No traditional database required**: Designed for simplicity and portability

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
- File system access for ChromaDB persistence