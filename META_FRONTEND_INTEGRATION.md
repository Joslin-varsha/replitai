# Meta Frontend Integration Guide

## API Endpoint

**Base URL:** `http://localhost:5000` (or your domain when deployed)

**Endpoint:** `POST /chat`

---

## 1. Normal Product Search Query

### Frontend Request (JavaScript)

```javascript
// When user searches for products
const searchProducts = async (clientId, userId, query) => {
  const response = await fetch('http://localhost:5000/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      client_id: clientId,      // e.g., "meta_shop"
      user_id: userId,          // e.g., "customer_123"
      message: query            // e.g., "Do you have Batman shirts?"
    })
  });
  
  const result = await response.json();
  return result;
};

// Usage
const result = await searchProducts('meta_shop', 'customer_123', 'Do you have Batman shirts?');
console.log(result.message);    // AI's response
console.log(result.products);   // Products found
```

### cURL Request

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "Do you have Batman shirts?"
  }'
```

### Expected Response

```json
{
  "success": true,
  "intent": "ecommerce_search",
  "platform": "meta",
  "message": "Yes! We have Batman shirts available. Let me show you the options...",
  "products": [
    {
      "id": "1",
      "title": "Batman T-Shirt",
      "price": "$29.99",
      "description": "Classic Batman design"
    },
    {
      "id": "2",
      "title": "Batman Hoodie",
      "price": "$49.99",
      "description": "Warm Batman hoodie"
    }
  ]
}
```

---

## 2. Order Status Check Query

### Frontend Request (JavaScript)

```javascript
// When user checks order status
const checkOrderStatus = async (clientId, userId, orderId) => {
  const response = await fetch('http://localhost:5000/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      client_id: clientId,
      user_id: userId,
      message: `What is the status of order ${orderId}?`
    })
  });
  
  const result = await response.json();
  return result;
};

// Usage
const result = await checkOrderStatus('meta_shop', 'customer_123', '9999');
console.log(result.message);        // Order status message
console.log(result.order_status);   // Order details
```

### cURL Request

```bash
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "customer_123",
    "message": "What is the status of order 9999?"
  }'
```

### Expected Response

```json
{
  "success": true,
  "intent": "order_status",
  "platform": "meta",
  "message": "Your order #META-2024-9999 status: Pending...",
  "order_status": {
    "order_id": "9999",
    "status": "pending",
    "date": "2024-11-21"
  }
}
```

---

## 3. Complete Frontend Integration Example

### HTML Structure

```html
<!DOCTYPE html>
<html>
<head>
  <title>Meta Shop AI Chat</title>
  <style>
    .chat-container {
      max-width: 600px;
      margin: 0 auto;
      padding: 20px;
    }
    .chat-messages {
      height: 400px;
      overflow-y: auto;
      border: 1px solid #ccc;
      padding: 10px;
      margin-bottom: 10px;
    }
    .message {
      margin: 10px 0;
      padding: 10px;
      border-radius: 5px;
    }
    .message.user {
      background: #e3f2fd;
      text-align: right;
    }
    .message.assistant {
      background: #f5f5f5;
    }
    .input-group {
      display: flex;
      gap: 10px;
    }
    input {
      flex: 1;
      padding: 10px;
      border: 1px solid #ccc;
      border-radius: 5px;
    }
    button {
      padding: 10px 20px;
      background: #2196F3;
      color: white;
      border: none;
      border-radius: 5px;
      cursor: pointer;
    }
    button:hover {
      background: #1976D2;
    }
  </style>
</head>
<body>
  <div class="chat-container">
    <h1>Meta Shop AI Assistant</h1>
    
    <div class="chat-messages" id="chatMessages"></div>
    
    <div class="input-group">
      <input type="text" id="userInput" placeholder="Ask about products or check order status...">
      <button onclick="sendMessage()">Send</button>
    </div>
  </div>

  <script>
    const CLIENT_ID = 'meta_shop';
    const USER_ID = 'customer_' + Math.random().toString(36).substr(2, 9);
    const API_URL = 'http://localhost:5000/chat';

    async function sendMessage() {
      const input = document.getElementById('userInput');
      const message = input.value.trim();
      
      if (!message) return;

      // Display user message
      addMessage(message, 'user');
      input.value = '';

      try {
        // Send to API
        const response = await fetch(API_URL, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            client_id: CLIENT_ID,
            user_id: USER_ID,
            message: message
          })
        });

        const result = await response.json();

        // Display AI response
        if (result.success) {
          addMessage(result.message, 'assistant');
          
          // Show products if any
          if (result.products && result.products.length > 0) {
            displayProducts(result.products);
          }
          
          // Show order status if available
          if (result.order_status) {
            displayOrderStatus(result.order_status);
          }
        } else {
          addMessage('Error: ' + (result.error || 'Unknown error'), 'assistant');
        }
      } catch (error) {
        addMessage('Error: ' + error.message, 'assistant');
      }
    }

    function addMessage(text, sender) {
      const chatMessages = document.getElementById('chatMessages');
      const messageEl = document.createElement('div');
      messageEl.className = 'message ' + sender;
      messageEl.textContent = text;
      chatMessages.appendChild(messageEl);
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function displayProducts(products) {
      const chatMessages = document.getElementById('chatMessages');
      const productsEl = document.createElement('div');
      productsEl.style.cssText = 'padding: 10px; background: #fff3cd; border-radius: 5px; margin: 10px 0;';
      
      let html = '<strong>Available Products:</strong><ul>';
      products.forEach(p => {
        html += `<li>${p.title} - ${p.price}</li>`;
      });
      html += '</ul>';
      
      productsEl.innerHTML = html;
      chatMessages.appendChild(productsEl);
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function displayOrderStatus(status) {
      const chatMessages = document.getElementById('chatMessages');
      const statusEl = document.createElement('div');
      statusEl.style.cssText = 'padding: 10px; background: #d4edda; border-radius: 5px; margin: 10px 0;';
      
      statusEl.innerHTML = `
        <strong>Order #${status.order_id}</strong>
        <p>Status: ${status.status}</p>
        ${status.date ? `<p>Date: ${status.date}</p>` : ''}
      `;
      
      chatMessages.appendChild(statusEl);
      chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    // Allow Enter key to send
    document.getElementById('userInput').addEventListener('keypress', function(e) {
      if (e.key === 'Enter') sendMessage();
    });
  </script>
</body>
</html>
```

---

## 4. React Component Example

```jsx
import React, { useState } from 'react';

const MetaChat = () => {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  
  const CLIENT_ID = 'meta_shop';
  const USER_ID = 'customer_' + Math.random().toString(36).substr(2, 9);
  const API_URL = 'http://localhost:5000/chat';

  const sendMessage = async () => {
    if (!input.trim()) return;

    // Add user message
    setMessages(prev => [...prev, { role: 'user', content: input }]);
    setLoading(true);

    try {
      const response = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_id: CLIENT_ID,
          user_id: USER_ID,
          message: input
        })
      });

      const result = await response.json();

      if (result.success) {
        // Add AI response
        setMessages(prev => [...prev, { 
          role: 'assistant', 
          content: result.message,
          products: result.products,
          order_status: result.order_status
        }]);
      }
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Error: ' + error.message }]);
    }

    setInput('');
    setLoading(false);
  };

  return (
    <div style={{ maxWidth: '600px', margin: '0 auto', padding: '20px' }}>
      <h1>Meta Shop AI Assistant</h1>
      
      <div style={{ height: '400px', overflowY: 'auto', border: '1px solid #ccc', padding: '10px', marginBottom: '10px' }}>
        {messages.map((msg, idx) => (
          <div key={idx} style={{
            textAlign: msg.role === 'user' ? 'right' : 'left',
            margin: '10px 0',
            padding: '10px',
            background: msg.role === 'user' ? '#e3f2fd' : '#f5f5f5',
            borderRadius: '5px'
          }}>
            <p>{msg.content}</p>
            
            {msg.products && msg.products.length > 0 && (
              <div style={{ marginTop: '10px', textAlign: 'left' }}>
                <strong>Products:</strong>
                <ul>
                  {msg.products.map((p, i) => (
                    <li key={i}>{p.title} - {p.price}</li>
                  ))}
                </ul>
              </div>
            )}
            
            {msg.order_status && (
              <div style={{ marginTop: '10px', textAlign: 'left' }}>
                <strong>Order #{msg.order_status.order_id}</strong>
                <p>Status: {msg.order_status.status}</p>
              </div>
            )}
          </div>
        ))}
      </div>

      <div style={{ display: 'flex', gap: '10px' }}>
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
          placeholder="Ask about products or check order..."
          style={{ flex: 1, padding: '10px', border: '1px solid #ccc' }}
          disabled={loading}
        />
        <button onClick={sendMessage} disabled={loading} style={{ padding: '10px 20px' }}>
          {loading ? 'Sending...' : 'Send'}
        </button>
      </div>
    </div>
  );
};

export default MetaChat;
```

---

## 5. Setup Checklist

Before integrating frontend:

- [ ] Meta database setup complete
- [ ] Products synced to Meta database: `curl "http://localhost:8001/meta.php?action=sync"`
- [ ] Client configured in `data/client_configs.json`
- [ ] FastAPI server running: `python api.py`
- [ ] Test API manually with curl first
- [ ] Then integrate frontend code

---

## 6. What Happens Behind the Scenes

```
Frontend User Query
    ↓
POST /chat API
    ↓
chat_controller.py (RAG Router)
    ├─ Classifies intent (product search vs order status)
    ├─ Loads Meta client config
    ├─ Loads ChromaDB vector store
    └─ Routes to appropriate tool
        ├─ Product Search Tool → Meta RAG search → Returns products
        └─ Order Status Tool → Lookup in memory → Returns order status
    ↓
Returns JSON response
    ↓
Frontend displays results
```

---

## 7. Testing Flow

### Step 1: Test with cURL
```bash
# Test product search
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"meta_shop","user_id":"test_user","message":"Do you have Batman shirts?"}'

# Test order status
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{"client_id":"meta_shop","user_id":"test_user","message":"Status of order 9999"}'
```

### Step 2: Copy code to your frontend
- Pick HTML or React version above
- Replace CLIENT_ID with your actual client ID
- Replace API_URL if using different domain

### Step 3: Test frontend
- Open in browser
- Type search queries
- Check order status

---

## 8. Environment Variables (Backend)

Your backend (`api.py`) needs:
```bash
OPENAI_API_KEY=sk-...
# or
GEMINI_API_KEY=AI...
```

Frontend doesn't need any secrets - all API calls go to backend.

---
