# WhatsApp AI Chatbot - Production System

## Overview

AI-powered WhatsApp chatbot SaaS for 250+ clients with complete data isolation. Supports Meta Commerce, Shopify, and WooCommerce platforms.

**Production**: `https://salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`
**Staging**: `https://staging---salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`

## Architecture

- **API Server**: FastAPI (`api.py`)
- **AI Agents**: OpenAI/Gemini (`ai_agent.py`)
- **Chat Controller**: RAG router with intent detection (`chat_controller.py`)
- **Memory**: Conversation history with 5-message context (`conversation_memory.py`)
- **Storage**: ChromaDB vectors (zip-based GCS persistence)
- **Client Registry**: Per-client isolation with GCS persistence (`client_manager.py`)

## Storage Architecture (Zip-Based)

### Training Flow
1. Generate embeddings (1 per product, no chunking)
2. Persist vector store locally
3. Zip the vector store directory
4. Upload zip to GCS (async, non-blocking)

### Runtime Flow
1. On FastAPI startup, check local vector store
2. If missing, download zip from GCS
3. Unzip to local disk and load
4. Runtime queries NEVER access GCS

### Storage Rules
- GCS is source of truth
- Docker disk is temporary cache
- No continuous sync between Docker and GCS

## Key Features

- Fast embeddings: `text-embedding-3-small` model (~5x faster than default)
- 1 embedding per product (no chunking) - faster training
- Async GCS uploads (non-blocking training)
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
api.py                  # Main FastAPI server with startup GCS restore
ai_agent.py             # OpenAI/Gemini agents with RAG
chat_controller.py      # Intent detection & routing
conversation_memory.py  # SQLite conversation storage
client_manager.py       # Client registry with GCS sync
gcs_storage.py          # Zip-based GCS helper for ChromaDB
training/               # Training scripts per platform (no chunking)
data/clients/           # Per-client data (local cache)
```

## Environment Variables

```
OPENAI_API_KEY          # Required
PORTAL_API_URL          # Meta product API
GCS_BUCKET              # Cloud storage bucket
```

## Deployment

- **Platform**: GCP Cloud Run
- **Staging**: Deploy with `--no-traffic --tag staging`
- **Go Live**: Shift traffic after testing
- **Data**: Excluded from Docker image via `.dockerignore`, comes from GCS

## Recent Changes (Dec 2024)

- Switched to `text-embedding-3-small` for ~5x faster training
- Refactored to zip-based GCS storage (no individual file uploads)
- Removed document chunking (1 embedding per product)
- Added async GCS upload (non-blocking training)
- Added FastAPI startup restore from GCS
- Created `.dockerignore` to exclude data/ from Docker image
- Created `Procfile` for GCP Cloud Build

## Documentation

See `API_DOCUMENTATION.md` for complete API reference.
