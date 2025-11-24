# WhatsApp AI Chatbot - Per-Client Database Architecture

## Overview

This project is an **enterprise-ready SaaS chatbot** designed for over 250 customers, ensuring complete data isolation. Each client receives a dedicated database for conversation history (SQLite), product vectors (ChromaDB), and user data, preventing cross-contamination. The system provides AI-powered conversational capabilities, including product search, order tracking, and company information retrieval, all while maintaining strict multi-tenancy and data security.

## User Preferences

- **Communication style**: Simple, everyday language
- **Development environment**: Running locally on PC (D:\replitprojects\mutichatgit), **not** on Replit server
- **Testing**: All tests performed on localhost:5000
- **Database structure**: **Per-client databases** (separate DB file per client, not shared)
- **Client management**: Manual pre-registration via `manage_clients.py` script (also supports auto-creation)
- **Documentation**: Comprehensive multi-guide approach (main + platform-specific)
- **Training approach**: Two-section training (Products from API + Company Info from text file)
- **Product retrieval logic**: Smart filtering (exact match → return all exact; no match → return all related; let user pick from multiple)

## System Architecture

The core of the system is a FastAPI server (`api.py`) handling all incoming chat requests. A `chat_controller.py` acts as the RAG router and agentic AI core, managing conversation flow, including order tracking detection and routing. Conversation memory is handled by `conversation_memory.py` using SQLite for per-client persistence.

Client management is central, with `client_config.py` for individual client settings and `client_manager.py` for client registry and platform credentials. AI agent integration is abstracted via `ai_agent.py` (supporting OpenAI/Gemini). E-commerce functionalities are managed by `ecommerce_tools.py` and `ecommerce_adapter.py` for platform-specific order status APIs.

Data is stored in a `data/` directory, where each client (`data/clients/{client_id}/`) has its own `conversations.db` (SQLite) and `chroma_db/` (ChromaDB for product vectors). This ensures complete isolation.

Training scripts for products (`train_from_shopify.py`, `train_from_woocommerce.py`, `train_from_meta.py`, `train_from_excel.py`) ingest data, including product URLs and images. A dedicated script, `train_company_info.py`, allows for training general company information from text files. Both product and company information share the same per-client vector database.

The system includes a **portal sync endpoint** (`/api/sync`) that integrates with external portals via a callback mechanism: portal calls `/api/sync`, we call the portal's product API, and automatically train received products. Configuration is managed through a simple `.env` file on the user's PC.

The system is designed for scalability to 250+ customers, with easy backup, restore, and GDPR-compliant data deletion at the client level.

## Recent Changes (Nov 24, 2025)

### ✅ Meta Commerce Platform Integration - COMPLETED

**Features Implemented:**
- Portal sync endpoint (`/api/sync?client_id=X`) for Meta product ingestion
- Automatic background training of Meta products in ChromaDB
- Smart product retrieval with collection name matching
- Support for exact matches and related product discovery
- Per-client vector store with proper metadata

**Key Fixes:**
1. Fixed ChromaDB collection name mismatch (training → "products", retrieval → default)
2. Fixed vector store boolean check (Chroma objects need explicit `is None` check)
3. Fixed metadata field names (store "product" not "name", include "price")
4. Fixed Windows encoding issue (UTF-8 for training logs)
5. Implemented smart product filtering logic:
   - Exact match → return ALL exact matches
   - No exact match → return ALL related products (10+)
   - Multiple matches → show all for user selection

**Files Modified:**
- `api.py`: Added `/api/sync` endpoint, background training function with logging
- `ai_agent.py`: Fixed collection loading, vector store checking, smart filtering
- `chat_controller.py`: Added RAG debug logging

**Testing:**
- Meta clients can now sync products via portal API
- Product search returns accurate sources matching Shopify behavior
- Retrieval works with both OpenAI and Gemini models

## External Dependencies

- **LLM Providers**: OpenAI, Google Gemini
- **Vector Database**: ChromaDB
- **Web Framework**: FastAPI
- **RAG Orchestration**: LangChain
- **Data Validation**: Pydantic
- **Database**: SQLite3 (built-in Python module)
- **E-commerce Platforms**: Shopify, WooCommerce (via direct API integration)
- **Meta E-commerce**: Integrated via backend portal API (`/api/sync` endpoint)
