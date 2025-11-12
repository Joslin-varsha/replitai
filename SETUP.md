# Setup Instructions

## Quick Setup for Your PC

### 1. One-Time Path Fix

If you have existing clients with relative paths, run this once:

```bash
python fix_paths.py
```

This converts all paths to absolute paths so the API works from any directory.

### 2. Set Your API Key

**For OpenAI:**
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

**OR for Gemini (cheaper):**
```bash
export GEMINI_API_KEY="your-key-here"
```

Add to your `~/.bashrc` or `~/.zshrc` to make it permanent.

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Add a Client

```bash
python manage_clients.py add client1 "Store Name" "https://website.com" "+123456" openai
```

### 5. Train the AI

```bash
python train_client.py client1 50
```

Crawls 50 pages and trains the AI.

### 6. Start the API Server

**From the project root directory:**
```bash
python src/api.py
```

**OR from the src/ directory:**
```bash
cd src
python api.py
```

Both work now - paths are automatically resolved!

### 7. Test It

**In another terminal:**
```bash
python test_api.py list
python test_api.py query client1 "What products do you offer?"
```

## Integration with Your WhatsApp SaaS

```python
import requests

# Query the AI
response = requests.post("http://localhost:5000/query", json={
    "client_id": "client1",
    "question": customer_message
})

data = response.json()

if data["success"]:
    # Send answer to WhatsApp
    send_whatsapp(customer_number, data["answer"])
else:
    # Handle error
    print(f"Error: {data['error']}")
```

## Troubleshooting

**Issue: "AI agent not trained"**
- Make sure you ran `python train_client.py client_id`
- Check that `data/clients/client_id/chroma_db/chroma.sqlite3` exists

**Issue: "Client not found"**
- Run `python test_api.py list` to see all clients
- Make sure the client_id matches exactly

**Issue: API key errors**
- Check: `echo $OPENAI_API_KEY` (should show your key)
- Make sure it's exported in the terminal where you run the server

**Issue: Path errors**
- Run `python fix_paths.py` once to fix all paths
- Always run scripts from project root directory
