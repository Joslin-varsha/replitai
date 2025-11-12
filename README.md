# AI Query API - WhatsApp Chatbot Backend

Simple API that returns JSON responses based on trained website content. Integrates with your WhatsApp SaaS.

## ✅ Simple Setup

### 1. Set API Key

**OpenAI (Recommended):**
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

**OR Gemini (Cheaper):**
```bash
export GEMINI_API_KEY="your-key-here"
```

### 2. Add Client

```bash
python manage_clients.py add demo "Store Name" "https://mayilo.com" "+123456" openai
```

### 3. Train AI

```bash
python train_client.py demo 50
```

Crawls 50 pages and trains the AI.

### 4. Start API

```bash
python api.py
```

API runs on `http://localhost:5000`

### 5. Test

```bash
python test_api.py list
python test_api.py query demo "What products do you sell?"
```

## 📡 API Endpoints

### POST /query

**Request:**
```json
{
  "client_id": "demo",
  "question": "What products do you offer?"
}
```

**Response:**
```json
{
  "success": true,
  "client_id": "demo",
  "question": "What products do you offer?",
  "answer": "We offer premium...",
  "sources": [{"url": "...", "title": "..."}]
}
```

### GET /clients

List all clients.

### GET /client/{client_id}

Get client info.

## 🔌 WhatsApp Integration

```python
import requests

response = requests.post("http://localhost:5000/query", json={
    "client_id": "demo",
    "question": customer_message
})

data = response.json()
if data["success"]:
    send_whatsapp(customer_number, data["answer"])
```

## 📁 Project Structure

```
.
├── api.py                  # Main API server
├── client_manager.py       # Client database
├── ai_agent.py            # AI query handler
├── website_crawler.py     # Website scraper
├── content_processor.py   # Content chunking
├── manage_clients.py      # Add/remove clients
├── train_client.py        # Train AI
├── test_api.py           # Test queries
└── data/
    ├── clients.json      # Client database
    └── clients/          # Trained AI data
        └── {client_id}/
            └── chroma_db/
```

## 🛠 All Commands

**Manage Clients:**
```bash
python manage_clients.py add <id> <name> <url> <phone> <model>
python manage_clients.py list
python manage_clients.py remove <id>
```

**Train AI:**
```bash
python train_client.py <client_id> [max_pages]
```

**Test API:**
```bash
python test_api.py list
python test_api.py query <client_id> "question"
```

## ⚙️ Supported Platforms

- Shopify stores
- WooCommerce stores
- Any website

## 💰 Cost Optimization

- Use `gemini` model (cheaper than OpenAI)
- Reduce `max_pages` when training
- Cache responses in your app
