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
- **Client Registry**: Per-client isolation with GCS persistence (`client_manager.py`)

## Storage Architecture (Pinecone Cloud)

### Training Flow
1. Generate embeddings (1 per product, no chunking)
2. Upsert directly to Pinecone cloud
3. Each client gets own namespace for isolation

### Runtime Flow
1. Query Pinecone directly (no local storage)
2. Instant startup (no downloads needed)
3. Real-time vector search

### Storage Rules
- Pinecone is source of truth
- No local vector storage needed
- Client isolation via namespaces

## Key Features

- Fast embeddings: `text-embedding-3-small` model (~5x faster than default)
- 1 embedding per product (no chunking) - faster training
- Dual-strategy product search (exact + fuzzy matching)
- Intent detection (greetings, product_search, order_tracking, general_question)
- Human-like conversational responses (2-3 sentences, warm tone)
- Memory-based conversations (remembers last 5 messages)

## Platforms Supported

| Platform | Sync Method | Credentials |
|----------|-------------|-------------|
| Meta | Portal API (`/api/sync`) | None |
| Shopify | Direct API | access_token |
| WooCommerce | Direct API | consumer_key + secret |

## File Structure

```
api.py                  # Main FastAPI server
ai_agent.py             # OpenAI/Gemini agents with RAG
chat_controller.py      # Intent detection & routing
conversation_memory.py  # SQLite conversation storage
client_manager.py       # Client registry with GCS sync
pinecone_storage.py     # Pinecone cloud vector storage
training/               # Training scripts per platform (no chunking)
data/clients/           # Per-client metadata (local cache)
```

## Environment Variables

```
OPENAI_API_KEY          # Required
PINECONE_API_KEY        # Required - Pinecone cloud
PINECONE_HOST           # Required - Pinecone index host URL
PORTAL_API_URL          # Meta product API
GCS_BUCKET              # Cloud storage bucket (for client registry)
```

## Deployment

- **Platform**: GCP Cloud Run
- **Staging**: Deploy with `--no-traffic --tag staging`
- **Go Live**: Shift traffic after testing
- **Vectors**: Stored in Pinecone cloud (no local data needed)

## Recent Changes (Jan 2025)

- Migrated from ChromaDB + GCS to Pinecone cloud storage
- Removed GCS zip-based vector storage (vectors now in Pinecone)
- Added PineconeAgent for cloud-based RAG queries
- Namespace-per-client isolation in Pinecone
- Instant startup (no vector downloads needed)

## Documentation

See `API_DOCUMENTATION.md` for complete API reference.
