# AI Query API - Website Content Chatbot

Simple API to query AI agents trained on website content. Returns JSON responses.

## Quick Start

### 1. Add a Client

```bash
python manage_clients.py add client1 "Store Name" "https://website.com" "+123456" openai
```

### 2. Train AI on Website

```bash
python train_client.py client1 50
```

Crawls up to 50 pages and trains the AI agent.

### 3. Query via API

**Start the server:**
```bash
python src/api.py
```

**Test query:**
```bash
python test_api.py query client1 "What products do you offer?"
```

## API Endpoints

### POST /query

Query AI agent and get JSON response.

**Request:**
```json
{
  "client_id": "client1",
  "question": "What products do you sell?"
}
```

**Response:**
```json
{
  "success": true,
  "client_id": "client1",
  "question": "What products do you sell?",
  "answer": "We offer premium widgets including...",
  "sources": [
    {"url": "https://...", "title": "Products"}
  ]
}
```

### GET /clients

List all clients.

### GET /client/{client_id}

Get specific client info.

## Integration

Use this API with your WhatsApp SaaS:

```python
import requests

response = requests.post("http://your-api.com/query", json={
    "client_id": "client1",
    "question": customer_message
})

data = response.json()
if data["success"]:
    send_to_whatsapp(customer_number, data["answer"])
```

## Configuration

Add API keys to `.env`:
```
OPENAI_API_KEY=your_key_here
# OR
GEMINI_API_KEY=your_key_here
```

## Files Structure

```
src/
├── api.py              # Main API server
├── website_crawler.py  # Website scraper
├── content_processor.py # Content chunking
├── ai_agent.py         # AI query handler
└── client_manager.py   # Client management

Scripts:
- manage_clients.py     # Add/remove clients
- train_client.py       # Train AI on websites
- test_api.py          # Test queries

Data:
- data/clients.json    # Client info
- data/clients/        # Trained AI data
```

## Supported Websites

- Shopify stores
- WooCommerce stores
- Any regular website

## Cost Optimization

- Use Gemini (cheaper than OpenAI)
- Set lower max_pages when training
- Cache responses in your app
