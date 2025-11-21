# Complete JSON Flows - Ready for WhatsApp Integration

## ✅ Message Route Status
**Available:** `POST /chat` - Main conversation endpoint  
**Confirmed:** All returns in JSON format

---

## 📋 Table of Contents
1. [All API Endpoints](#all-api-endpoints)
2. [JSON Request/Response Formats](#json-requestresponse-formats)
3. [Complete Conversation Flows](#complete-conversation-flows)
4. [WhatsApp Integration Examples](#whatsapp-integration-examples)

---

## All API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | API status |
| `/clients` | GET | List all clients |
| `/client/{client_id}` | GET | Get specific client |
| `/query` | POST | Simple Q&A (RAG only) |
| **`/chat`** | POST | **Main conversation (memory + tools)** ⭐ |
| `/chat/{client_id}/{user_id}` | DELETE | Clear conversation |

---

# JSON Request/Response Formats

## 1️⃣ **Chat Endpoint (Main - Agentic AI)**

### Request JSON
```json
{
  "client_id": "demo_store",
  "user_id": "+1234567890",
  "message": "I need batman shirts"
}
```

### Response JSON (Success)
```json
{
  "success": true,
  "answer": "I found 3 Batman Blue T-Shirts for you:\n\n1️⃣ Batman Classic Blue T-Shirt - $29.99\n   Sizes available: S, M, L, XL\n\n2️⃣ Batman Logo Blue T-Shirt - $34.99\n   Sizes available: M, L, XL\n\n3️⃣ Batman Graphic Blue Premium - $39.99\n   Sizes available: L, XL, XXL\n\nReply with number(s) to choose (e.g., '2' for one, or '2,3' for multiple)!",
  "tools_used": [
    {
      "name": "search_products",
      "arguments": {
        "query": "batman shirts",
        "limit": 10
      },
      "result": {
        "success": true,
        "products": [
          {
            "id": "BAT-001",
            "title": "Batman Classic Blue T-Shirt",
            "price": 29.99,
            "description": "Classic Batman logo design"
          },
          {
            "id": "BAT-002",
            "title": "Batman Logo Blue T-Shirt",
            "price": 34.99,
            "description": "Large bat symbol on chest"
          },
          {
            "id": "BAT-003",
            "title": "Batman Graphic Blue Premium",
            "price": 39.99,
            "description": "Premium quality with detailed graphics"
          }
        ]
      }
    }
  ],
  "sources": [],
  "conversation_id": 1
}
```

### Response JSON (Error)
```json
{
  "success": false,
  "answer": "Error processing your message",
  "tools_used": [],
  "sources": [],
  "error": "Client not found or vector store not trained"
}
```

---

## 2️⃣ **Query Endpoint (Simple Q&A)**

### Request JSON
```json
{
  "client_id": "demo_store",
  "question": "What's your return policy?"
}
```

### Response JSON
```json
{
  "success": true,
  "client_id": "demo_store",
  "question": "What's your return policy?",
  "answer": "We accept returns within 30 days of purchase. Items must be in original condition with tags attached.",
  "sources": [
    {
      "page": "policies.html",
      "content": "30-day return policy details..."
    }
  ]
}
```

---

## 3️⃣ **Clear Chat Endpoint**

### Request
```
DELETE /chat/demo_store/+1234567890
```

### Response JSON
```json
{
  "success": true,
  "message": "Conversation history cleared"
}
```

---

## 4️⃣ **List Clients Endpoint**

### Request
```
GET /clients
```

### Response JSON
```json
{
  "success": true,
  "clients": [
    {
      "client_id": "demo_store",
      "name": "Demo Store",
      "platform": "shopify",
      "ai_model": "openai",
      "created_at": "2025-11-21"
    },
    {
      "client_id": "custom_shop",
      "name": "Custom Shop",
      "platform": "custom",
      "ai_model": "gemini",
      "created_at": "2025-11-21"
    }
  ]
}
```

---

# Complete Conversation Flows

## Flow 1: Product Search

```json
{
  "flow_name": "Product Search",
  "steps": [
    {
      "step": 1,
      "actor": "customer",
      "action": "search_products",
      "input": {
        "client_id": "demo_store",
        "user_id": "+1234567890",
        "message": "I need batman shirts"
      },
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "I need batman shirts"
        }
      }
    },
    {
      "step": 2,
      "actor": "ai",
      "action": "search_and_display",
      "response": {
        "success": true,
        "answer": "I found 3 Batman Blue T-Shirts for you:\n\n1️⃣ Batman Classic - $29.99\n2️⃣ Batman Logo - $34.99\n3️⃣ Batman Premium - $39.99\n\nReply with number to choose!",
        "tools_used": [
          {
            "name": "search_products",
            "result": {
              "success": true,
              "products": [...]
            }
          }
        ]
      }
    }
  ]
}
```

---

## Flow 2: Single Product Selection & Order

```json
{
  "flow_name": "Single Product Order",
  "steps": [
    {
      "step": 1,
      "actor": "customer",
      "input": "2",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "2"
        }
      }
    },
    {
      "step": 2,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Great choice! You selected:\n\n📦 Batman Logo Blue T-Shirt\n💰 $34.99\n\nWhat size do you need? (M, L, XL)"
      }
    },
    {
      "step": 3,
      "actor": "customer",
      "input": "L",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "L"
        }
      }
    },
    {
      "step": 4,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! Size L noted. What's your full name?"
      }
    },
    {
      "step": 5,
      "actor": "customer",
      "input": "John Doe",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "John Doe"
        }
      }
    },
    {
      "step": 6,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Thanks John! What's your email?"
      }
    },
    {
      "step": 7,
      "actor": "customer",
      "input": "john@email.com",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "john@email.com"
        }
      }
    },
    {
      "step": 8,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Got it! What's your phone number?"
      }
    },
    {
      "step": 9,
      "actor": "customer",
      "input": "+1-555-0123",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "+1-555-0123"
        }
      }
    },
    {
      "step": 10,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! What's your shipping address?"
      }
    },
    {
      "step": 11,
      "actor": "customer",
      "input": "123 Main St",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "123 Main St"
        }
      }
    },
    {
      "step": 12,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Great! Which city?"
      }
    },
    {
      "step": 13,
      "actor": "customer",
      "input": "New York",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "New York"
        }
      }
    },
    {
      "step": 14,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "And your ZIP code?"
      }
    },
    {
      "step": 15,
      "actor": "customer",
      "input": "10001",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "10001"
        }
      }
    },
    {
      "step": 16,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "And finally, which country?"
      }
    },
    {
      "step": 17,
      "actor": "customer",
      "input": "USA",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "USA"
        }
      }
    },
    {
      "step": 18,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! Let me confirm:\n\n📦 Batman Logo Blue T-Shirt (Size: L) - $34.99\nCustomer: John Doe\nEmail: john@email.com\nPhone: +1-555-0123\nShipping: 123 Main St, New York, 10001, USA\n\nShall I proceed with the order?",
        "tools_used": []
      }
    },
    {
      "step": 19,
      "actor": "customer",
      "input": "Yes",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "Yes"
        }
      }
    },
    {
      "step": 20,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Order confirmed! 🎉\n\nOrder Number: #12345\nTotal: $34.99\n\nYour Batman Logo Blue T-Shirt (Size L) will be shipped to 123 Main St, New York, 10001, USA.\n\nThank you for your order!",
        "tools_used": [
          {
            "name": "create_order",
            "arguments": {
              "customer_name": "John Doe",
              "customer_email": "john@email.com",
              "customer_phone": "+1-555-0123",
              "shipping_address": "123 Main St",
              "shipping_city": "New York",
              "shipping_zip": "10001",
              "shipping_country": "USA",
              "product_id": "BAT-002",
              "quantity": 1
            },
            "result": {
              "success": true,
              "order_id": "12345",
              "order_number": "#12345",
              "total": 34.99,
              "message": "Order created successfully"
            }
          }
        ]
      }
    }
  ]
}
```

---

## Flow 3: Multi-Product Selection & Order ⭐ **NEW**

```json
{
  "flow_name": "Multi-Product Order",
  "steps": [
    {
      "step": 1,
      "actor": "customer",
      "input": "2,3",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "2,3"
        }
      }
    },
    {
      "step": 2,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Great! You selected 2 products:\n\n1. ✅ Batman Logo - $34.99\n2. ✅ Batman Premium - $39.99\n\n💰 Total: $74.98\n\nWould you like to order all of these?"
      }
    },
    {
      "step": 3,
      "actor": "customer",
      "input": "Yes",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "Yes"
        }
      }
    },
    {
      "step": 4,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! What size for Batman Logo? (M, L, XL)"
      }
    },
    {
      "step": 5,
      "actor": "customer",
      "input": "L",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "L"
        }
      }
    },
    {
      "step": 6,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Great! And what size for Batman Premium? (L, XL, XXL)"
      }
    },
    {
      "step": 7,
      "actor": "customer",
      "input": "XL",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "XL"
        }
      }
    },
    {
      "step": 8,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Awesome! What's your full name?"
      }
    },
    {
      "step": 9,
      "actor": "customer",
      "input": "Jane Smith",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "Jane Smith"
        }
      }
    },
    {
      "step": 10,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Thanks Jane! What's your email?"
      }
    },
    {
      "step": 11,
      "actor": "customer",
      "input": "jane@email.com",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "jane@email.com"
        }
      }
    },
    {
      "step": 12,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! And your phone number?"
      }
    },
    {
      "step": 13,
      "actor": "customer",
      "input": "+1-555-0456",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "+1-555-0456"
        }
      }
    },
    {
      "step": 14,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Great! What's your shipping address?"
      }
    },
    {
      "step": 15,
      "actor": "customer",
      "input": "456 Park Ave",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "456 Park Ave"
        }
      }
    },
    {
      "step": 16,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Which city?"
      }
    },
    {
      "step": 17,
      "actor": "customer",
      "input": "Los Angeles",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "Los Angeles"
        }
      }
    },
    {
      "step": 18,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "ZIP code?"
      }
    },
    {
      "step": 19,
      "actor": "customer",
      "input": "90001",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "90001"
        }
      }
    },
    {
      "step": 20,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Country?"
      }
    },
    {
      "step": 21,
      "actor": "customer",
      "input": "USA",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "USA"
        }
      }
    },
    {
      "step": 22,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Perfect! Let me confirm your order:\n\n📦 Batman Logo (Size: L) - $34.99\n📦 Batman Premium (Size: XL) - $39.99\n\n💰 Total: $74.98\n\nCustomer: Jane Smith\nEmail: jane@email.com\nPhone: +1-555-0456\nShipping: 456 Park Ave, Los Angeles, 90001, USA\n\nShall I proceed?"
      }
    },
    {
      "step": 23,
      "actor": "customer",
      "input": "Yes",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "Yes"
        }
      }
    },
    {
      "step": 24,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Order confirmed! 🎉\n\nOrder Number: #12346\nTotal: $74.98\n\nYour 2 items will be shipped to 456 Park Ave, Los Angeles, 90001, USA.\n\nThank you for your order!",
        "tools_used": [
          {
            "name": "create_multi_item_order",
            "arguments": {
              "customer_name": "Jane Smith",
              "customer_email": "jane@email.com",
              "customer_phone": "+1-555-0456",
              "shipping_address": "456 Park Ave",
              "shipping_city": "Los Angeles",
              "shipping_zip": "90001",
              "shipping_country": "USA",
              "items": [
                {
                  "product_id": "BAT-002",
                  "quantity": 1,
                  "variant": "Large"
                },
                {
                  "product_id": "BAT-003",
                  "quantity": 1,
                  "variant": "XL"
                }
              ]
            },
            "result": {
              "success": true,
              "order_id": "12346",
              "order_number": "#12346",
              "total": 74.98,
              "message": "Order created successfully with 2 items"
            }
          }
        ]
      }
    }
  ]
}
```

---

## Flow 4: Order Status Check

```json
{
  "flow_name": "Order Status",
  "steps": [
    {
      "step": 1,
      "actor": "customer",
      "input": "What's the status of order #12345?",
      "request": {
        "method": "POST",
        "endpoint": "/chat",
        "body": {
          "client_id": "demo_store",
          "user_id": "+1234567890",
          "message": "What's the status of order #12345?"
        }
      }
    },
    {
      "step": 2,
      "actor": "ai",
      "response": {
        "success": true,
        "answer": "Let me check that for you...\n\nOrder #12345 Status: SHIPPED\n\n📦 Items:\n- Batman Logo Blue T-Shirt (Size L) x1 - $34.99\n\n📍 Tracking: Expected delivery: Nov 25, 2025\nShipping Address: 123 Main St, New York, 10001, USA\n\nYour order is on its way!",
        "tools_used": [
          {
            "name": "get_order_status",
            "arguments": {
              "order_id": "12345"
            },
            "result": {
              "success": true,
              "order_id": "12345",
              "order_number": "#12345",
              "status": "SHIPPED",
              "total": 34.99,
              "items": [
                {
                  "product_id": "BAT-002",
                  "title": "Batman Logo Blue T-Shirt",
                  "variant": "Large",
                  "quantity": 1,
                  "price": 34.99
                }
              ]
            }
          }
        ]
      }
    }
  ]
}
```

---

# WhatsApp Integration Examples

## Setup (Backend to WhatsApp API)

```json
{
  "whatsapp_webhook_setup": {
    "description": "Your backend receives messages from WhatsApp",
    "webhook_url": "your-server.com/whatsapp/webhook",
    "verify_token": "your-custom-verify-token",
    "incoming_message_example": {
      "object": "whatsapp_business_account",
      "entry": [
        {
          "id": "123456",
          "changes": [
            {
              "value": {
                "messaging_product": "whatsapp",
                "messages": [
                  {
                    "from": "1234567890",
                    "id": "wamid.xxx",
                    "timestamp": "1669844050",
                    "text": {
                      "body": "I need batman shirts"
                    },
                    "type": "text"
                  }
                ]
              }
            }
          ]
        }
      ]
    }
  }
}
```

## Processing Flow

```json
{
  "whatsapp_processing": {
    "step": 1,
    "description": "Convert WhatsApp message to API request",
    "whatsapp_message": {
      "from": "1234567890",
      "text": "I need batman shirts"
    },
    "api_request": {
      "method": "POST",
      "endpoint": "/chat",
      "body": {
        "client_id": "demo_store",
        "user_id": "+1234567890",
        "message": "I need batman shirts"
      }
    },
    "api_response": {
      "success": true,
      "answer": "I found 3 Batman Blue T-Shirts...",
      "tools_used": [...],
      "sources": [],
      "conversation_id": 1
    },
    "whatsapp_reply": {
      "messaging_product": "whatsapp",
      "to": "1234567890",
      "type": "text",
      "text": {
        "body": "I found 3 Batman Blue T-Shirts for you:\n\n1️⃣ Batman Classic - $29.99\n2️⃣ Batman Logo - $34.99\n3️⃣ Batman Premium - $39.99\n\nReply with number to choose!"
      }
    }
  }
}
```

---

## Summary

✅ **Message Route Confirmed:** `/chat` endpoint ready  
✅ **All Returns in JSON:** Standard JSON response format  
✅ **All Flows Documented:** Complete conversation flows in JSON  
✅ **WhatsApp Ready:** Integration examples provided  

**Ready to integrate with WhatsApp Business API!**
