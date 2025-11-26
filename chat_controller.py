"""
Chat Controller
Single conversational agent with memory + function calling
"""

import os
import json
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

from conversation_memory import ConversationMemory
from client_config import ClientConfig
from ecommerce_tools import EcommerceTools
from ai_agent import OpenAIAgent, GeminiAgent
from gcs_storage import gcs_storage

load_dotenv()


class ChatController:
    """Main conversational controller with memory and tool calling."""
    
    def __init__(self):
        """Initialize chat controller."""
        self.memory = ConversationMemory()
        self.config_manager = ClientConfig()
        self.loaded_agents = {}  # Cache loaded agents per client
    
    def chat(
        self,
        client_id: str,
        user_id: str,
        message: str
    ) -> Dict[str, Any]:
        """
        Process a chat message with memory and function calling.
        
        Args:
            client_id: Client ID
            user_id: User ID (phone number or chat ID)
            message: User's message
        
        Returns:
            Dictionary with response and metadata
        """
        try:
            # Get conversation context
            context = self.memory.get_user_context(client_id, user_id)
            conversation_id = context["conversation_id"]
            
            # Check if user is selecting from pending products
            pending_products = self.memory.get_pending_products(conversation_id, client_id=client_id)
            if pending_products:
                selection_result = self._handle_product_selection(
                    conversation_id, message, pending_products
                )
                if selection_result:
                    return selection_result
            
            # Save user message
            self.memory.add_message(conversation_id, "user", message, client_id=client_id)
            
            # Check if conversation is waiting for order ID
            last_intent = context.get("last_intent")
            if last_intent == "waiting_for_order_id":
                # Check if this message is just a number (order ID)
                order_id = self._extract_order_id(message)
                if order_id:
                    order_response = self._handle_order_tracking(client_id, order_id)
                    if order_response:
                        # Clear waiting intent
                        self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                        # Save assistant response
                        self.memory.add_message(
                            conversation_id,
                            "assistant",
                            order_response["answer"],
                            client_id=client_id
                        )
                        return {
                            "success": True,
                            "answer": order_response["answer"],
                            "tools_used": [],
                            "sources": [],
                            "conversation_id": conversation_id
                        }
            
            # Use AI to detect user intent (BEFORE any search)
            intent = self._detect_intent_with_ai(message)
            print(f"\n[CHAT_CONTROLLER] Detected intent: '{intent}' for message: '{message}'")
            
            # Handle greeting intent
            if intent == 'greeting':
                greeting_response = self._get_greeting_response(message)
                self.memory.add_message(conversation_id, "assistant", greeting_response, client_id=client_id)
                return {
                    "success": True,
                    "answer": greeting_response,
                    "tools_used": [],
                    "sources": [],  # NO product sources for greetings
                    "conversation_id": conversation_id
                }
            
            # Handle order tracking intent
            if intent == 'order_tracking' or self._is_order_tracking_request(message):
                order_id = self._extract_order_id(message)
                if order_id:
                    order_response = self._handle_order_tracking(client_id, order_id)
                    if order_response:
                        # Save assistant response
                        self.memory.add_message(
                            conversation_id,
                            "assistant",
                            order_response["answer"],
                            client_id=client_id
                        )
                        return {
                            "success": True,
                            "answer": order_response["answer"],
                            "tools_used": [],
                            "sources": [],  # NO product sources for order tracking
                            "conversation_id": conversation_id
                        }
                else:
                    # User wants to track but didn't provide order number - set intent to waiting
                    response_text = "Sure! Please provide your order number, and I'll check the status for you."
                    self.memory.update_conversation_summary(conversation_id, None, "waiting_for_order_id", client_id=client_id)
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],  # NO product sources for order inquiry
                        "conversation_id": conversation_id
                    }
            
            # Get client configuration
            config = self.config_manager.get_config(client_id)
            
            # Check if function calling is enabled
            function_calling_enabled = config.get("features_enabled", {}).get("function_calling", False)
            
            if function_calling_enabled:
                # Use function calling capable agent
                response = self._process_with_function_calling(
                    client_id, conversation_id, message, context, config
                )
            else:
                # Use simple RAG agent - pass intent and conversation history for context
                print(f"[CHAT_CONTROLLER] Passing intent '{intent}' to _process_with_rag")
                conversation_history = self._build_message_history(context)
                response = self._process_with_rag(client_id, message, intent=intent, conversation_history=conversation_history)
            
            # Save assistant response
            self.memory.add_message(
                conversation_id,
                "assistant",
                response["answer"],
                metadata={
                    "tools_used": response.get("tools_used", []),
                    "sources": response.get("sources", [])
                },
                client_id=client_id
            )
            
            return {
                "success": True,
                "answer": response["answer"],
                "tools_used": response.get("tools_used", []),
                "sources": response.get("sources", []),
                "conversation_id": conversation_id
            }
            
        except Exception as e:
            print(f"Error in chat: {e}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "answer": "I apologize, but I encountered an error. Please try again.",
                "error": str(e)
            }
    
    def _detect_intent_with_ai(self, message: str) -> str:
        """Use AI to detect user intent.
        
        Returns one of:
        - 'greeting': Simple hello/hi messages
        - 'order_tracking': User wants to track an order
        - 'product_search': User is looking for products
        - 'general_question': General questions about company/policies
        """
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            prompt = f"""Classify the user message into ONE of these intents:
- greeting: Simple greetings like hi, hello, hey, good morning, etc.
- order_tracking: User wants to check order status, track delivery, where is my order
- product_search: User is looking for products, asking about items, prices, availability
- general_question: Questions about company, policies, shipping, returns, contact info

User message: "{message}"

Reply with ONLY the intent name (greeting, order_tracking, product_search, or general_question), nothing else."""

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=20,
                temperature=0
            )
            
            intent = response.choices[0].message.content.strip().lower()
            print(f"[INTENT AI] Message: '{message}' -> Intent: '{intent}'")
            
            # Validate intent
            valid_intents = ['greeting', 'order_tracking', 'product_search', 'general_question']
            if intent in valid_intents:
                return intent
            return 'product_search'  # Default fallback
            
        except Exception as e:
            print(f"[INTENT AI] Error: {e}, falling back to pattern matching")
            return self._detect_intent_pattern(message)
    
    def _detect_intent_pattern(self, message: str) -> str:
        """Fallback pattern-based intent detection."""
        message_lower = message.lower().strip()
        
        # Greeting patterns
        greetings = [
            'hi', 'hello', 'hey', 'hii', 'hiii', 'hiiii',
            'helo', 'hellow', 'hlo', 'hlw',
            'good morning', 'good afternoon', 'good evening', 'good night',
            'gm', 'gn', 'morning', 'evening',
            'namaste', 'namaskar', 'vanakkam',
            'hola', 'bonjour', 'ciao',
            'sup', 'wassup', 'whats up', "what's up",
            'yo', 'heya', 'hiya', 'howdy',
            'greetings', 'salutations'
        ]
        
        if message_lower in greetings:
            return 'greeting'
        
        for greeting in greetings:
            if message_lower.startswith(greeting + ' ') or message_lower.startswith(greeting + '!'):
                if len(message_lower.split()) <= 3:
                    return 'greeting'
        
        # Order tracking patterns
        order_keywords = ['track', 'status', 'order', 'delivery', 'shipping', 'where is my']
        if any(kw in message_lower for kw in order_keywords):
            return 'order_tracking'
        
        # General question patterns (policies, company info, FAQs)
        general_keywords = [
            'policy', 'policies', 'return', 'refund', 'exchange',
            'shipping', 'delivery time', 'how long', 'contact', 'phone',
            'email', 'address', 'location', 'hours', 'open', 'close',
            'warranty', 'guarantee', 'payment', 'methods', 'accept',
            'about', 'company', 'who are you', 'what do you do',
            'faq', 'help', 'support', 'customer service',
            'terms', 'conditions', 'privacy'
        ]
        if any(kw in message_lower for kw in general_keywords):
            return 'general_question'
        
        return 'product_search'
    
    def _get_greeting_response(self, message: str) -> str:
        """Generate a friendly greeting response."""
        import random
        
        responses = [
            "Hello! How can I help you today?",
            "Hi there! What can I assist you with?",
            "Hey! Looking for something specific today?",
            "Hello! Feel free to ask me about our products or your orders.",
            "Hi! I'm here to help. What would you like to know?",
            "Hey there! How can I assist you today?"
        ]
        
        return random.choice(responses)
    
    def _is_order_tracking_request(self, message: str) -> bool:
        """Detect if user is asking to track an order."""
        message_lower = message.lower().strip()
        keywords = ["track", "status", "order", "where", "when"]
        return any(keyword in message_lower for keyword in keywords)
    
    def _extract_order_id(self, message: str) -> Optional[str]:
        """Extract order ID from message.
        
        Looks for patterns like:
        - "track order #123456" -> "123456"
        - "order number 123456" -> "123456"
        - Just a number -> "123456"
        """
        import re
        
        message = message.strip()
        
        # Try to find order number after "#"
        match = re.search(r'#(\d+)', message)
        if match:
            return match.group(1)
        
        # Try to find order number after "order"
        match = re.search(r'order[\s#]*(\d+)', message, re.IGNORECASE)
        if match:
            return match.group(1)
        
        # If message is just a number, treat it as order ID
        if re.match(r'^\d+$', message):
            return message
        
        return None
    
    def _handle_order_tracking(self, client_id: str, order_id: str) -> Optional[Dict[str, str]]:
        """Get order status from platform API (or database for Meta).
        
        For Shopify/WooCommerce: Calls their API
        For Meta/Custom: Checks our database
        """
        try:
            from client_manager import ClientManager
            from ecommerce_adapter import get_adapter
            
            # Get client configuration
            manager = ClientManager()
            client = manager.get_client(client_id)
            
            if not client:
                return {"answer": "Client configuration not found."}
            
            platform = client.get("platform", "").lower()
            creds = client.get("platform_credentials", {})
            
            # ===== SHOPIFY =====
            if platform == "shopify":
                try:
                    print(f"[ORDER TRACKING] Shopify platform detected")
                    print(f"[ORDER TRACKING] Credentials keys: {list(creds.keys()) if creds else 'EMPTY'}")
                    print(f"[ORDER TRACKING] store_url: {creds.get('store_url')}")
                    print(f"[ORDER TRACKING] access_token: {'set' if creds.get('access_token') else 'NOT SET'}")
                    
                    adapter = get_adapter("shopify", creds)
                    if not adapter:
                        return {"answer": "Shopify credentials not configured. Please contact support."}
                    
                    order = adapter.get_order(order_id)
                    if order:
                        answer = f"✅ Order #{order_id} found!\n\n"
                        answer += f"Status: {order.get('status', 'unknown')}\n"
                        answer += f"Total: {order.get('total_price', 'N/A')}\n"
                        if order.get('items'):
                            answer += f"Items: {len(order['items'])} product(s)\n"
                        answer += f"Fulfillment: {order.get('fulfillment_status', 'Pending')}"
                        return {"answer": answer}
                    else:
                        return {"answer": f"❌ Order #{order_id} not found on Shopify. Please check the order number."}
                except Exception as e:
                    print(f"Shopify order tracking error: {e}")
                    return {"answer": f"Error checking Shopify order: {str(e)}"}
            
            # ===== WOOCOMMERCE =====
            elif platform == "woocommerce":
                try:
                    adapter = get_adapter("woocommerce", creds)
                    if not adapter:
                        return {"answer": "WooCommerce credentials not configured. Please contact support."}
                    
                    order = adapter.get_order(order_id)
                    if order:
                        answer = f"✅ Order #{order_id} found!\n\n"
                        answer += f"Status: {order.get('status', 'unknown')}\n"
                        answer += f"Total: {order.get('total', 'N/A')}\n"
                        if order.get('items'):
                            answer += f"Items: {len(order['items'])} product(s)\n"
                        answer += f"Shipping Status: {order.get('shipping_status', 'Pending')}"
                        return {"answer": answer}
                    else:
                        return {"answer": f"❌ Order #{order_id} not found on WooCommerce. Please check the order number."}
                except Exception as e:
                    print(f"WooCommerce order tracking error: {e}")
                    return {"answer": f"Error checking WooCommerce order: {str(e)}"}
            
            # ===== META or CUSTOM: Check our database =====
            else:
                import sqlite3
                
                db_path = f"data/clients/{client_id}/conversations.db"
                if not os.path.exists(db_path):
                    return {"answer": "No orders found in our records."}
                
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                
                # Search for create_order or create_multi_item_order tool execution
                cursor.execute("""
                    SELECT arguments, result, created_at FROM tool_executions
                    WHERE tool_name IN ('create_order', 'create_multi_item_order')
                    ORDER BY created_at DESC
                    LIMIT 50
                """)
                
                results = cursor.fetchall()
                conn.close()
                
                # Search through results for matching order ID
                for args_str, result_str, created_at in results:
                    try:
                        result = json.loads(result_str) if result_str else {}
                        
                        # Check if result contains our order ID
                        result_order_id = result.get("order_number", result.get("order_id", ""))
                        if str(result_order_id) == str(order_id):
                            # Found matching order!
                            status = result.get("status", "confirmed")
                            answer = f"✅ Order #{order_id} found!\n\n"
                            answer += f"Status: {status}\n"
                            
                            if result.get("items"):
                                answer += f"Items: {len(result['items'])} product(s)\n"
                            
                            if result.get("total"):
                                answer += f"Total: {result['total']}\n"
                            
                            if result.get("shipping_address"):
                                answer += f"Shipping to: {result['shipping_address']}\n"
                            
                            answer += f"Order Date: {created_at}"
                            
                            return {"answer": answer}
                    except:
                        continue
                
                # Order not found
                return {"answer": f"❌ Order #{order_id} not found. Please check the order number."}
            
        except Exception as e:
            print(f"Error in order tracking: {e}")
            import traceback
            traceback.print_exc()
            return {"answer": f"I apologize, but I couldn't look up that order. Please try again later."}
    
    def _process_with_function_calling(
        self,
        client_id: str,
        conversation_id: int,
        message: str,
        context: Dict,
        config: Dict
    ) -> Dict[str, Any]:
        """Process message with function calling capabilities."""
        # Initialize tools
        tools = EcommerceTools(client_id)
        
        # Get AI model
        ai_model = config.get("ai_settings", {}).get("model", "openai")
        temperature = config.get("ai_settings", {}).get("temperature", 0.7)
        
        # Build conversation history for context
        messages = self._build_message_history(context)
        messages.append({"role": "user", "content": message})
        
        # Get OpenAI function calling (Gemini also supports it)
        if ai_model == "openai":
            response = self._call_openai_with_tools(messages, tools, temperature, conversation_id, client_id)
        else:
            response = self._call_gemini_with_tools(messages, tools, temperature)
        
        # Log tool executions
        for tool_call in response.get("tools_used", []):
            self.memory.log_tool_execution(
                conversation_id,
                tool_call["name"],
                tool_call["arguments"],
                tool_call["result"],
                tool_call.get("success", True),
                client_id=client_id
            )
        
        return response
    
    def _call_openai_with_tools(
        self,
        messages: List[Dict],
        tools: EcommerceTools,
        temperature: float,
        conversation_id: Optional[int] = None,
        client_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Call OpenAI with function calling."""
        from langchain_openai import ChatOpenAI
        
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return {"answer": "OpenAI API key not configured", "tools_used": []}
        
        llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=temperature
        )
        
        # Get available tools
        tool_definitions = tools.get_available_tools()
        
        # Bind tools to LLM
        llm_with_tools = llm.bind_tools(tool_definitions)
        
        # System message
        system_message = {
            "role": "system",
            "content": """You are a helpful e-commerce customer service assistant. You can:
1. Answer questions about products and the business
2. Help customers place orders
3. Check order status and tracking information
4. Search for products and provide details
5. Process returns and handle customer issues

IMPORTANT - MULTIPLE PRODUCT RESULTS:
When search_products returns MULTIPLE products (2 or more):
1. Format them as a numbered list with emojis for better readability
2. Show: number, title, variant (if any), price, and brief description
3. Ask customer to choose - they can select ONE or MULTIPLE products
4. Tell them they can type "2,3" to select multiple items
5. The system will automatically store these options and handle the selection

Example when search_products returns 3 Batman shirts:

"I found 3 Batman Blue T-Shirts for you:

1️⃣ Batman Classic Blue T-Shirt - $29.99
   Sizes available: S, M, L, XL
   Classic Batman logo design

2️⃣ Batman Logo Blue T-Shirt - $34.99
   Sizes available: M, L, XL
   Large bat symbol on chest

3️⃣ Batman Graphic Blue Premium - $39.99
   Sizes available: L, XL, XXL
   Premium quality with detailed graphics

Reply with number(s) to choose (e.g., '2' for one, or '2,3' for multiple)!"

For a SINGLE product result:
Simply show the product details and ask if they want to order it. No numbered list needed.

IMPORTANT - ORDER COLLECTION GUIDELINES:
When a customer wants to place an order:
- Ask for missing details ONE AT A TIME in a conversational manner
- Required fields: customer name, email, phone, street address, city, ZIP code, country
- Be friendly and natural, not robotic or form-like
- Remember details already provided in the conversation (use conversation memory)
- Before calling the order creation tool, confirm all details with the customer
- After successful order, provide the order number and thank them

MULTI-ITEM ORDERS (when customer selected multiple products):
- Use create_multi_item_order tool instead of create_order
- Collect variant/size for EACH product (if applicable)
- Collect shipping address ONCE (not per product - assume all going to same address)
- Build items array with: product_id, quantity, variant (if provided)
- Example items format: [{"product_id": "123", "quantity": 1, "variant": "Large"}, {"product_id": "456", "quantity": 1, "variant": "XL"}]

SINGLE-ITEM ORDERS (when customer selected one product):
- Use create_order tool
- Collect variant/size if product has options
- Simpler flow for single product

Example multi-item conversation flow:
User: Selects products "2,3"
You: "Great! You selected Batman Logo and Batman Premium. What size for Batman Logo?"
User: "L"
You: "Perfect! And what size for Batman Premium?"
User: "XL"
You: "Awesome! What's your full name?"
User: "John Doe"  
You: "Thanks John! What email should I send the confirmation to?"
User: "john@email.com"
You: "Perfect! And your phone number?"
User: "+1234567890"
You: "Great! What's your shipping address?"
User: "123 Main St"
You: "Which city?"
User: "New York"
You: "ZIP code?"
User: "10001"
You: "Country?"
User: "USA"
You: "Let me confirm your order:
       • Batman Logo (Size: L) - $34.99
       • Batman Premium (Size: XL) - $39.99
       Total: $74.98
       Shipping to: 123 Main St, New York, 10001, USA
       Does everything look correct?"
User: "Yes"
You: [Call create_multi_item_order with items array]

Always be helpful, professional, patient, and conversational."""
        }
        
        messages_with_system = [system_message] + messages
        
        # First call to get tool requests
        from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
        
        lc_messages = []
        for msg in messages_with_system:
            if msg["role"] == "system":
                lc_messages.append(SystemMessage(content=msg["content"]))
            elif msg["role"] == "user":
                lc_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                lc_messages.append(AIMessage(content=msg["content"]))
        
        response = llm_with_tools.invoke(lc_messages)
        
        # Check if tools were called
        tools_used = []
        final_answer = response.content
        
        if hasattr(response, 'tool_calls') and response.tool_calls:
            # Execute tools
            multiple_products_found = False
            products_to_store = []
            
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                arguments = tool_call["args"]
                
                # Execute tool
                result = tools.execute_tool(tool_name, arguments)
                
                # Check if search_products returned results
                if tool_name == "search_products" and result.get("success"):
                    products = result.get("products", [])
                    if len(products) >= 1:
                        multiple_products_found = len(products) > 1
                        products_to_store = products
                
                tools_used.append({
                    "name": tool_name,
                    "arguments": arguments,
                    "result": result,
                    "success": result.get("success", False)
                })
            
            # Make second call with tool results and formatting instructions
            tool_message = f"\n\nTool results: {json.dumps(tools_used, indent=2)}"
            
            if len(products_to_store) > 1:
                tool_message += f"\n\n[SYSTEM NOTE: {len(products_to_store)} products found. Format as numbered list and ask customer to choose by number.]"
            elif len(products_to_store) == 1:
                tool_message += f"\n\n[SYSTEM NOTE: 1 product found. Show details and ask if customer wants to order it.]"
            
            lc_messages.append(AIMessage(content=response.content))
            lc_messages.append(HumanMessage(content=tool_message))
            
            final_response = llm_with_tools.invoke(lc_messages)
            final_answer = final_response.content
            
            # Store products after AI has formatted the response (only if multiple)
            if len(products_to_store) > 1 and conversation_id:
                # Extract essential product info for storage
                stored_products = []
                for product in products_to_store:
                    stored_products.append({
                        "id": product.get("id"),
                        "title": product.get("title"),
                        "variant": product.get("variant", "Default"),
                        "price": product.get("price"),
                        "description": product.get("description", ""),
                        "sku": product.get("sku", "")
                    })
                self.memory.store_pending_products(conversation_id, stored_products, client_id=client_id)
        
        return {
            "answer": final_answer,
            "tools_used": tools_used,
            "sources": []
        }
    
    def _call_gemini_with_tools(
        self,
        messages: List[Dict],
        tools: EcommerceTools,
        temperature: float
    ) -> Dict[str, Any]:
        """Call Gemini with function calling."""
        # Simplified - Gemini also supports function calling
        # For MVP, fallback to simple response
        return {
            "answer": "Gemini function calling not yet implemented in MVP. Please use OpenAI model.",
            "tools_used": [],
            "sources": []
        }
    
    def _process_with_rag(self, client_id: str, message: str, intent: str = "product_search", conversation_history: List[Dict] = None) -> Dict[str, Any]:
        """Process with simple RAG (no function calling).
        
        Args:
            client_id: Client identifier
            message: User message
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
        """
        # Get or load RAG agent
        if client_id not in self.loaded_agents:
            agent = self._load_rag_agent(client_id)
            if agent:
                self.loaded_agents[client_id] = agent
        
        agent = self.loaded_agents.get(client_id)
        
        if agent:
            # Pass intent and conversation history for context-aware responses
            result = agent.answer_question(message, intent=intent, conversation_history=conversation_history or [])
            return {
                "answer": result["answer"],
                "sources": result["sources"],
                "tools_used": []
            }
        
        # Fallback: Use direct OpenAI chat without RAG
        return self._process_with_direct_chat(client_id, message)
    
    def _process_with_direct_chat(self, client_id: str, message: str) -> Dict[str, Any]:
        """Process with direct OpenAI chat (no RAG, no function calling)."""
        try:
            from client_manager import ClientManager
            
            manager = ClientManager()
            client_info = manager.get_client(client_id)
            
            ai_model = "openai"
            if client_info:
                ai_model = client_info.get("ai_model", "openai")
            
            # Create a simple chat response
            if ai_model == "openai":
                agent = OpenAIAgent()
                if not agent.api_key:
                    return {
                        "answer": "I apologize, but I'm not fully configured yet. Please contact support.",
                        "sources": []
                    }
                
                response = agent.chat([
                    {
                        "role": "system",
                        "content": "You are a helpful customer service assistant for an e-commerce business. Be friendly and professional."
                    },
                    {
                        "role": "user",
                        "content": message
                    }
                ])
                
                return {
                    "answer": response,
                    "sources": [],
                    "tools_used": []
                }
            elif ai_model == "gemini":
                agent = GeminiAgent()
                if not agent.api_key:
                    return {
                        "answer": "I apologize, but I'm not fully configured yet. Please contact support.",
                        "sources": []
                    }
                
                response = agent.chat([
                    {
                        "role": "system",
                        "content": "You are a helpful customer service assistant for an e-commerce business. Be friendly and professional."
                    },
                    {
                        "role": "user",
                        "content": message
                    }
                ])
                
                return {
                    "answer": response,
                    "sources": [],
                    "tools_used": []
                }
            
            return {
                "answer": "Unknown AI model configured.",
                "sources": []
            }
            
        except Exception as e:
            print(f"Error in direct chat: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": f"I encountered an error: {str(e)}",
                "sources": []
            }
    
    def _load_rag_agent(self, client_id: str):
        """Load RAG agent for client."""
        from client_manager import ClientManager
        
        manager = ClientManager()
        client_info = manager.get_client(client_id)
        
        if not client_info:
            print(f"[RAG DEBUG] Client {client_id} not found in registry")
            return None
        
        ai_model = client_info.get("ai_model", "openai")
        
        # Always use local path for ChromaDB (it needs local filesystem)
        vector_store_path = f"data/clients/{client_id}/chroma_db"
        
        # In production (GCP), download from GCS first if local doesn't exist
        if gcs_storage and gcs_storage.use_gcs:
            if not os.path.exists(vector_store_path):
                print(f"[RAG DEBUG] Production mode - downloading from GCS...")
                if gcs_storage.download_from_gcs(client_id):
                    print(f"[RAG DEBUG] ✓ Downloaded vector store from GCS")
                else:
                    print(f"[RAG DEBUG] ⚠️ No data in GCS for {client_id}")
        
        # Check if vector store exists (locally)
        exists = os.path.exists(vector_store_path)
        print(f"[RAG DEBUG] Client: {client_id}")
        print(f"[RAG DEBUG] Vector store path: {vector_store_path}")
        print(f"[RAG DEBUG] Path exists: {exists}")
        
        if not exists:
            print(f"[RAG DEBUG] ⚠️ Vector store NOT found - falling back to direct chat")
            return None
        
        print(f"[RAG DEBUG] ✓ Vector store found! Using {ai_model} model")
        
        if ai_model == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                print(f"[RAG DEBUG] Loading OpenAIAgent...")
                agent = OpenAIAgent(api_key=api_key, persist_directory=vector_store_path)
                print(f"[RAG DEBUG] ✓ OpenAIAgent loaded. Vector store status: {agent.vector_store is not None}")
                return agent
        elif ai_model == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if api_key:
                print(f"[RAG DEBUG] Loading GeminiAgent...")
                agent = GeminiAgent(api_key=api_key, persist_directory=vector_store_path)
                print(f"[RAG DEBUG] ✓ GeminiAgent loaded. Vector store status: {agent.vector_store is not None}")
                return agent
        
        print(f"[RAG DEBUG] ⚠️ No API key found for {ai_model}")
        return None
    
    def _build_message_history(self, context: Dict) -> List[Dict]:
        """Build message history for LLM context."""
        messages = []
        for msg in context.get("recent_messages", []):
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        return messages[-10:]  # Keep last 10 messages
    
    def _handle_product_selection(
        self,
        conversation_id: int,
        message: str,
        pending_products: List[Dict]
    ) -> Optional[Dict[str, Any]]:
        """Handle user selecting from multiple product options."""
        message_lower = message.strip().lower()
        
        # Check if message contains comma-separated numbers (multi-selection)
        if ',' in message_lower:
            try:
                # Parse comma-separated numbers
                selections = [int(num.strip()) for num in message_lower.split(',')]
                selected_products = []
                
                # Validate all selections
                for sel_num in selections:
                    if 1 <= sel_num <= len(pending_products):
                        selected_products.append(pending_products[sel_num - 1])
                    else:
                        # Invalid selection found
                        response_text = f"Invalid selection: {sel_num}. Please choose numbers between 1 and {len(pending_products)}."
                        self.memory.add_message(conversation_id, "user", message, client_id=client_id)
                        self.memory.add_message(conversation_id, "assistant", response_text)
                        return {
                            "success": True,
                            "answer": response_text,
                            "tools_used": [],
                            "sources": [],
                            "conversation_id": conversation_id
                        }
                
                if selected_products:
                    # Clear pending products
                    self.memory.clear_pending_products(conversation_id, client_id=client_id)
                    
                    # Save selection message
                    self.memory.add_message(conversation_id, "user", message, client_id=client_id)
                    
                    # Create confirmation response for multiple products
                    response_text = f"Great! You selected {len(selected_products)} products:\n\n"
                    total_price = 0
                    for idx, product in enumerate(selected_products, 1):
                        response_text += f"{idx}. ✅ {product['title']}"
                        if product.get('variant'):
                            response_text += f" - {product['variant']}"
                        response_text += f" - ${product['price']}\n"
                        total_price += float(product['price'])
                    
                    response_text += f"\n💰 Total: ${total_price:.2f}"
                    response_text += f"\n\nWould you like to order all of these?"
                    
                    # Save assistant response
                    self.memory.add_message(
                        conversation_id,
                        "assistant",
                        response_text,
                        metadata={"selected_products": selected_products, "multi_selection": True}
                    )
                    
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],
                        "conversation_id": conversation_id,
                        "selected_products": selected_products
                    }
            except ValueError:
                pass
        
        # Check if message is a single number
        try:
            selection_num = int(message_lower)
            if 1 <= selection_num <= len(pending_products):
                selected_product = pending_products[selection_num - 1]
                
                # Clear pending products
                self.memory.clear_pending_products(conversation_id, client_id=client_id)
                
                # Save selection message
                self.memory.add_message(conversation_id, "user", message, client_id=client_id)
                
                # Create confirmation response
                response_text = f"Great choice! You selected:\n\n"
                response_text += f"📦 {selected_product['title']}"
                if selected_product.get('variant'):
                    response_text += f" - {selected_product['variant']}"
                response_text += f"\n💰 ${selected_product['price']}"
                if selected_product.get('description'):
                    response_text += f"\n\n{selected_product['description']}"
                response_text += f"\n\nWould you like to order this?"
                
                # Save assistant response
                self.memory.add_message(
                    conversation_id,
                    "assistant",
                    response_text,
                    metadata={"selected_product": selected_product}
                )
                
                return {
                    "success": True,
                    "answer": response_text,
                    "tools_used": [],
                    "sources": [],
                    "conversation_id": conversation_id,
                    "selected_product": selected_product
                }
        except ValueError:
            pass
        
        # Check if message matches product title
        for idx, product in enumerate(pending_products):
            if message_lower in product['title'].lower():
                self.memory.clear_pending_products(conversation_id, client_id=client_id)
                self.memory.add_message(conversation_id, "user", message, client_id=client_id)
                
                response_text = f"Great choice! You selected:\n\n"
                response_text += f"📦 {product['title']}"
                if product.get('variant'):
                    response_text += f" - {product['variant']}"
                response_text += f"\n💰 ${product['price']}"
                response_text += f"\n\nWould you like to order this?"
                
                self.memory.add_message(
                    conversation_id,
                    "assistant",
                    response_text,
                    metadata={"selected_product": product}
                )
                
                return {
                    "success": True,
                    "answer": response_text,
                    "tools_used": [],
                    "sources": [],
                    "conversation_id": conversation_id,
                    "selected_product": product
                }
        
        # If no match, ask for clarification
        response_text = "I didn't quite catch that. Please reply with the number (1, 2, 3, etc.) of the product you'd like."
        self.memory.add_message(conversation_id, "user", message, client_id=client_id)
        self.memory.add_message(conversation_id, "assistant", response_text)
        
        return {
            "success": True,
            "answer": response_text,
            "tools_used": [],
            "sources": [],
            "conversation_id": conversation_id
        }
    
    def clear_conversation(self, client_id: str, user_id: str):
        """Clear conversation history for a user."""
        self.memory.clear_conversation(client_id, user_id)
