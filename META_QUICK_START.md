# Meta Frontend Integration - Quick Start

## 🎯 One API Endpoint for Everything

```
http://localhost:5000/chat
```

---

## ✅ Setup Checklist

Before starting frontend:

1. **Meta Database** ✓
   ```bash
   # Sync products from Meta
   curl "http://localhost:8001/meta.php?action=sync"
   ```

2. **Configuration** ✓
   ```
   File: data/client_configs.json
   
   {
     "meta_shop": {
       "client_id": "meta_shop",
       "platform_type": "meta",
       "ecommerce_config": {
         "db_host": "localhost",
         "db_port": 8001
       },
       "ai_settings": {
         "model": "openai"
       }
     }
   }
   ```

3. **Server Running** ✓
   ```bash
   python api.py
   ```

4. **API Key Set** ✓
   ```bash
   export OPENAI_API_KEY=sk-...
   # or
   export GEMINI_API_KEY=AI...
   ```

---

## 📝 Frontend Code (Copy-Paste Ready)

### Option 1: Vanilla JavaScript (HTML)

```html
<input type="text" id="query" placeholder="Search products or check order...">
<button onclick="search()">Search</button>
<div id="results"></div>

<script>
  async function search() {
    const query = document.getElementById('query').value;
    
    const response = await fetch('http://localhost:5000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        client_id: 'meta_shop',
        user_id: 'customer_' + Date.now(),
        message: query
      })
    });
    
    const result = await response.json();
    
    // Display response
    let html = '<p>' + result.message + '</p>';
    
    // Show products if available
    if (result.products) {
      html += '<h3>Products Found:</h3><ul>';
      result.products.forEach(p => {
        html += `<li>${p.title} - ${p.price}</li>`;
      });
      html += '</ul>';
    }
    
    // Show order status if available
    if (result.order_status) {
      html += `<h3>Order #${result.order_status.order_id}</h3>
               <p>Status: ${result.order_status.status}</p>`;
    }
    
    document.getElementById('results').innerHTML = html;
  }
</script>
```

### Option 2: React

```jsx
import { useState } from 'react';

export default function MetaSearch() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const search = async () => {
    setLoading(true);
    const response = await fetch('http://localhost:5000/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        client_id: 'meta_shop',
        user_id: 'customer_' + Date.now(),
        message: query
      })
    });
    
    const result = await response.json();
    setResults(result);
    setLoading(false);
  };

  return (
    <div>
      <input 
        value={query} 
        onChange={(e) => setQuery(e.target.value)}
        onKeyPress={(e) => e.key === 'Enter' && search()}
        placeholder="Search products or check order..."
      />
      <button onClick={search} disabled={loading}>
        {loading ? 'Searching...' : 'Search'}
      </button>
      
      {results && (
        <div>
          <p>{results.message}</p>
          
          {results.products && (
            <div>
              <h3>Products:</h3>
              <ul>
                {results.products.map(p => (
                  <li key={p.id}>{p.title} - {p.price}</li>
                ))}
              </ul>
            </div>
          )}
          
          {results.order_status && (
            <div>
              <h3>Order #{results.order_status.order_id}</h3>
              <p>Status: {results.order_status.status}</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
```

### Option 3: Vue.js

```vue
<template>
  <div>
    <input 
      v-model="query" 
      @keyup.enter="search"
      placeholder="Search products or check order..."
    />
    <button @click="search" :disabled="loading">
      {{ loading ? 'Searching...' : 'Search' }}
    </button>
    
    <div v-if="results">
      <p>{{ results.message }}</p>
      
      <div v-if="results.products">
        <h3>Products:</h3>
        <ul>
          <li v-for="p in results.products" :key="p.id">
            {{ p.title }} - {{ p.price }}
          </li>
        </ul>
      </div>
      
      <div v-if="results.order_status">
        <h3>Order #{{ results.order_status.order_id }}</h3>
        <p>Status: {{ results.order_status.status }}</p>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  data() {
    return {
      query: '',
      results: null,
      loading: false
    };
  },
  methods: {
    async search() {
      this.loading = true;
      const response = await fetch('http://localhost:5000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          client_id: 'meta_shop',
          user_id: 'customer_' + Date.now(),
          message: this.query
        })
      });
      
      this.results = await response.json();
      this.loading = false;
    }
  }
};
</script>
```

---

## 🔍 Two Types of Queries

### Type 1: Product Search

**What user types:**
```
"Do you have Batman shirts?"
"Show me all hoodies"
"What products available?"
```

**API request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "Do you have Batman shirts?"
}
```

**Response:**
```json
{
  "success": true,
  "message": "We have Batman shirts available...",
  "products": [
    {
      "id": "1",
      "title": "Batman T-Shirt",
      "price": "$29.99"
    }
  ]
}
```

---

### Type 2: Order Status Check

**What user types:**
```
"What is the status of my order?"
"Check order 9999"
"Has my order shipped?"
```

**API request:**
```json
{
  "client_id": "meta_shop",
  "user_id": "customer_123",
  "message": "What is the status of my order?"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Your order #META-2024-9999 is Pending...",
  "order_status": {
    "order_id": "9999",
    "status": "pending",
    "date": "2024-11-21"
  }
}
```

---

## 🚀 Complete Workflow

### 1. User Searches Products
```
User types: "Do you have Batman shirts?"
   ↓
Frontend sends POST /chat
   ↓
Backend: RAG Router → Classifies as "product search"
   ↓
Backend: Loads Meta ChromaDB → Searches for "Batman shirts"
   ↓
Backend: Returns matching products
   ↓
Frontend: Displays products with prices
```

### 2. User Checks Order Status
```
User types: "What is the status of my order?"
   ↓
Frontend sends POST /chat
   ↓
Backend: RAG Router → Classifies as "order status"
   ↓
Backend: Gets order from memory → Returns status
   ↓
Frontend: Displays order details
```

---

## 🧪 Testing

### Test with cURL

```bash
# Test 1: Product Search
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "test_user",
    "message": "Do you have Batman shirts?"
  }'

# Test 2: Order Status
curl -X POST http://localhost:5000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "meta_shop",
    "user_id": "test_user",
    "message": "What is the status of my order?"
  }'
```

---

## 📂 File Structure

```
frontend/
├── index.html          (Option 1: Vanilla JS)
├── MetaSearch.jsx      (Option 2: React)
├── MetaSearch.vue      (Option 3: Vue)
└── ...

backend/
├── api.py              ← Main FastAPI server
├── chat_controller.py  ← RAG Router (handles intent classification)
├── data/
│   ├── clients.json
│   ├── client_configs.json
│   └── clients/meta_shop/chroma_db/  ← Vector store with trained products
└── ...
```

---

## ✨ How It Works

1. **Frontend sends message** → API endpoint: `POST /chat`
2. **Backend analyzes intent** → Is it a product search or order check?
3. **Backend searches Meta data** → Uses ChromaDB for semantic search
4. **Backend returns response** → Products or order status
5. **Frontend displays result** → Shows to user

---

## 🎨 Customize

### Change Client ID
```javascript
client_id: 'meta_shop'  // Change to your client name
```

### Change Server URL
```javascript
'http://localhost:5000/chat'  // Change when deployed
```

### Change API Key
```bash
export OPENAI_API_KEY=sk-...  # Backend only
```

---

## ❓ Common Questions

**Q: Do I need to train?**
A: Only once with `python train_from_meta.py meta_shop`. Then just use the API.

**Q: How many users can it handle?**
A: Unlimited - each user gets a unique `user_id`.

**Q: Can I change the database?**
A: Yes - just resync with `curl "http://localhost:8001/meta.php?action=sync"`

**Q: Does it work on mobile?**
A: Yes - it's just HTTP POST requests.

---

