# Quick Start Guide

Get your WhatsApp AI chatbot up and running in minutes!

## Step 1: Configure API Keys

You'll need API keys for your chosen AI model and WhatsApp. Add them to your environment:

1. **For OpenAI** (recommended for beginners):
   - Get an API key from https://platform.openai.com/api-keys
   - Or use the Secrets tab in Replit to add `OPENAI_API_KEY`

2. **For Google Gemini** (cost-effective alternative):
   - Get an API key from https://aistudio.google.com/apikey
   - Or use the Secrets tab to add `GEMINI_API_KEY`

3. **For WhatsApp Business API**:
   - Get your credentials from Meta Business Manager
   - Add `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, and `WHATSAPP_VERIFY_TOKEN`

## Step 2: Add Your First Client

Run this command to add a client:

```bash
python manage_clients.py add client1 "My Store" "https://mystore.com" "+1234567890" openai
```

Replace:
- `client1` - Unique ID for this client
- `"My Store"` - Client's business name
- `"https://mystore.com"` - Their website URL
- `"+1234567890"` - Their WhatsApp number (with country code)
- `openai` - AI model to use (openai or gemini)

## Step 3: Train the AI

Crawl the website and train the AI agent:

```bash
python train_client.py client1 50
```

This will:
- Crawl up to 50 pages from the website
- Extract content and product information
- Create AI embeddings
- Save the trained model

**Training takes 2-5 minutes** depending on website size.

## Step 4: Set Up WhatsApp Webhook

1. Go to Meta Business Manager
2. Navigate to WhatsApp > Configuration > Webhook
3. Set webhook URL to: `https://your-replit-url.repl.co/webhook`
4. Set verify token to match your `WHATSAPP_VERIFY_TOKEN`
5. Subscribe to "messages" events

## Step 5: Test It!

Send a WhatsApp message from the registered client number. The AI will respond based on the website content!

## Managing Multiple Clients

**List all clients:**
```bash
python manage_clients.py list
```

**Add another client:**
```bash
python manage_clients.py add client2 "Another Store" "https://another.com" "+9876543210" gemini
python train_client.py client2 50
```

**Remove a client:**
```bash
python manage_clients.py remove client1
```

## Updating Website Content

When a client's website changes, re-train their AI:

```bash
python train_client.py client1 50
```

This will refresh the AI's knowledge with the latest website content.

## Troubleshooting

**"No data crawled" error:**
- Check if the website URL is correct and accessible
- Some websites block bots - you may need to adjust crawler settings

**"API key not found" error:**
- Make sure you've added the API key to Replit Secrets
- Check the key name matches exactly (OPENAI_API_KEY or GEMINI_API_KEY)

**WhatsApp not responding:**
- Verify webhook is configured correctly in Meta Business Manager
- Check that the phone number matches exactly
- Look at server logs for any errors

## Next Steps

- Add more clients using the same process
- Customize the AI responses by editing the prompt in `src/ai_agent.py`
- Monitor the FastAPI server logs to see incoming messages
- Scale up to handle hundreds of clients!

## Support

For detailed documentation, see the [README.md](README.md) file.
