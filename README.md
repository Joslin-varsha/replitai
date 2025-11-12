# WhatsApp AI Chatbot Automation

A Python-based WhatsApp chatbot automation system that crawls client websites, trains AI models, and responds to customer queries with contextual information from the website content.

## Features

- **Website Crawler**: Automatically crawls websites including Shopify, WooCommerce, and general websites
- **AI-Powered Responses**: Uses OpenAI GPT or Google Gemini with RAG (Retrieval Augmented Generation)
- **Multi-Client Support**: Manage up to 250+ clients with individual AI agents
- **WhatsApp Integration**: Seamless integration with WhatsApp Business API
- **Vector Storage**: Efficient content storage and retrieval using ChromaDB

## Architecture

The system consists of several modules:

1. **Website Crawler** (`src/website_crawler.py`): Crawls websites and extracts content
2. **Content Processor** (`src/content_processor.py`): Processes and chunks website data
3. **AI Agent** (`src/ai_agent.py`): Handles AI-powered question answering
4. **Client Manager** (`src/client_manager.py`): Manages client information
5. **WhatsApp Handler** (`src/whatsapp_handler.py`): Handles WhatsApp API interactions
6. **Main Application** (`src/main.py`): FastAPI server with webhook endpoints

## Setup

### 1. Install Dependencies

Dependencies are already installed via the project configuration.

### 2. Configure Environment Variables

Copy the example environment file and add your API keys:

```bash
cp .env.example .env
```

Edit `.env` and add your credentials:
- `OPENAI_API_KEY` or `GEMINI_API_KEY` (depending on your preference)
- `WHATSAPP_ACCESS_TOKEN` (from Meta Business)
- `WHATSAPP_PHONE_NUMBER_ID` (from Meta Business)
- `WHATSAPP_VERIFY_TOKEN` (your custom verification token)

### 3. Add Clients

Add a client to the system:

```bash
python manage_clients.py add client1 "ABC Store" "https://abcstore.com" "+1234567890" openai
```

Parameters:
- `client1`: Unique client ID
- `"ABC Store"`: Client name
- `"https://abcstore.com"`: Client's website URL
- `"+1234567890"`: Client's WhatsApp number
- `openai`: AI model to use (openai or gemini)

### 4. Train the AI Agent

Crawl the client's website and train the AI:

```bash
python train_client.py client1 50
```

This will:
- Crawl up to 50 pages from the website
- Extract and process content
- Create vector embeddings
- Store the trained model

### 5. Run the Server

Start the FastAPI server:

```bash
python src/main.py
```

The server will run on `http://0.0.0.0:5000`

## Usage

### Managing Clients

**List all clients:**
```bash
python manage_clients.py list
```

**Remove a client:**
```bash
python manage_clients.py remove client1
```

### Training AI Agents

**Train a client's AI (crawl 50 pages):**
```bash
python train_client.py client1 50
```

**Re-train with more pages:**
```bash
python train_client.py client1 100
```

### WhatsApp Integration

1. **Set up webhook** in Meta Business Manager:
   - Webhook URL: `https://your-domain.com/webhook`
   - Verify Token: (same as `WHATSAPP_VERIFY_TOKEN` in .env)

2. **Subscribe to messages** in WhatsApp Business API settings

3. **Test the chatbot**: Send a WhatsApp message from the registered client number

## API Endpoints

- `GET /` - Server status and info
- `GET /webhook` - WhatsApp webhook verification
- `POST /webhook` - Handle incoming WhatsApp messages
- `GET /clients` - List all clients
- `GET /health` - Health check endpoint

## How It Works

1. **Client Setup**: Admin adds client with their website URL and WhatsApp number
2. **Training**: System crawls the website and trains an AI agent with the content
3. **Customer Query**: Customer sends WhatsApp message
4. **Processing**: System identifies the client, loads their AI agent
5. **Response**: AI agent retrieves relevant content and generates a contextual response
6. **Delivery**: Response is sent back via WhatsApp

## Supported Website Types

- **Shopify**: Automatic detection and product information extraction
- **WooCommerce**: Automatic detection and product information extraction
- **General Websites**: Any website with standard HTML structure

## Technologies Used

- **FastAPI**: Web framework for API endpoints
- **LangChain**: AI orchestration and document processing
- **ChromaDB**: Vector database for embeddings
- **BeautifulSoup**: Web scraping
- **OpenAI / Gemini**: Large language models
- **WhatsApp Business API**: Messaging platform

## Notes

- Each client has their own isolated AI agent and vector store
- The system uses RAG to provide accurate, context-aware responses
- Training should be re-run periodically to keep content up-to-date
- Supports both OpenAI and Google Gemini models
