# WhatsApp AI Chatbot - Production System

## Overview

AI-powered WhatsApp chatbot SaaS for 250+ clients with complete data isolation. Supports Meta Commerce, Shopify, and WooCommerce platforms.

**Production**: `https://salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`
**Staging**: `https://staging---salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`

## Architecture

- **API Server**: FastAPI (`api.py`)
- **AI Agents**: OpenAI/Gemini with Pinecone RAG (`ai_agent.py`)
- **Chat Controller**: RAG router with intent detection (`chat_controller.py`)
- **Memory**: Conversation history with 5-message context (`conversation_memory.py`)
- **Vector Storage**: Pinecone cloud (namespace per client for isolation)
- **Client Info**: Passed via API headers (no local client registry)

## Client Info via Headers

All APIs receive client details via HTTP headers (no database needed):

### Basic Headers
| Header | Required | Description |
|--------|----------|-------------|
| `X-Client-ID` | Yes | Unique client identifier |
| `X-Client-Name` | No | Business name |
| `X-AI-Model` | No | "openai" (default) or "gemini" |
| `X-Platform` | No | "meta" (default), "shopify", or "woocommerce" |

### Platform Credential Headers

**Shopify:**
| Header | Description |
|--------|-------------|
| `X-Store-URL` | https://mystore.myshopify.com |
| `X-Access-Token` | shppa_xxxxx |

**WooCommerce:**
| Header | Description |
|--------|-------------|
| `X-Store-URL` | https://mystore.com |
| `X-Consumer-Key` | ck_xxxxx |
| `X-Consumer-Secret` | cs_xxxxx |

**Meta Commerce:**
| Header | Description |
|--------|-------------|
| `X-Access-Token` | Meta access token |
| `X-Catalog-ID` | Meta catalog ID |

### Example API Calls:

**Meta (default):**
```
POST /chat
Headers:
  X-Client-ID: test_meta_store_1
  X-Client-Name: Test Store
Body:
  {"user_id": "+1234567890", "message": "Hello"}
```

**Shopify:**
```
POST /train
Headers:
  X-Client-ID: shopify_store_1
  X-Platform: shopify
  X-Store-URL: https://mystore.myshopify.com
  X-Access-Token: shppa_xxxxx
```

**WooCommerce:**
```
POST /train
Headers:
  X-Client-ID: woo_store_1
  X-Platform: woocommerce
  X-Store-URL: https://mystore.com
  X-Consumer-Key: ck_xxxxx
  X-Consumer-Secret: cs_xxxxx
```

## Storage Architecture (Pinecone Cloud)

### Training Flow
1. Generate embeddings (1 per product, no chunking)
2. Upsert directly to Pinecone cloud
3. Each client gets own namespace for isolation

### Runtime Flow
1. Query Pinecone directly (no local storage)
2. Instant startup (no downloads needed)
3. Real-time vector search

## Key Features

- Fast embeddings: `text-embedding-3-small` model
- 1 embedding per product (no chunking) - faster training
- Dual-strategy product search (exact + fuzzy matching)
- Intent detection (greetings, product_search, order_tracking, general_question)
- Human-like conversational responses (2-3 sentences, warm tone)
- Memory-based conversations (remembers last 5 messages)

## API Endpoints

| Endpoint | Method | Headers Required | Description |
|----------|--------|------------------|-------------|
| `/chat` | POST | X-Client-ID | Main chat API |
| `/api/sync` | POST | X-Client-ID | Sync products from portal |
| `/train` | POST | X-Client-ID, X-Platform | Train AI model |
| `/api/upload-company-info` | POST | - | Upload company info (body) |
| `/debug/{client_id}` | GET | - | Debug client status |

## File Structure

```
api.py                  # Main FastAPI server
ai_agent.py             # OpenAI/Gemini agents with RAG
chat_controller.py      # Intent detection & routing
conversation_memory.py  # SQLite conversation storage
client_manager.py       # Header extraction utilities
pinecone_storage.py     # Pinecone cloud vector storage
training/               # Training scripts per platform
data/clients/           # Per-client local cache
```

## Environment Variables

```
OPENAI_API_KEY          # Required
PINECONE_API_KEY        # Required - Pinecone cloud
PINECONE_HOST           # Required - Pinecone index host URL
PORTAL_API_URL          # Meta product API
```

## Recent Changes (Jan 2025)

- Switched to header-based client info (no local database)
- Removed /clients and /clients/create endpoints
- All client details now passed via X-Client-* headers
- Migrated from ChromaDB + GCS to Pinecone cloud storage
- PineconeAgent for cloud-based RAG queries
- Namespace-per-client isolation in Pinecone
- Instant startup (no vector downloads needed)

## Documentation

See `API_DOCUMENTATION.md` for complete API reference.
