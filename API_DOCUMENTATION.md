# WhatsApp AI Chatbot - Production API Documentation

## Overview

AI-powered WhatsApp chatbot supporting 250+ clients with complete data isolation. Supports Meta Commerce, Shopify, and WooCommerce platforms.

**Production URL**: `https://salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`
**Staging URL**: `https://staging---salegrowy-ai-chatbot-2jaj5t7t4q-uc.a.run.app`

---

## Authentication Headers

All APIs receive client details via HTTP headers (no database needed).

### Basic Headers
| Header | Required | Description |
|--------|----------|-------------|
| `X-Client-ID` | Yes | Unique client identifier |
| `X-Client-Name` | No | Business name |
| `X-AI-Model` | No | "openai" (default) or "gemini" |
| `X-Platform` | No | "meta" (default), "shopify", or "woocommerce" |

### Platform Credential Headers

**Shopify:**
| Header | Required | Description |
|--------|----------|-------------|
| `X-Store-URL` | Yes | https://mystore.myshopify.com |
| `X-Access-Token` | Yes | Shopify Admin API access token (shppa_xxxxx) |

**WooCommerce:**
| Header | Required | Description |
|--------|----------|-------------|
| `X-Store-URL` | Yes | https://mystore.com |
| `X-Consumer-Key` | Yes | WooCommerce consumer key (ck_xxxxx) |
| `X-Consumer-Secret` | Yes | WooCommerce consumer secret (cs_xxxxx) |

**Meta Commerce:**
| Header | Required | Description |
|--------|----------|-------------|
| `X-Access-Token` | Yes | Meta access token |
| `X-Catalog-ID` | Yes | Meta catalog ID |

---

## 1. Health Check

```bash
GET /
```

**Response:**
```json
{
  "name": "WhatsApp AI Chatbot (SaaS)",
  "version": "3.0.0",
  "status": "running"
}
```

---

## 2. Client Management

### Create Client

```bash
POST /client/create
Content-Type: application/json
```

#### Meta Store
```json
{
  "client_id": "meta_store_1",
  "name": "My Meta Store",
  "website_url": "https://mystore.com",
  "whatsapp_number": "+91-1234567890",
  "platform": "meta",
  "ai_model": "openai",
  "platform_credentials": {}
}
```

#### Shopify Store
```json
{
  "client_id": "shopify_store_1",
  "name": "My Shopify Store",
  "website_url": "https://mystore.myshopify.com",
  "whatsapp_number": "+91-1234567890",
  "platform": "shopify",
  "ai_model": "openai",
  "platform_credentials": {
    "store_url": "https://mystore.myshopify.com",
    "access_token": "shppa_xxxxx"
  }
}
```

#### WooCommerce Store
```json
{
  "client_id": "woo_store_1",
  "name": "My WooCommerce Store",
  "website_url": "https://mystore.com",
  "whatsapp_number": "+91-1234567890",
  "platform": "woocommerce",
  "ai_model": "openai",
  "platform_credentials": {
    "store_url": "https://mystore.com",
    "consumer_key": "ck_xxxxx",
    "consumer_secret": "cs_xxxxx"
  }
}
```

**Response:**
```json
{
  "success": true,
  "client_id": "meta_store_1",
  "message": "Client 'meta_store_1' created successfully"
}
```

### List All Clients

```bash
GET /clients
```

**Response:**
```json
{
  "success": true,
  "total": 3,
  "clients": [
    {
      "client_id": "meta_store_1",
      "name": "My Meta Store",
      "platform": "meta",
      "has_credentials": false
    }
  ]
}
```

### Delete Client

```bash
DELETE /client/{client_id}
```

**Response:**
```json
{
  "success": true,
  "message": "Client 'meta_store_1' removed successfully from registry.",
  "note": "Client data directory still exists and must be removed manually if desired."
}
```

---

## 3. Product Training

### Meta Store - Sync from Portal

```bash
POST /api/sync?client_id=meta_store_1
X-Client-ID: meta_store_1
X-Platform: meta
```

**Flow:**
1. Your portal calls this endpoint
2. We call your portal's product API (configured in PORTAL_API_URL)
3. Products are automatically trained

**Response:**
```json
{
  "success": true,
  "client_id": "meta_store_1",
  "products_received": 50,
  "message": "Training started in background"
}
```

### Shopify Store - Train Products

```bash
POST /train
X-Client-ID: shopify_store_1
X-Platform: shopify
X-Store-URL: https://mystore.myshopify.com
X-Access-Token: shppa_xxxxx
```

Products are fetched using credentials from headers and trained automatically.

### WooCommerce Store - Train Products

```bash
POST /train
X-Client-ID: woo_store_1
X-Platform: woocommerce
X-Store-URL: https://mystore.com
X-Consumer-Key: ck_xxxxx
X-Consumer-Secret: cs_xxxxx
```

Products are fetched using credentials from headers and trained automatically.

---

## 4. Company Info Upload

### Upload Text Content

```bash
POST /api/upload-company-info
Content-Type: application/json

{
  "client_id": "meta_store_1",
  "content": "Return Policy: 7-day returns accepted.\nShipping: Free shipping on orders above Rs.500.\nContact: support@mystore.com"
}
```

### Upload File

```bash
POST /api/upload-company-file
Content-Type: multipart/form-data

client_id: meta_store_1
file: @company_info.txt
```

**Response:**
```json
{
  "success": true,
  "client_id": "meta_store_1",
  "message": "Company info trained successfully",
  "chunks_created": 5
}
```

---

## 5. Chat

### Send Message

**Meta Commerce:**
```bash
POST /chat
Content-Type: application/json
X-Client-ID: meta_store_1
X-Platform: meta

{
  "user_id": "whatsapp_919876543210",
  "message": "Show me t-shirts"
}
```

**Shopify:**
```bash
POST /chat
Content-Type: application/json
X-Client-ID: shopify_store_1
X-Platform: shopify
X-Store-URL: https://mystore.myshopify.com
X-Access-Token: shppa_xxxxx

{
  "user_id": "whatsapp_919876543210",
  "message": "Track my order #1234"
}
```

**WooCommerce:**
```bash
POST /chat
Content-Type: application/json
X-Client-ID: woo_store_1
X-Platform: woocommerce
X-Store-URL: https://mystore.com
X-Consumer-Key: ck_xxxxx
X-Consumer-Secret: cs_xxxxx

{
  "user_id": "whatsapp_919876543210",
  "message": "What products do you have?"
}
```

**Response:**
```json
{
  "success": true,
  "answer": "Hi! We have some great t-shirts. Check out our Game T-Shirt and Love Tee!",
  "sources": [
    {
      "product": "Game T-Shirt",
      "product_id": "123",
      "price": "499",
      "image": "https://..."
    }
  ],
  "error": null
}
```

### Clear Conversation History

```bash
DELETE /chat/{client_id}/{user_id}
```

---

## 6. Debug

### Check Training Status

```bash
GET /debug/{client_id}
```

**Response:**
```json
{
  "client_id": "meta_store_1",
  "client_exists": true,
  "products_count": 50,
  "company_info_count": 5,
  "gcs_enabled": true
}
```

### Check GCS Storage Status

```bash
GET /debug/gcs-status
```

---

## Platform Comparison

| Feature | Meta | Shopify | WooCommerce |
|---------|------|---------|-------------|
| Product Sync | Portal API | Direct API | Direct API |
| Credentials | None | access_token | consumer_key + secret |
| Order Tracking | Portal API | Direct API | Direct API |
| Auto-training | Yes | Yes | Yes |

---

## Environment Variables

```bash
OPENAI_API_KEY=sk-xxxxx          # Required for OpenAI
GEMINI_API_KEY=xxxxx             # Optional for Gemini
PORTAL_API_URL=https://...       # Meta product API URL
GCS_BUCKET=salegrowy-ai-chatbot-data  # Cloud storage bucket
```

---

## Error Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 400 | Bad request (missing fields) |
| 404 | Client not found |
| 500 | Server error |

---

## Quick Start

1. **Create client**: `POST /client/create`
2. **Train products**: `POST /api/sync` (Meta) or `POST /train/{client_id}` (Shopify/WooCommerce)
3. **Upload company info**: `POST /api/upload-company-info`
4. **Start chatting**: `POST /chat`
