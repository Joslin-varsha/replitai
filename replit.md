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
- **Storage**: ChromaDB vectors + SQLite conversations, synced to GCS
- **Client Registry**: Per-client isolation with GCS persistence (`client_manager.py`)

## Key Features

- Dual-strategy product search (exact + fuzzy matching)
- Intent detection (greetings, product_search, order_tracking, general_question)
- Human-like conversational responses (2-3 sentences, warm tone)
- Memory-based conversations (remembers last 5 messages)
- GCS persistence for Cloud Run deployments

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
gcs_storage.py          # GCS helper for ChromaDB
training/               # Training scripts per platform
data/clients/           # Per-client data (local)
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

## Documentation

See `API_DOCUMENTATION.md` for complete API reference.
