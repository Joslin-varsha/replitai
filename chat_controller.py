"""
Chat Controller
Single conversational agent with memory + function calling
"""

import os
import json
import re
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

from conversation_memory import ConversationMemory
from client_config import ClientConfig
from ecommerce_tools import EcommerceTools
from ai_agent import OpenAIAgent, GeminiAgent, PineconeAgent
from pinecone_storage import pinecone_storage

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
        message: str,
        ai_model: str = "openai",
        client_info: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Process a chat message with memory and function calling.
        
        Args:
            client_id: Client ID
            user_id: User ID (phone number or chat ID)
            message: User's message
            ai_model: The AI model to use (openai or gemini)
        
        Returns:
            Dictionary with response and metadata
        """
        try:

            # Merge client info from headers with stored configuration.
            config = self._get_merged_config(client_id, client_info)
            ai_model = config.get("ai_model", ai_model)

            # Get user context (recent messages, summaries, etc.)
            context = self.memory.get_user_context(client_id, user_id)
            recent_messages = context.get("recent_messages", [])
            
            # Normalize message for consistent comparison
            message_lower = message.lower().strip()
            
            # Extract basic info
            conversation_id = context["conversation_id"]
            
            
            # --- REPETITION CHECK (Silence duplicates) ---
            last_user_msg = next((m['content'].lower().strip() for m in reversed(recent_messages) if m['role'] == 'user'), None)
            if last_user_msg == message_lower:
                print(f"[CHAT_CONTROLLER] Duplicate message detected: '{message_lower}'. Returning empty response.")
                return {
                    "success": True, 
                    "answer": "", 
                    "is_empty": True,
                    "conversation_id": conversation_id
                }

            # Save user message
            self.memory.add_message(conversation_id, "user", message, client_id=client_id)
            
            # Reject 1-letter non-digits before doing any expensive AI or RAG
            if len(message_lower) == 1 and not message_lower.isdigit():
                print(f"[CHAT_CONTROLLER] Single character junk detected: '{message_lower}'. Returning empty response.")
                return {
                    "success": True, 
                    "answer": "", 
                    "is_empty": True,
                    "conversation_id": conversation_id
                }
            
            # 1. Check if conversation is waiting for order ID (Check before product selection)
            last_intent = context.get("last_intent")
            if last_intent == "waiting_for_order_id":
                # User might ask WHY we need the order number
                if any(kw in message.lower() for kw in ["why", "purpose", "what for", "reason"]):
                    explanation = "I need your Order Number so I can access our real-time tracking system, check the current location of your package, and give you an accurate delivery estimate. 😊"
                    explanation += "\n\nYou can find it in your order confirmation email!"
                    self.memory.add_message(conversation_id, "assistant", explanation, client_id=client_id)
                    return {
                        "success": True, "answer": explanation, "tools_used": [], "sources": [], "conversation_id": conversation_id
                    }

                # Check if this message is just a number (order ID)
                order_id = self._extract_order_id(message)
                
                # If no ID found by regex but message is a long single non-space string WITH at least one digit, treat as ID
                if not order_id and len(message.strip()) >= 5 and ' ' not in message.strip() and any(c.isdigit() for c in message):
                    order_id = message.strip()

                if order_id:
                    order_response = self._handle_order_tracking(client_id, order_id, config=config)
                    if order_response:
                        answer = order_response["answer"]
                        
                        # Only clear the waiting intent if the order was actually FOUND
                        # (Checking for 'found' or 'Status:' which are always present in success responses)
                        if "✅" in answer and "found" in answer.lower():
                            self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                        else:
                            # Still not found? Keep the state so they can try again
                            answer += "\n\n👉 Please double-check your order number and try again, or let me know if you need help with something else! 😊"
                            
                        # Save assistant response
                        self.memory.add_message(
                            conversation_id,
                            "assistant",
                            answer,
                            client_id=client_id
                        )
                        return {
                            "success": True,
                            "answer": answer,
                            "tools_used": [],
                            "sources": [],
                            "conversation_id": conversation_id
                        }
                else:
                    # If there are NO digits, it's a change of topic (e.g. product search)
                    has_digits = any(c.isdigit() for c in message)
                    clean_words = message_lower.replace(',', '').replace('.', '').replace('?', '').split()
                    is_canceling = any(word in clean_words for word in ["cancel", "stop", "nevermind", "no", "exit", "quit"])
                    
                    if is_canceling:
                        self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                        response_text = "No problem! What else can I help you with?"
                        self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                        return {
                            "success": True,
                            "answer": response_text,
                            "tools_used": [],
                            "sources": [],
                            "conversation_id": conversation_id
                        }
                    elif not has_digits:
                        # User is changing topic! Clear the waiting state and let it fall through
                        self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                    else:
                        # Check if this looks like a product selection (e.g. "2nd", "1st", "3", "4th")
                        # rather than an order ID attempt — short inputs with ordinal patterns
                        import re as _re
                        is_product_selection = (
                            len(message.strip()) <= 3 or
                            bool(_re.match(r'^\d{1,2}(?:st|nd|rd|th)?$', message.strip(), _re.IGNORECASE))
                        )
                        if is_product_selection:
                            # Clear waiting state and let it fall through to pending products check
                            self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                        else:
                            response_text = "That doesn't look like a valid order number. Could you please double-check and send your Order ID again? 🔢"
                            self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                            return {
                                "success": True,
                                "answer": response_text,
                                "tools_used": [],
                                "sources": [],
                                "conversation_id": conversation_id
                            }

            # 2. Check if waiting for handoff purpose
            if last_intent == "waiting_for_handoff_purpose":
                # Any response here is considered the purpose, unless they just repeat "agent"
                agent_keywords = ['agent', 'human', 'person', 'customer service', 'support team', 'talk to', 'chat with']
                is_just_repeating = len(message.split()) <= 3 and any(ak in message.lower() for ak in agent_keywords)
                
                if is_just_repeating:
                    response_text = "I understand you want to speak with a human. To make sure I connect you with the right specialist, could you briefly describe the issue (e.g., damaged item, refund request, delivery delay)? 👨‍💼"
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {"success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id}
                
                # We have a purpose! Proceed to handoff
                response_text = f"Thank you for that information. I'm handing you over to our customer service team now regarding your request. A human agent will be with you shortly! 👨‍💼"
                self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                return {"success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "handoff_to_agent": True}

            # 3. Check if waiting for "not found" handoff confirmation
            if last_intent == "waiting_for_not_found_handoff":
                print(f"[DEBUG] State: waiting_for_not_found_handoff. Message: '{message_lower}'")
                affirmative = ['yes', 'yeah', 'yep', 'sure', 'ok', 'okay', 'y', 'correct', 'handoff', 'agent', 'human', 'pls', 'please']
                negative = ['no', 'nay', 'nope', 'not now', 'nevermind', 'n', 'stop']
                
                # Check if message contains any affirmative words (more flexible than exact split)
                is_affirmative = any(word in message_lower for word in affirmative)
                is_negative = any(word in message_lower for word in negative)
                
                print(f"[DEBUG] is_affirmative: {is_affirmative}, is_negative: {is_negative}")
                
                if is_affirmative and not is_negative:
                    response_text = "I understand. I'm handing you over to our customer service team now. A human agent will be with you shortly to help you find what you need! 👨‍💼"
                    self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {"success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "handoff_to_agent": True}
                elif is_negative:
                    response_text = "No problem! 😊 What else can I help you find today?"
                    self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {"success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id}
                else:
                    # User said something else, clear state and let it fall through to normal processing
                    print(f"[DEBUG] Non-committal response. Clearing handoff state.")
                    self.memory.update_conversation_summary(conversation_id, None, None, client_id=client_id)

            
            # Initialize total usage tracking
            total_usage = []
            
            # --- QUICK GREETING & THANK YOU CHECK (Save AI Cost) ---
            greetings = [
    'hi', 'hello', 'hey', 'hey there', 'hii', 'heyy', 'helloo',
    'good morning', 'gm', 'gud mrng',
    'good afternoon',
    'good evening', 'ge',
    'hola', 'namaste', 'vanakkam',
    'yo', 'sup', 'whats up', "what's up", 'watsup',
    'hi bro', 'hello bro', 'hey dude',
    'hi friend', 'hello dear',
    'greetings', 'start', 'begin',
    'anyone there', 'are you there'
]
            thanks = [
    'thank you', 'thanks', 'thx', 'tks', 'thankyou',
    'thanks a lot', 'thank you so much', 'many thanks',
    'thanks buddy', 'thanks bro', 'ty',
    'appreciate it', 'much appreciated',
    'thanks a ton', 'thanks a bunch',
    'grateful', 'i appreciate it'
]
            
            intent = None
            intent_usage = None
            
            if message_lower in greetings:
                intent = 'greeting'
                intent_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "keyword_match"}
            elif message_lower in thanks:
                intent = 'thank_you'
                intent_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "keyword_match"}
            
            if not intent:
                # Use AI to detect user intent (Context-aware)
                conversation_history = self._build_message_history(context)
                intent, intent_usage = self._detect_intent_with_ai(message, history=conversation_history)
            
            total_usage.append(intent_usage)
            
            # --- OVERRIDE INTENT FOR FAQS ---
            # Broad FAQ keywords that should ALWAYS trigger general_question if no Order ID is present.
            # This prevents AI from misclassifying policy questions as product searches or commands.
            explicit_faqs = [
                'status of my order', 'can i change my order', 'how long does it take',
                'payment method', 'track my package', "what if i'm not home", "what if i am not home",
                'accept returns', 'exchange an item', 'are returns free', 'process a return',
                'physical store', 'fast shipping', 'where do you ship', 'change my order',
                'location', 'address', 'registration number', 'ceo', 'registration',
                'phone number', 'contact number', 'office number', 'store', 'open', 'days',
                'sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday',
                'warranty', 'guarantee', 'ship to', 'shipping to', 'delivery to', 'ship', 'shipping',
                'usa', 'india', 'cancel', 'return', 'refund', 'exchange', 'payment', 'method',
                'track', 'status', 'money back', 'bulk', 'wholesale', 'deliver', 'delivery',
                'village', 'town', 'city', 'hiring', 'job', 'work', 'career', 'collaborate',
                'partnership', 'partner', 'resell', 'dropship', 'tax', 'gst', 'bill', 'invoice'
            ]
            
            if any(faq in message_lower for faq in explicit_faqs):
                temp_order_id = self._extract_order_id(message, history=conversation_history)
                if not temp_order_id:
                    print(f"[CHAT_CONTROLLER] Overriding AI intent '{intent}' to 'general_question' for keyword match.")
                    intent = 'general_question'

            # --- PRODUCT SELECTION & COMPARISON LOGIC ---
            # We only try selecting by number/name if the intent is NOT a new search or tracking flow.
            search_intents = ['product_search', 'search_by_attribute', 'search_by_category', 'order_tracking', 'store_inquiry']
            pending_products = self.memory.get_pending_products(conversation_id, client_id=client_id)
            
            if pending_products:
                # Identify if the message is a selection attempt (number/ordinal)
                is_selection = self._is_selection_styled_message(message_lower, len(pending_products))
                
                if intent in search_intents and not is_selection:
                    # Clear stale results immediately for new searches
                    print(f"[CHAT_CONTROLLER] New search intent '{intent}' detected (not a selection). Clearing stale memory.")
                    self.memory.clear_pending_products(conversation_id, client_id=client_id)
                    pending_products = None
                else:
                    # Handle comparisons
                    comparison_keywords = ["compare", "difference", "vs", "better", "comparison"]
                    if any(kw in message_lower for kw in comparison_keywords):
                        indices = self._extract_multi_indices(message_lower, len(pending_products))
                        if len(indices) >= 2:
                            titles = [f"\"{pending_products[idx].get('product', pending_products[idx].get('title', 'Unknown'))}\"" for idx in indices]
                            message = f"Compare {' and '.join(titles)}"
                            print(f"[CHAT_CONTROLLER] Enriched comparison query: '{message}'")
                        elif len(pending_products) >= 2 and len(message.split()) <= 3:
                            # Default to the first two products ONLY if the message is short (e.g., "compare", "compare these")
                            titles = [f"\"{pending_products[idx].get('product', pending_products[idx].get('title', 'Unknown'))}\"" for idx in range(2)]
                            message = f"Compare {' and '.join(titles)}"
                            print(f"[CHAT_CONTROLLER] Enriched comparison query (default first 2): '{message}'")
                    else:
                        selection_result = self._handle_product_selection(
                            conversation_id, message, pending_products, client_id, client_info=client_info
                        )
                        if selection_result:
                            return selection_result

            # --- SINGLE LETTER / JUNK FILTERING ---
            # If message is a single letter (not a number) and fallback/search, don't trigger a massive search.
            if len(message_lower) == 1 and message_lower.isalpha():
                intent = 'fallback'
                print(f"[CHAT_CONTROLLER] Single character junk detected: '{message_lower}'. Forcing fallback.")

            print(f"\n[CHAT_CONTROLLER] Detected intent: '{intent}' for message: '{message}'")
            
            # --- EXTRACT SELECTED PRODUCT FROM MEMORY (for context-aware follow-ups) ---
            # This runs ONCE, early, so all intent handlers below can use it.
            memory_selected_product = None
            if intent in ['check_availability', 'place_order', 'product_details', 'confirmation']:
                # Detect if this is a contextual follow-up referencing a previously shown product
                followup_keywords = ['buy', 'order', 'purchase', 'get it', 'more', 'details', 'available', 'stock', 'yes', 'ok', 'sure', 'want', 'need', 'how to', 'can i']
                
                word_list = [w.strip('?.!,') for w in message_lower.split()]
                has_strong_ref = any(ref in word_list for ref in ['this', 'it', 'that', 'these', 'those'])
                
                # A message is a contextual follow-up if:
                # 1. It is a confirmation intent
                # 2. OR it contains a strong reference word ('is this available?')
                # 3. OR it is very short (<= 4 words) and implies an action ('available?', 'how to buy')
                is_contextual_followup = False
                
                if intent == 'confirmation':
                    is_contextual_followup = True
                elif has_strong_ref:
                    is_contextual_followup = True
                elif len(word_list) <= 4 and any(kw in message_lower for kw in followup_keywords):
                    is_contextual_followup = True
                
                print(f"[CHAT_CONTROLLER] Contextual follow-up check: {is_contextual_followup} (words: {len(word_list)}, ref: {has_strong_ref})")
                
                if is_contextual_followup:
                    # STRATEGY: Find the MOST RECENT assistant message that has product info.
                    # This prevents stale selected_product from old messages overriding newer search results.
                    for msg in reversed(recent_messages):
                        if msg["role"] == "assistant" and msg.get("metadata"):
                            meta = msg["metadata"]
                            if isinstance(meta, str):
                                try: meta = json.loads(meta)
                                except: continue
                            
                            # Skip messages with no product info at all
                            has_selected = bool(meta.get("selected_product"))
                            sources = meta.get("sources", [])
                            has_sources = isinstance(sources, list) and len(sources) > 0
                            
                            if not has_selected and not has_sources:
                                continue  # Skip non-product messages (e.g., order tracking, greetings)
                            
                            print(f"[CHAT_CONTROLLER] Memory scan: found assistant msg with selected_product={has_selected}, sources_count={len(sources) if has_sources else 0}")
                            
                            sel_prod = None
                            
                            # PRIORITY: sources from last search OVER old selected_product
                            # This handles: user searched Batman → got sources → then says "buy this"
                            if has_sources:
                                if len(sources) == 1:
                                    sel_prod = sources[0]
                                    print(f"[CHAT_CONTROLLER] Memory: using single source product")
                                elif is_contextual_followup:
                                    sel_prod = sources[0]
                                    print(f"[CHAT_CONTROLLER] Memory: contextual follow-up, using first of {len(sources)} sources")
                                else:
                                    print(f"[CHAT_CONTROLLER] Memory: {len(sources)} sources but not a follow-up, skipping")
                                    break  # Multiple products shown, user hasn't picked one
                            elif has_selected:
                                sel_prod = meta["selected_product"]
                                print(f"[CHAT_CONTROLLER] Memory: using selected_product from metadata")
                            
                            if sel_prod:
                                if isinstance(sel_prod, str):
                                    try: sel_prod = json.loads(sel_prod)
                                    except: continue
                                if isinstance(sel_prod, dict):
                                    memory_selected_product = sel_prod
                                    break
                            else:
                                break  # Found a product message but couldn't extract — stop scanning
                
                if memory_selected_product:
                    print(f"[CHAT_CONTROLLER] Found selected product in memory: {memory_selected_product.get('title', memory_selected_product.get('product', 'Unknown'))}")
                    
                    # VALIDATION: Ensure memory product matches user's CURRENT query keywords.
                    # Prevents stale memory from showing wrong product.
                    # e.g., user says "I want to buy batman t-shirt" but memory has "Dhoni T-shirt"
                    _stop_words = {
                        'i', 'want', 'to', 'buy', 'order', 'purchase', 'get', 'this', 'it',
                        'that', 'one', 'the', 'a', 'an', 'how', 'can', 'please', 'need', 'like',
                        'would', 'place', 'make', 'do', 'some', 'me', 'help', 'is', 'are',
                        'what', 'about', 'for', 'of', 'in', 'my', 'on', 'more', 'tell',
                        'check', 'show', 'see', 'find', 'looking', 'available', 'stock', 'yes', 'ok'
                    }
                    _msg_keywords = [w for w in message_lower.replace('?','').replace('!','').replace('.','').split()
                                     if w not in _stop_words and len(w) > 2]
                    
                    if _msg_keywords:
                        _mem_name = (memory_selected_product.get('title') or memory_selected_product.get('product', '')).lower()
                        # If user mentions a DIFFERENT product name than what's in memory, CLEAR context.
                        if not any(kw in _mem_name for kw in _msg_keywords):
                            print(f"[CHAT_CONTROLLER] Memory product '{_mem_name}' does not match context keywords {_msg_keywords}. Clearing stale memory.")
                            memory_selected_product = None
                else:
                    print(f"[CHAT_CONTROLLER] No product found in memory for intent '{intent}'")

            
            # Handle confirmation (yes/ok) after reservation question
            if intent == 'confirmation' and last_intent != "waiting_for_order_id":
                # Check history to see what was discussed
                history = self._build_message_history(context)
                history_text = "\n".join([f"{m['role']}: {m['content']}" for m in history])
                
                # If we just asked about reservation, acknowledge it
                if "reserve one for you?" in history_text.lower() or "reserve this for you?" in history_text.lower():
                    # Clear selection state
                    if pending_products:
                        self.memory.clear_pending_products(conversation_id, client_id=client_id)
                    
                    config = self._get_merged_config(client_id, client_info)
                    platform_creds = config.get("platform_credentials") or {}
                    store_url = platform_creds.get("store_url", "")
                    if store_url:
                        store_url = store_url.rstrip("/")
                    
                    response_text = "Awesome choice! I've noted your reservation. 📦\n\n"
                    if store_url:
                        response_text += f"🔗 To secure your item, please complete your checkout here: {store_url} \n\n"
                    else:
                        response_text += "Please visit our website to complete your purchase. \n\n"
                    response_text += "Once you've placed your order, just let me know your order number so I can keep a close eye on it for you! 😊"
                    
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {"success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id}

            # --- CLEAR STALE MEMORY ON NEW TOPIC ---
            # If user starts a new search or tracking flow, clear old product contexts
            # to prevent "carrying forward" a previous product into a new search result.
            search_intents = ['product_search', 'search_by_attribute', 'search_by_category', 'order_tracking', 'store_inquiry']
            if intent in search_intents:
                print(f"[CHAT_CONTROLLER] New search intent '{intent}' detected. Clearing stale memory.")
                memory_selected_product = None
                if pending_products:
                    self.memory.clear_pending_products(conversation_id, client_id=client_id)
                    pending_products = None
            
            # Handle greeting intent
            if intent == 'greeting':
                greeting_response = self._get_greeting_response(message)
                self.memory.add_message(conversation_id, "assistant", greeting_response, client_id=client_id)
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True,
                    "answer": greeting_response,
                    "tools_used": [],
                    "sources": [],  # NO product sources for greetings
                    "conversation_id": conversation_id,
                    "cost": cost
                }

            # --- NEW INTENTS ---
            if intent == 'thank_you':
                response_text = "You're welcome! 😊\nLet me know if you need anything else!"
                self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "cost": cost
                }

            if intent == 'cancel':
                response_text = "❌ No problem, cancelled!\n\n👉 What would you like to do next?"
                self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "cost": cost
                }

            if intent == 'fallback':
                print(f"[CHAT_CONTROLLER] Fallback intent detected. Returning empty response.")
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, 
                    "answer": "", 
                    "is_empty": True,
                    "conversation_id": conversation_id,
                    "cost": cost
                }
            
            if intent == 'spam':
                print(f"[CHAT_CONTROLLER] Spam detected. Returning empty response.")
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, 
                    "answer": "", 
                    "is_empty": True,
                    "conversation_id": conversation_id,
                    "cost": cost
                }
            
            if intent == 'irrelevant':
                platform = config.get("platform", "meta")
                if platform in ["shopify", "woocommerce", "meta"]:
                    response_text = "I'm specialized in helping with our store's products and orders. Please ask me about our catalog or your purchase! 😊"
                else:
                    response_text = "I'm specialized in helping with our course details and admissions. Please ask me about our courses or batches! 🎓"
                
                # Check for consecutive failures to trigger handoff
                history = self._build_message_history(context)
                fail_count = 0
                for h_msg in reversed(history):
                    if h_msg.get('role') == 'assistant':
                        if "specialized" in h_msg.get('content', '').lower() or not h_msg.get('content'):
                            fail_count += 1
                        else:
                            break
                
                if fail_count >= 2: # This is the 3rd time
                    response_text += "\n\nIt seems I'm not able to help with your current request. Would you like to speak with a human agent? 👨‍💻"
                
                self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "cost": cost
                }
            
            if intent == 'latest_offers':
                # For offers, we perform a search in Pinecone's company namespace for keywords like 'offer', 'discount', 'deal'
                print(f"[CHAT_CONTROLLER] Passing intent 'latest_offers' to _process_with_rag")
                
                # We reuse the general_question flow but specifically asking about offers
                response = self._process_with_rag(
                    client_id=client_id,
                    message="What are your latest offers, discounts, or deals today?",
                    intent="general_question",
                    conversation_history=self._build_message_history(context),
                    ai_model=ai_model,
                    client_info=client_info
                )
                
                response_text = response.get("answer") or ""
                if not response_text or "sorry" in response_text.lower() or "don't have any" in response_text.lower():
                    response_text = "Currently, we don't have any specific offers or discount codes active. But stay tuned for our next update! 🔔"
                
                self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                
                # Update total usage with RAG cost
                if response.get("usage"):
                    total_usage.append(response["usage"])
                
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, "answer": response_text, "tools_used": response.get("tools_used", []), "sources": response.get("sources", []), "conversation_id": conversation_id, "cost": cost
                }
            
            if intent == 'handover_to_agent':
                # Check if they already provided a reason in this message
                complaint_keywords = [
                    'damaged', 'broken', 'wrong item', 'refund', 'complaint', 'bad quality', 
                    'not happy', 'waste of money', 'fraud', 'stole', 'delay', 'not received',
                    'delivery address', 'change address', 'payment issue', 'payment failed', 
                    'deducted', 'cancel my order', 'cancel order', 'wrong product', 
                    'late delivery', 'lost', 'missing', 'return product'
                ]
                has_reason = any(ck in message.lower() for ck in complaint_keywords)
                
                if has_reason:
                    response_text = "I'm very sorry to hear that! 😟 I'm handing you over to our customer service team immediately. A human agent will prioritize your request and be with you shortly! 👨‍💼"
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "cost": cost, "handoff_to_agent": True
                    }
                else:
                    # Ask for purpose
                    response_text = "I can certainly help you with that! 😊 Could you please let me know for what purpose you need to speak with an agent (e.g., order damage, wrong product, delivery delay) so I can prepare the right information for you?"
                    self.memory.update_conversation_summary(conversation_id, None, "waiting_for_handoff_purpose", client_id=client_id)
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True, "answer": response_text, "tools_used": [], "sources": [], "conversation_id": conversation_id, "cost": cost
                    }


            # inside ChatController.chat()
            if intent == "check_availability":
                # 1. Check if user provided a numeric ID directly (Product ID or Variant ID)
                # Shopify IDs are typically 10-15 digits, but can vary.
                product_id_match = re.search(r'\b\d{8,18}\b', message)
                product_id = product_id_match.group(0) if product_id_match else None
                
                # Load configuration and tools
                adapter_type = config.get("platform", "shopify")
                adapter = EcommerceTools().create_adapter(adapter_type, config.get("platform_credentials") or {})
                
                try:
                    if product_id and adapter:
                        print(f"[STOCK_CHECK] Direct ID detected: {product_id}. Performing real-time check.")
                        availability = EcommerceTools().check_availability(adapter, product_id)
                        if availability.get("success"):
                            product_data = adapter.get_product(product_id)
                            product_title = product_data.get("title") if product_data else f"ID {product_id}"
                            
                            if availability.get("in_stock"):
                                stock_qty = availability.get('stock_quantity')
                                qty_msg = f"\n🔢 Only {stock_qty} left!" if stock_qty is not None and str(stock_qty) != "N/A" else ""
                                prod_url = product_data.get('url', '') if product_data else ''
                                url_msg = f"\n🔗 {prod_url}" if prod_url else ""
                                response_text = f"Nice choice! 😄\n\n📦 {product_title}\n✅ In Stock{qty_msg}{url_msg}\n\n👉 Want me to reserve one for you?"
                            else:
                                response_text = f"❌ I'm sorry, '{product_title}' is currently out of stock."
                            
                            self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                            cost = self._calculate_total_cost(total_usage)
                            return {
                                "success": True,
                                "answer": response_text,
                                "tools_used": ["direct_api_lookup"],
                                "sources": [],
                                "conversation_id": conversation_id,
                                "cost": cost
                            }
                        else:
                            print(f"[STOCK_CHECK] Direct ID lookup failed: {availability.get('message')}. Falling back to search.")
                except Exception as id_err:
                    print(f"[STOCK_CHECK] Exception during direct ID lookup: {id_err}. Falling back to search.")

                # 2. If no ID or ID not found, check if we have a product in memory
                # When we have memory_selected_product, BYPASS RAG and respond directly
                if memory_selected_product:
                    prod_name = memory_selected_product.get('title') or memory_selected_product.get('product', 'Unknown')
                    prod_url = memory_selected_product.get('url', '')
                    prod_price = memory_selected_product.get('price', memory_selected_product.get('compare_at_price', ''))
                    
                    # Try live API check using product ID from memory
                    product_id_from_memory = None
                    pid = memory_selected_product.get('id', '')
                    if pid:
                        match = re.search(r'\d{8,18}', str(pid))
                        if match:
                            product_id_from_memory = match.group(0)
                    
                    adapter_type = config.get("platform", "shopify")
                    adapter = EcommerceTools().create_adapter(adapter_type, config.get("platform_credentials") or {})
                    
                    if product_id_from_memory and adapter:
                        try:
                            availability = EcommerceTools().check_availability(adapter, product_id_from_memory)
                            if availability.get("success"):
                                if availability.get("in_stock"):
                                    stock_qty = availability.get('stock_quantity')
                                    qty_msg = f"\n🔢 Only {stock_qty} left!" if stock_qty is not None and str(stock_qty) != "N/A" else ""
                                    url_msg = f"\n🔗 {prod_url} 🛍️" if prod_url else ""
                                    response_text = f"Nice choice! 😄\n\n📦 *{prod_name}*\n✅ In Stock{qty_msg}{url_msg}\n\n👉 Want me to reserve one for you?"
                                else:
                                    response_text = f"❌ I'm sorry, *{prod_name}* is currently out of stock."
                            else:
                                url_msg = f"\n🔗 {prod_url} 🛍️" if prod_url else ""
                                price_msg = f"\n💰 {prod_price}" if prod_price else ""
                                response_text = f"📦 *{prod_name}*{price_msg}{url_msg}\n\n✅ This product is listed in our catalog! Visit the link above to check real-time availability.\n\n👉 Want me to help you place an order?"
                        except:
                            url_msg = f"\n🔗 {prod_url} 🛍️" if prod_url else ""
                            price_msg = f"\n💰 {prod_price}" if prod_price else ""
                            response_text = f"📦 *{prod_name}*{price_msg}{url_msg}\n\n✅ This product is listed in our catalog! Visit the link above to check real-time availability.\n\n👉 Want me to help you place an order?"
                    else:
                        # No API access — show what we know from memory
                        url_msg = f"\n🔗 {prod_url} 🛍️" if prod_url else ""
                        price_msg = f"\n💰 {prod_price}" if prod_price else ""
                        response_text = f"📦 *{prod_name}*{price_msg}{url_msg}\n\n✅ This product is listed in our catalog!\n\n👉 Want me to reserve one for you?"
                    
                    self.memory.add_message(
                        conversation_id, "assistant", response_text,
                        metadata={"selected_product": memory_selected_product},
                        client_id=client_id
                    )
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True, "answer": response_text, "tools_used": [],
                        "sources": [], "conversation_id": conversation_id, "cost": cost
                    }

                # 3. No product in memory — check for generic queries
                generic_keywords = ["what is the stock", "check availability", "is it in stock", "is it available", "availability check"]
                message_clean = "".join(c for c in message.lower() if c.isalnum() or c.isspace()).strip()
                
                is_generic = any(kw == message_clean for kw in generic_keywords)
                
                if is_generic:
                    response_text = "Sure! Please provide the Product ID you'd like to check! 🔢"
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],
                        "conversation_id": conversation_id,
                        "cost": cost
                    }

                print(f"[STOCK_CHECK] Natural language product search for stock. Falling through to full agent processing with intent='{intent}'")
            
            # Handle order tracking intent
            if intent == 'order_tracking' or self._is_order_tracking_request(message, history=conversation_history):
                order_id = self._extract_order_id(message, history=conversation_history)
                if order_id:
                    order_response = self._handle_order_tracking(client_id, order_id, config=config)
                    if order_response:
                        # Save assistant response
                        self.memory.add_message(
                            conversation_id,
                            "assistant",
                            order_response["answer"],
                            client_id=client_id,
                            metadata={"order_id": order_id} # Save for follow-ups
                        )
                        cost = self._calculate_total_cost(total_usage)
                        return {
                            "success": True,
                            "answer": order_response["answer"],
                            "tools_used": [],
                            "sources": [],  # NO product sources for order tracking
                            "conversation_id": conversation_id,
                            "cost": cost
                        }
                else:
                    # User wants to track but didn't provide order number - set intent to waiting
                    response_text = "Sure! Please provide your order number, and I'll check the status for you."
                    self.memory.update_conversation_summary(conversation_id, None, "waiting_for_order_id", client_id=client_id)
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],  # NO product sources for order inquiry
                        "conversation_id": conversation_id,
                        "cost": cost
                    }
            
            # Handle place order intent
            if intent == 'place_order':
                # PRIORITY 1: Use memory_selected_product (has smart contextual follow-up logic)
                selected_product = None
                if memory_selected_product:
                    selected_product = memory_selected_product
                    print(f"[CHAT_CONTROLLER] Using memory_selected_product for place_order: {selected_product.get('title', selected_product.get('product', 'Unknown'))}")
                
                # PRIORITY 2: Fallback to scanning recent messages if memory didn't find anything
                if not selected_product:
                    for msg in reversed(recent_messages):
                        if msg["role"] == "assistant" and msg.get("metadata"):
                            meta = msg["metadata"]
                            
                            # PRIORITIZE: If the very last assistant message was a selection, USE IT.
                            if meta.get("selected_product"):
                                selected_product = meta["selected_product"]
                                break
                            
                            # If the last message was a list (sources), only pick if it's the ONLY list found
                            sources = meta.get("sources", [])
                            if len(sources) == 1:
                                selected_product = sources[0]
                                break
                            elif len(sources) > 1:
                                # We found a list of products, but user hasn't selected one yet.
                                # Don't go further back to an even older selection.
                                break

                # VALIDATION: If user mentioned specific product keywords,
                # verify the found product matches. Prevents showing wrong product
                # from stale conversation history.
                if selected_product:
                    _stop_words = {
                        'i', 'want', 'to', 'buy', 'order', 'purchase', 'get', 'this', 'it',
                        'that', 'one', 'the', 'a', 'an', 'how', 'can', 'please', 'need', 'like',
                        'would', 'place', 'make', 'do', 'some', 'me', 'help', 'is', 'are',
                        'what', 'about', 'for', 'of', 'in', 'my', 'on', 'more', 'tell',
                        'check', 'show', 'see', 'find', 'looking', 'available', 'stock'
                    }
                    _msg_keywords = [w for w in message_lower.replace('?','').replace('!','').replace('.','').split()
                                     if w not in _stop_words and len(w) > 2]
                    
                    if _msg_keywords:
                        _prod_name = (selected_product.get('title') or selected_product.get('product', '')).lower()
                        if not all(kw in _prod_name for kw in _msg_keywords):
                            print(f"[CHAT_CONTROLLER] place_order: product '{_prod_name}' doesn't match query keywords {_msg_keywords}. Clearing.")
                            selected_product = None

                if selected_product:
                    prod_title = selected_product.get('title') or selected_product.get('product') or 'the item'
                    response_text = f"Great! To order '{prod_title}', please click the link below to checkout on our website: \n\n"
                    
                    # Try to form a URL
                    store_url = (config.get("platform_credentials") or {}).get("store_url", "")
                    prod_url = selected_product.get('url')
                    
                    if prod_url:
                        response_text += f"🔗 {prod_url} 🛍️ "
                    elif store_url:
                        store_url = store_url.rstrip("/")
                        response_text += f"🔗 {store_url} 🛍️ "
                    else:
                        response_text += f"🔗 Please visit our main website and search for '{prod_title}' to complete your purchase. "
                    
                    response_text += "\n\nOnce you've placed your order, just let me know your order number so I can keep a close eye on it for you! 😊📦"
                    
                    # Save assistant response AND carry the selected product forward
                    self.memory.add_message(
                        conversation_id, 
                        "assistant", 
                        response_text, 
                        metadata={"selected_product": selected_product},
                        client_id=client_id
                    )
                    cost = self._calculate_total_cost(total_usage)
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],
                        "conversation_id": conversation_id,
                        "cost": cost
                    }
                else:
                    # No product found in memory — decide based on message content:
                    # VAGUE follow-ups like "I want to buy this", "how to order" → ask which product
                    # STANDALONE with product name like "I want to buy batman t-shirt" → search for it
                    
                    # Words that are generic order/buy keywords (NOT product names)
                    generic_order_words = {
                        'i', 'want', 'to', 'buy', 'order', 'purchase', 'get',
                        'this', 'it', 'that', 'one', 'the', 'a', 'an',
                        'how', 'can', 'please', 'need', 'like', 'would',
                        'place', 'make', 'do', 'some', 'me', 'help'
                    }
                    msg_words = set(message_lower.replace('?', '').replace('!', '').replace('.', '').split())
                    # If ALL words in the message are generic → it's a vague follow-up
                    has_product_name = bool(msg_words - generic_order_words)
                    
                    if has_product_name:
                        # User said something like "I want to buy batman t-shirt"
                        # Fall through to RAG search with the product name
                        intent = "search_by_attribute"
                    else:
                        # User said something vague like "I want to buy this" / "how to order"
                        # Ask which product instead of doing a random search
                        config = self._get_merged_config(client_id, client_info)
                        store_url = (config.get("platform_credentials") or {}).get("store_url", "")
                        if store_url:
                            store_url = store_url.rstrip("/")
                        
                        response_text = "I'd love to help you place an order! 😊\n\n"
                        response_text += "Could you let me know which product you're interested in? You can:\n"
                        response_text += "• Tell me the product name (e.g., 'Batman T-shirt')\n"
                        response_text += "• Or share the product number from a previous list\n\n"
                        if store_url:
                            response_text += f"You can also browse and order directly at:\n🔗 {store_url}\n\n"
                        response_text += "Just let me know! 🛒"
                        
                        self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                        cost = self._calculate_total_cost(total_usage)
                        return {
                            "success": True,
                            "answer": response_text,
                            "tools_used": [],
                            "sources": [],
                            "conversation_id": conversation_id,
                            "cost": cost
                        }
            
            # Configuration is already loaded and merged at the start of chat()
            function_calling_enabled = config.get("ai_settings", {}).get("function_calling_enabled", False)
            
            # --- CONTEXTUAL ENRICHMENT FOR FOLLOW-UPS & CONFIRMATIONS ---
            # If user asks "tell me more", "is it in stock", "yes", "ok" without naming the product,
            # we look at the last assistant message to see what products were just discussed.
            if intent in ["product_details", "check_availability", "confirmation"] and len(message.split()) <= 4:
                
                # Find the last product-related message
                last_assistant_msg = next((m for m in reversed(recent_messages) if m["role"] == "assistant" and (m.get("metadata", {}).get("sources") or m.get("metadata", {}).get("selected_product"))), None)
                
                if last_assistant_msg:
                    meta = last_assistant_msg.get("metadata", {})
                    sources = meta.get("sources", [])
                    selected_product = meta.get("selected_product")
                    
                    # 1. Handle explicit confirmations (yes/ok) for a previously selected or single product
                    if intent == "confirmation" and (selected_product or len(sources) == 1):
                        prod = selected_product or sources[0]
                        # Move to place_order flow if they are confirming
                        if any(kw in message.lower() for kw in ["yes", "ok", "sure", "correct", "yeah"]):
                            intent = "place_order"
                            # Re-inject selected product for the place_order logic below
                            context["recent_messages"].append({"role": "assistant", "content": "selected", "metadata": {"selected_product": prod}})
                    
                    # 2. Handle "tell me more" or selection by number
                    elif sources:
                        # Extract requested index if message is a number/ordinal

                        msg_l = message.lower().strip()
                        picked_idx = 0
                        is_selection = False
                        
                        if msg_l in ['1', '1st', 'first']:
                            picked_idx = 0
                            is_selection = True
                        elif msg_l in ['2', '2nd', 'second']: 
                            picked_idx = 1
                            is_selection = True
                        elif msg_l in ['3', '3rd', 'third']:
                            picked_idx = 2
                            is_selection = True
                        elif msg_l in ['4', '4th', 'fourth']:
                            picked_idx = 3
                            is_selection = True
                            
                        if is_selection:
                            if picked_idx < len(sources):
                                selected_product = sources[picked_idx]
                                
                                # Robust handling for serialized metadata
                                if isinstance(selected_product, str) and selected_product.startswith('json:'):
                                    try: selected_product = json.loads(selected_product[5:])
                                    except: pass
                                elif isinstance(selected_product, str) and (selected_product.startswith('{') or selected_product.startswith('[')):
                                    try: selected_product = json.loads(selected_product)
                                    except: pass
                                    
                                if not isinstance(selected_product, dict):
                                    # If it's still not a dict, fallback to search
                                    print(f"[CHAT_CONTROLLER] Selected product is not a dict: {type(selected_product)}")
                                    intent = "search_by_attribute"
                                else:
                                    prod_title = selected_product.get('product', selected_product.get('title', 'Unknown'))
                                    prod_price = selected_product.get('price', selected_product.get('compare_at_price', 'N/A'))
                                    prod_url = selected_product.get('url', 'N/A')
                                    
                                    response_text = f"Excellent choice! 🌟 That's one of our most popular items.\n\n📦 *{prod_title}*\n💰 {prod_price}\n🔗 {prod_url} 🛍️\n\nI can help you with detailed information on this, check its availability, or guide you to our checkout. What would you like to do? 😊"
                                    
                                    self.memory.add_message(
                                        conversation_id, "assistant", response_text,
                                        metadata={"selected_product": selected_product, "sources": [selected_product]},
                                        client_id=client_id
                                    )
                                    cost = self._calculate_total_cost(total_usage)
                                    return {
                                        "success": True, "answer": response_text, "tools_used": [],
                                        "sources": [selected_product], "conversation_id": conversation_id, "cost": cost
                                    }
                        else:
                            # Use the last discussed product as context for follow-up
                            prod = selected_product or (sources[0] if len(sources) == 1 else None)
                            if prod:
                                prod_title = prod.get('product', prod.get('title', ''))
                                if prod_title:
                                    message = f"{prod_title} {message}"
                                    print(f"[CHAT_CONTROLLER] Enriched generic follow-up for '{prod_title}': '{message}'")

            # --- DIRECT PRODUCT DETAILS FROM MEMORY (bypass RAG) ---
            # If we have a selected product and user asks "tell me more", "details", etc.
            # respond directly with the product info we already have, not a new RAG search.
            if intent == "product_details" and memory_selected_product:
                prod_name = memory_selected_product.get('title') or memory_selected_product.get('product', 'Unknown')
                prod_price = memory_selected_product.get('price', memory_selected_product.get('compare_at_price', ''))
                prod_url = memory_selected_product.get('url', '')
                prod_desc = memory_selected_product.get('description', '')
                prod_variant = memory_selected_product.get('variant', '')
                prod_sku = memory_selected_product.get('sku', '')
                prod_image = memory_selected_product.get('image_url', memory_selected_product.get('image', ''))
                
                response_text = f"📦 *{prod_name}*\n"
                if prod_variant and prod_variant != "Default":
                    response_text += f"🎨 Variant: {prod_variant}\n"
                if prod_price:
                    response_text += f"💰 {prod_price}\n"
                if prod_sku:
                    response_text += f"🏷️ SKU: {prod_sku}\n"
                if prod_desc:
                    # Truncate long descriptions
                    desc_clean = prod_desc[:300].strip()
                    if len(prod_desc) > 300:
                        desc_clean += "..."
                    response_text += f"\n📝 {desc_clean}\n"
                if prod_url:
                    response_text += f"\n🔗 {prod_url} 🛍️\n"
                response_text += "\n👉 Want to check availability or place an order? Just let me know! 😊"
                
                self.memory.add_message(
                    conversation_id, "assistant", response_text,
                    metadata={"selected_product": memory_selected_product},
                    client_id=client_id
                )
                cost = self._calculate_total_cost(total_usage)
                return {
                    "success": True, "answer": response_text, "tools_used": [],
                    "sources": [], "conversation_id": conversation_id, "cost": cost
                }

            if function_calling_enabled:
                # Use function calling capable agent
                response = self._process_with_function_calling(
                    client_id, conversation_id, message, context, config, intent=intent
                )
            else:
                # Use simple RAG agent - pass intent and conversation history for context
                print(f"[CHAT_CONTROLLER] Passing intent '{intent}' to _process_with_rag")
                conversation_history = self._build_message_history(context)
                response = self._process_with_rag(client_id, message, intent=intent, conversation_history=conversation_history, ai_model=ai_model, client_info=client_info)
            
            # --- NO PRODUCT HANDOFF TRIGGER ---
            # If the AI says it couldn't find any products, set a state to handle the user's yes/no response in the next turn.
            ans = response.get("answer", "").lower()
            not_found_markers = ["couldn't find any matching products", "don't have that product", "don't have any specific offers"]
            if any(m in ans for m in not_found_markers) and not response.get("sources"):
                print(f"[CHAT_CONTROLLER] No products/offers found. Setting 'waiting_for_not_found_handoff' state.")
                # Rewrite if needed to be exact
                response["answer"] = "It seems I couldn't find any matching products at the moment. Would you like to speak with a human agent who can assist you further? 😊"
                self.memory.update_conversation_summary(conversation_id, None, "waiting_for_not_found_handoff", client_id=client_id)

            # --- MANDATORY URL SANITATION ---
            # This ensures every URL in the answer is followed by a space and 🛍️
            if response.get("answer"):
                response["answer"] = self._sanitize_response_urls(response["answer"])
            
            # Accumulate usage from agent processing
            if response.get("usage"):
                total_usage.append(response["usage"])
            
            # Trim metadata to prevent Pinecone 40KB limits
            sources = self._trim_product_list(response.get("sources", []))
            response_metadata = {
                "tools_used": response.get("tools_used", []),
                "sources": sources
            }
            if memory_selected_product and not sources:
                response_metadata["selected_product"] = self._trim_single_product(memory_selected_product)
            
            self.memory.add_message(
                conversation_id,
                "assistant",
                response["answer"],
                metadata=response_metadata,
                client_id=client_id
            )
            # Calculate final cost
            cost = self._calculate_total_cost(total_usage)
            
            # Store pending products if multiple are shown - allows for "1st", "2nd" selection in next turn
            # BUT only for fresh searches, NOT for follow-ups on a previously selected product
            sources = response.get("sources", [])
            if len(sources) > 1 and not memory_selected_product:
                self.memory.store_pending_products(conversation_id, sources, client_id=client_id)
            
            return {
                "success": True,
                "answer": response["answer"],
                "tools_used": response.get("tools_used", []),
                "sources": sources,
                "conversation_id": conversation_id,
                "cost": cost,
                "handoff_to_agent": response.get("handoff_to_agent", False) or response.get("handoff_to_agent") == True
            }
            
        except Exception as e:
            import traceback
            print(f"[CHAT_CONTROLLER ERROR] {str(e)}")
            return {
                "success": False,
                "answer": "I apologize, but I encountered an error. Please try again.",
                "error": str(e)
            }
    
    def _detect_intent_with_ai(self, message: str, history: List[Dict] = None) -> tuple:
        """Use AI to detect user intent.
        
        Returns (intent, usage)
        """
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
            
            history_str = ""
            if history:
                # Include last 6 messages for better follow-up context (e.g., product shown → user wants to buy)
                # NEW: Safety check for types
                context_msgs = [m for m in history[-6:] if isinstance(m, dict)]
                history_str = "\n".join([f"{m.get('role', 'user')}: {m.get('content', '')}" for m in context_msgs])
            
            prompt = f"""Classify the user message into ONE of these intents.
            
CONTEXT (Previous messages):
{history_str}

USER MESSAGE: "{message}"

INTENTS:
- greeting: Simple greetings like hi, hello, hey, good morning, etc.
- order_tracking: User wants to check the status of a SPECIFIC order they already placed, track a package, or find where their order is (e.g., "where is my order?", "track my order", "order status", "when will my package arrive?"). This is NOT for general questions about shipping or delivery policies.
- check_availability: User asks about the stock/availability of a SPECIFIC product or specific attribute (e.g., "is the red shirt in stock?", "status of A", "stock of 123").
- search_by_attribute: User is searching for products with specific features like color, size, material, or price WITHOUT implying a stock count check (e.g., "red dresses", "blue shirt", "under 1000", "silk tops").
- search_by_category: User is browsing products in a broad category or gender (e.g., "men's wear", "women's clothing", "items for kids").
- product_details: User wants more information, specs, or features about a specific product (e.g., "tell me more about this phone", "give me details", "description of X")
- product_comparison: User wants to compare two or more products (e.g., "compare these two laptops", "which is better?", "difference between A and B")
- general_question: Questions about company policies, shipping info, return/exchange policy, payment methods, delivery time, store hours, contact info, or any FAQ-type question (e.g., "do you offer fast shipping?", "what is your return policy?", "how can I track my package?", "do you accept UPI?", "where is your store?", "are returns free?", "how long for delivery?", "can I change my order?", "where do you ship?", "how long does delivery take?", "do you accept returns?", "can I exchange an item?"). This is NOT about specific products.
- store_inquiry: User asks GENERALLY what the shop sells, or simple words like "products", "items", "collection", "what do you have", "show available products" WITHOUT specifying a single item or specific category filter.
- place_order: User is explicitly stating they want to buy or place an order (e.g., "I want to order", "how to buy", "make a purchase").
- thank_you: User expressing gratitude (e.g., "thanks", "thank you", "thx").
- cancel: User wants to cancel or stop the current action (e.g., "cancel", "stop", "nevermind").
- confirmation: User confirming an action, deciding, or selecting from a list (e.g., "yes", "ok", "go ahead", "1st", "2nd one", "number 2", "3").
- handover_to_agent: User explicitly asks to talk to a human/agent, OR reports a PROBLEM/COMPLAINT such as "item damaged", "wrong item received", "broken item", "refund needed", or is expressing anger/dissatisfaction.
- irrelevant: User is asking about topics totally unrelated to the business (e.g. politics, news, personal life, or random chatting not about products/orders/courses).
- latest_offers: User is asking for current discounts, deals, promotions, or offers (e.g. "any offers?", "discounts", "deals today").
- spam: Message contains harmful links, advertising for other services, or is repeated nonsensical junk that is not a fallback.
- fallback: User input is pure gibberish, unrecognizable characters, or completely impossible to interpret as any intention.

CRITICAL RULES:
1. If the user message is a follow-up (like "when?", "red one", "size M"), use the CONTEXT to determine the correct intent.
2. If the user asks for "offers", "deals", or "discounts", classify as `latest_offers`.
3. If the user talks about unrelated topics like "what's the news?" or "do you like sports?", classify as `irrelevant`.
4. IMPORTANT: If the user is reporting a problem with an order, classify as `handover_to_agent`.

Reply with ONLY the intent name, nothing else. """

            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=20,
                temperature=0
            )
            
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
                "model": "gpt-3.5-turbo"
            }
            
            intent = response.choices[0].message.content.strip().lower()
            print(f"[INTENT AI] Message: '{message}' -> Intent: '{intent}'")
            
            # Validate intent
            valid_intents = ['greeting', 'order_tracking', 'check_availability', 'search_by_attribute', 'search_by_category', 'product_details', 'product_comparison', 'general_question', 'store_inquiry', 'place_order', 'handover_to_agent', 'thank_you', 'cancel', 'confirmation', 'fallback', 'irrelevant', 'latest_offers', 'spam']
            if intent in valid_intents:
                return intent, usage
            return 'search_by_attribute', usage  # Default fallback for product-related queries
        except Exception as e:
            print(f"[INTENT AI] Error: {e}")
            return 'fallback', {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "unknown"}
            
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
                    
        # New fast-path intents
        thank_you_keywords = ['thanks', 'thank you', 'thx', 'tysm']
        if message_lower in thank_you_keywords or any(message_lower.startswith(kw + ' ') for kw in thank_you_keywords):
            return 'thank_you'
            
        cancel_keywords = ['cancel', 'stop', 'quit', 'nevermind']
        if message_lower in cancel_keywords or any(message_lower.startswith(kw + ' ') for kw in cancel_keywords):
            return 'cancel'
            
        confirmation_keywords = ['yes', 'ok', 'go ahead', 'sure', 'yeah', 'okay', 'yep', '1', '2', '3', '4', '1st', '2nd', '3rd', '4th', 'first', 'second', 'third']
        if message_lower in confirmation_keywords or any(message_lower.startswith(kw + ' ') for kw in confirmation_keywords):
            return 'confirmation'
            
        # Check for gibberish
        if len(message_lower.split()) == 1 and len(message_lower) > 6:
            vowels = set("aeiou")
            if sum(1 for c in message_lower if c in vowels) <= 1:
                return 'fallback'
                
        # Category patterns (broad terms and gender)
        category_keywords = [
            "men", "women", "kids", "boys", "girls", "unisex",
            "shoes", "clothing", "electronics", "accessories",
            "dresses", "shirts", "tops", "pants", "shorts"
        ]
        # Match "men's", "womens", "mens", etc.
        if any(re.search(rf'\b{kw}s?\b', message_lower) for kw in category_keywords):
           return "search_by_category"

        # Attribute patterns (colors, price filters)
        attribute_keywords = ["under", "below", "above", "cheap", "expensive", "price", "cost", "range"]
        colors = ["red", "blue", "green", "black", "white", "yellow", "purple", "orange", "pink", "grey"]
        if any(kw in message_lower for kw in attribute_keywords) or any(color in message_lower for color in colors):
            return "search_by_attribute"

        # E-commerce specific patterns
        availability_keywords = ["available", "in stock", "stock", "availability", "have it?"]
        if any(kw in message_lower for kw in availability_keywords):
            return 'check_availability'
        
        comparison_keywords = ["compare", "difference between", "vs", "better than", "which one", "comparison"]
        if any(kw in message_lower for kw in comparison_keywords):
            return "product_comparison"
            
        details_keywords = ["tell me more", "about this", "features", "specs", "details of", "description of"]
        if any(kw in message_lower for kw in details_keywords):
            return "product_details"

        # Place offer patterns
        place_order_keywords = ['want to buy', 'want to order', 'place order', 'how to buy', 'how to order', 'wish to order', 'would like to order', 'make an order', 'buy a', 'order a']
        if any(kw in message_lower for kw in place_order_keywords):
            return 'place_order'
            
        # Order tracking patterns
        order_tracking_keywords = ['track', 'status', 'where is my', 'delivery status', 'shipping status', 'track my order', 'my order status', 'check order']
        if any(kw in message_lower for kw in order_tracking_keywords):
            return 'order_tracking'
            
        # Check for numeric product IDs (8-18 digits)
        if re.fullmatch(r'\d{8,18}', message_lower):
            return 'check_availability'
            
        # Check for explicit agent request or complaints
        agent_keywords = ['agent', 'human', 'person', 'customer service', 'support team', 'talk to', 'chat with']
        complaint_keywords = [
            'damaged', 'broken', 'wrong item', 'refund', 'complaint', 'bad quality', 
            'not happy', 'waste of money', 'fraud', 'stole', 'delay', 'not received',
            'delivery address', 'change address', 'payment issue', 'payment failed', 
            'deducted', 'cancel my order', 'cancel order', 'wrong product', 
            'late delivery', 'lost', 'missing', 'return product'
        ]
        if any(ak in message_lower for ak in agent_keywords) or any(ck in message_lower for ck in complaint_keywords):
            return 'handover_to_agent'

        # General question patterns (policies, company info, FAQs)
        general_keywords = [
            'policy', 'policies', 'return', 'refund', 'exchange',
            'shipping', 'delivery time', 'how long', 'contact', 'phone',
            'email', 'address', 'location', 'hours', 'open', 'close',
            'warranty', 'guarantee', 'payment', 'methods', 'accept',
            'about', 'company', 'who are you', 'what do you do',
            'faq', 'help', 'support', 'customer service',
            'terms', 'conditions', 'privacy', 'registration'
        ]
        
        # Check general questions FIRST before store_inquiry or product_search for these specific keywords
        if any(kw in message_lower for kw in general_keywords):
            return 'general_question'

        store_keywords = [
            'what product', 'what do you sell', 'what do you have', 'types of', 
            'available products', 'your items', 'show products', 'list products',
            'all products', 'everything you have', 'what is in store', 'browse', 'show items',
            'your collection', 'catalog', 'products', 'items', 'collection', 'sell'
        ]
        if any(sk in message_lower for sk in store_keywords):
            return 'store_inquiry'
        if any(kw in message_lower for kw in store_keywords):
            return 'store_inquiry'
        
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
    
    def _is_order_tracking_request(self, message: str, history: List[Dict] = None) -> bool:
        """Detect if user is asking to track an order (context-aware)."""
        message_lower = message.lower().strip()
        
        # Exclude if they are trying to place an order
        place_order_keywords = ['want to buy', 'want to order', 'place order', 'how to buy', 'how to order', 'wish to order', 'would like to order', 'make an order', 'buy a', 'order a', 'can i order']
        if any(kw in message_lower for kw in place_order_keywords):
            return False
        
        # Exclude FAQ/policy questions that mention 'order', 'delivery', 'shipping' but are NOT tracking
        faq_patterns = [
            'how long', 'how much', 'do you', 'can i change', 'can i modify',
            'change my order', 'modify my order', 'edit my order',
            'delivery take', 'shipping take', 'ship to', 'where do you ship',
            'return policy', 'exchange policy', 'accept returns', 'accept exchange',
            'payment method', 'accept upi', 'accept card', 'payment option',
            'shipping cost', 'delivery charge', 'free shipping', 'fast shipping',
            'what is your', 'do you offer', 'do you accept', 'do you have physical',
            'are returns free', 'how to return', 'how to exchange'
        ]
        if any(faq in message_lower for faq in faq_patterns):
            return False
            
        tracking_keywords = ["track order", "track my", "order status", "where is my order", "shipping status", "delivery status", "check order", "when will it arrive", "when?", "status?"]
        if any(keyword in message_lower for keyword in tracking_keywords):
            return True
        
        # Check context: if we were JUST talking about an order, and the intent is still order-related
        if history and len(message_lower.split()) <= 4:
            # Did the assistant just give an order update?
            # NEW: Defensive check for list items
            def_history = [m for m in reversed(history) if isinstance(m, dict)]
            last_assistant_msg = next((m for m in def_history if m.get("role") == "assistant"), None)
            
            if last_assistant_msg and any(kw in last_assistant_msg.get("content", "").lower() for kw in ["order #", "status", "delivery", "shipping"]):
                # If message is "when?", "where?", "status?", it's a follow-up
                if any(kw in message_lower for kw in ["when", "where", "status", "update"]):
                    return True

        # If it has the word 'track' or 'order' AND a number, it's likely tracking
        if re.search(r'(track|order)\s*#?\s*\d{5,}', message_lower):
            return True
            
        # If it's just a number, assume order tracking lookup (e.g. 1001, #1234567890123)
        # Expansion: 3 to 20 digits to catch long Shopify IDs
        if re.match(r'^#?\s*\d{3,20}$', message_lower):
            return True
            
        return False
    
    def _extract_order_id(self, message: str, history: List[Dict] = None) -> Optional[str]:
        """Extract order ID from message or recent context."""
        message_lower = message.lower().strip()
        
        # 1. Search in current message
        patterns = [
            r'order #?\s*(\d{4,20})',  # "order #123"
            r'tracking #?\s*(\d{4,20})', # "tracking 123"
            r'#?\s*(\d{4,20})',  # General number 4-20 digits optionally with # (Catching long Shopify IDs)
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message_lower)
            if match:
                return match.group(1)

        
        # 2. Search in recent history if message is a short follow-up
        # NEW: We ONLY pull from history if the message is very short (e.g. "status?", "when?")
        # If they say "I want to track my order", we should ALWAYS ask for the ID again to be safe.
        is_new_request = any(phrase in message_lower for phrase in ["i want to track", "can i track", "track my order", "check my order"])
        
        if history and not is_new_request and (len(message_lower.split()) <= 3 or any(kw in message_lower for kw in ["when", "where", "status"])):
            for msg in reversed(history):
                # NEW: Safety check for msg type
                if not isinstance(msg, dict):
                    continue
                    
                # Check for metadata first (most reliable)
                meta = msg.get("metadata")
                if isinstance(meta, dict) and meta.get("order_id"):
                    return str(meta.get("order_id"))
                
                # Check raw text for patterns
                content = msg.get("content", "").lower()
                for pattern in patterns:
                    match = re.search(pattern, content)
                    if match:
                        return match.group(1)
    
    def _handle_order_tracking(self, client_id: str, order_id: str, config: Dict[str, Any] = None) -> Optional[Dict[str, str]]:
        """Get order status from platform API (or database for Meta).
        
        For Shopify/WooCommerce: Calls their API
        For Meta/Custom: Checks our database
        """
        try:
            from ecommerce_adapter import get_adapter
            
            # Use passed config first, fall back to ClientManager registry
            client = config
            if not client or not client.get("platform"):
                from client_manager import ClientManager
                manager = ClientManager()
                client = manager.get_client(client_id)
            
            if not client:
                return {"answer": "Client configuration not found."}
            
            platform = client.get("platform", "").lower()
            creds = client.get("platform_credentials") or {}
            
            # ===== SHOPIFY =====
            if platform == "shopify":
                try:
                    print(f"[ORDER TRACKING] Shopify platform detected")
                    print(f"[ORDER TRACKING] Credentials keys: {list(creds.keys()) if creds else 'EMPTY'}")
                    creds = (client.get("platform_credentials") or {}).copy()
                    creds["website_url"] = client.get("website_url")
                    adapter = get_adapter("shopify", creds)
                    if not adapter:
                        return {"answer": "Shopify credentials not configured. Please contact support."}
                    
                    order = adapter.get_order(order_id)
                    if order:
                        answer = f"✅ Order #{order_id} found!\n\n"
                        answer += f"Status: {order.get('status', 'unknown')}\n"
                        answer += f"Total: {order.get('total', 'N/A')}\n"
                        if order.get('items'):
                            answer += f"Items: {len(order['items'])} product(s)\n"
                        
                        # Get more detailed status if possible
                        tracking = adapter.track_shipment(order_id)
                        if tracking and tracking.get("tracking_number"):
                            answer += f"Tracking: {tracking['tracking_number']}\n"
                            if tracking.get("tracking_url"):
                                answer += f"Carrier: {tracking.get('tracking_url', '')}\n"
                        
                        if order.get("order_url"):
                            answer += f"\n🔗 View Order: {order['order_url']} "
                        
                        answer += f"\n\nFulfillment: {order.get('status', 'Pending')}"
                        return {"answer": answer}
                    else:
                        return {"answer": f"❌ Order #{order_id} not found on Shopify. Please check the order number."}
                except Exception as e:
                    print(f"Shopify order tracking error: {e}")
                    return {"answer": f"Error checking Shopify order: {str(e)}"}
            
            # ===== WOOCOMMERCE =====
            elif platform == "woocommerce":
                try:
                    creds = (client.get("platform_credentials") or {}).copy()
                    creds["website_url"] = client.get("website_url")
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
                        if order.get("order_url"):
                            answer += f"\n🔗 View Order: {order['order_url']} "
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
        context: Dict[str, Any],
        config: Dict[str, Any],
        intent: str = "product_search"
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
            response = self._call_openai_with_tools(messages, tools, temperature, conversation_id, client_id, intent, config)
        else:
            response = self._call_gemini_with_tools(messages, tools, temperature, intent)
        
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
        client_id: Optional[str] = None,
        intent: str = "product_search",
        config: Dict[str, Any] = None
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
        
        # System message content
        system_content = f"""You are a helpful e-commerce assistant for the store "{config.get('client_name', 'our store')}".
FORMATTING RULES - STRICTLY ADHERE TO THESE FORMATS:
Provide ONLY small, neat, and clear answers. Keep it brief! Do NOT write paragraphs. Do NOT delete old features like multi-selection, but apply these formats exactly:
CRITICAL RULE: NEVER use markdown links (e.g., [Text](URL)). ALWAYS print the raw HTTP URL string exactly as it is! VERY IMPORTANT: Always add a single SPACE and then the 🛍️ emoji after every URL to ensure it is clickable on all platforms. Do NOT let a newline (\n) touch the URL.

1. CHECK AVAILABILITY / STOCK:
   Format exactly like this (do NOT say anything else):
   Nice choice! 😄
   
   📦 *[Product Name]*
   ✅ In Stock (or ❌ Out of Stock)
   🔢 Only [X] left!
   🔗 [Product Link] 🛍️
   
   👉 Want me to reserve one for you?

2. PRODUCT SEARCH & BROWSING:
   Format exactly like this (use emojis, brief title, price, link):
   🔥 *Here are some great picks:*
   
   1️⃣ *[Name]* - [Price]
   🔗 [Link] 🛍️
   2️⃣ *[Name]* - [Price]
   🔗 [Link] 🛍️
   
   👉 Which one do you like?

3. PRODUCT COMPARISON:
   Format exactly like this:
   📊 *Comparison:*
   
   📱 *[Product 1 Title]*
   💰 [Price]
   ✨ [1-2 word Key feature/difference]
   🔗 [Link] 🛍️
   
   📱 *[Product 2 Title]*
   💰 [Price]
   ✨ [1-2 word Key feature/difference]
   🔗 [Link] 🛍️
   
   👉 Which one do you prefer?

4. LINKS:
   - ALWAYS include the product link! If you don't have a specific link, give the store's main link if possible.

5. CONFIRMATION ("yes", "ok"):
   - Guide them smoothly to place the order with a short message and the link.

6. IRRELEVANT SEARCH RESULTS:
   - If the user asks for a specific product (e.g., "shoes" or "green shirt") but the tools return totally different products or different colors, YOU MUST HIDE THEM.
   - Reply ONLY with: "It seems I couldn't find any matching products at the moment. Would you like to speak with a human agent who can assist you further? 😊"


7. STORE INQUIRIES ("what do you sell?", "available products"):
   - ALWAYS group products by their category or type.
   - NEVER list individual items here.
   - If you see "T-shirt", "Polo", "Shirt", group them as "👕 Men's Collection" or similar.
   - FORMAT: Welcome! 🛒 Here's what we have available:\n\n👕 [Category] — [Count] items\n👚 [Category] — [Count] items\n\n👉 Which category are you interested in?

8. SINGLE PRODUCT SEARCH RESULT:

   - If a search finds EXACTLY 1 product, format EXACTLY like this:
   Nice choice! 😄
   
   📦 *[Name]*
   💰 [Price]
   🔗 [Link] 🛍️
   
   👉 Want me to reserve this for you?

IMPORTANT: When multiple products are returned, ALWAYS ask the customer to choose by number ("1, 2". They can select multiple).
Always be helpful, professional, patient, and conversational."""

        if intent == "check_availability":
            system_content += "\n\nCRITICAL INTENT RULE: The user is asking about STOCK/AVAILABILITY. STRICTLY use the CHECK AVAILABILITY format. DO NOT describe the product."
        elif intent == "general_question":
            system_content += "\n\nCRITICAL INTENT RULE: The user is asking a general question (FAQ, policy, contact info, or course enquiry). Answer neatly using bullet points and emojis. Avoid long paragraphs and make it very easy to read."
        elif intent == "search_by_attribute":
            system_content += "\n\nCRITICAL INTENT RULE: The user is searching by attribute (e.g. under 2000, best shoes). STRICTLY use the PRODUCT SEARCH pattern with 1️⃣ 2️⃣. VERY IMPORTANT: If results don't closely match what they want, say 'It seems I couldn't find any matching products at the moment. Would you like to speak with a human agent who can assist you further? 😊'"
        elif intent == "search_by_category":
            system_content += "\n\nCRITICAL INTENT RULE: The user is browsing a category. STRICTLY use the PRODUCT SEARCH pattern with emojis and numbers. VERY IMPORTANT: If results don't closely match what they want, say 'It seems I couldn't find any matching products at the moment. Would you like to speak with a human agent who can assist you further? 😊'"
        elif intent == "product_details":
            system_content += "\n\nCRITICAL INTENT RULE: The user wants comprehensive details about a product. Provide a thorough, neat summary including key features, specifications, availability, and a professional description. Always include the purchase link."
        elif intent == "product_comparison":
            system_content += "\n\nCRITICAL INTENT RULE: The user is comparing products. STRICTLY use the PRODUCT COMPARISON format."
        elif intent == "product_search":
            system_content += "\n\nCRITICAL INTENT RULE: The user is searching. Provide relevant product details including name, price, and ALWAYS the link. VERY IMPORTANT: If results don't closely match the query, say 'It seems I couldn't find any matching products at the moment. Would you like to speak with a human agent who can assist you further? 😊'"
        elif intent == "store_inquiry":
            system_content += "\n\nCRITICAL INTENT RULE: The user is asking what products we have in general. DO NOT say 'Sorry, we don't have that product'. Instead, analyze ALL products returned and GROUP them by category. List each category with an emoji and count. Ask which category they want to explore."
        
        system_message = {
            "role": "system",
            "content": system_content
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
                if intent == "store_inquiry":
                    print(f"[CHAT_CONTROLLER] Forceful category grouping for store_inquiry")
                    tool_message += f"\n\n### CRITICAL INSTRUCTIONS FOR STORE INQUIRY ###\n"
                    tool_message += f"1. You MUST group the {len(products_to_store)} found products into broad categories.\n"
                    tool_message += f"2. FORMAT: [Emoji] [Category Name] — [Count] items\n"
                    tool_message += f"3. DO NOT list individual product names, prices, or URLs.\n"
                    tool_message += f"4. Aim to show 3-6 main categories.\n"
                    tool_message += f"5. Ask which category the user is interested in."
                else:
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
        
        # Estimate usage for LangChain calls
        total_p = 0
        total_c = 0
        
        if hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            usage_data = response.response_metadata['token_usage']
            total_p += usage_data.get('prompt_tokens', 0)
            total_c += usage_data.get('completion_tokens', 0)
            
        if 'final_response' in locals() and hasattr(final_response, 'response_metadata') and 'token_usage' in final_response.response_metadata:
            usage_data = final_response.response_metadata['token_usage']
            total_p += usage_data.get('prompt_tokens', 0)
            total_c += usage_data.get('completion_tokens', 0)

        usage = {
            "prompt_tokens": total_p,
            "completion_tokens": total_c,
            "total_tokens": total_p + total_c,
            "model": "gpt-3.5-turbo" # Assuming default for function calling in MVP
        }

        return {
            "answer": final_answer,
            "tools_used": tools_used,
            "sources": products_to_store,
            "usage": usage
        }
    
    def _call_gemini_with_tools(
        self,
        messages: List[Dict],
        tools: EcommerceTools,
        temperature: float,
        intent: str = "product_search"
    ) -> Dict[str, Any]:
        """Call Gemini with function calling."""
        # Simplified - Gemini also supports function calling
        # For MVP, fallback to simple response
        return {
            "answer": "Gemini function calling not yet implemented in MVP. Please use OpenAI model.",
            "tools_used": [],
            "sources": []
        }
    
    def _process_with_rag(self, client_id: str, message: str, intent: str = "product_search", conversation_history: List[Dict] = None, ai_model: str = "openai", client_info: Dict[str, Any] = None) -> Dict[str, Any]:
        """Process with simple RAG (no function calling).
        
        Args:
            client_id: Client identifier
            message: User message
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
            ai_model: AI model to use
            client_info: Optional dict with client configurations from headers
        """
        # Get or load RAG agent
        if client_id not in self.loaded_agents:
            agent = self._load_rag_agent(client_id, ai_model)
            if agent:
                self.loaded_agents[client_id] = agent
        
        agent = self.loaded_agents.get(client_id)
        
        if agent:
            # Load real-time adapter for stock checking
            from ecommerce_tools import EcommerceTools
            from ecommerce_adapter import get_adapter
            
            config = client_info if client_info else self.config_manager.get_config(client_id)
            tools = EcommerceTools(client_id) if "client_id" in EcommerceTools.__init__.__code__.co_varnames else EcommerceTools()
            
            platform = config.get("platform", "shopify")
            creds = config.get("platform_credentials") or {}
            adapter = get_adapter(platform, creds)
            
            store_url = config.get("website_url") or (config.get("platform_credentials") or {}).get("store_url")
            
            # Pass intent and conversation history for context-aware responses
            try:
                result = agent.answer_question(
                    message, 
                    intent=intent, 
                    conversation_history=conversation_history or [],
                    ecommerce_tools=tools,
                    adapter=adapter,
                    store_url=store_url
                )
            except TypeError:
                # Fallback if agent hasn't been updated to accept price_limit yet
                result = agent.answer_question(message, intent=intent, conversation_history=conversation_history or [])
                
            # Sanitize response
            answer = result.get("answer", "")
            answer = self._sanitize_response_urls(answer)
            
            return {
                "answer": answer,
                "sources": result["sources"],
                "usage": result.get("usage", {}),
                "tools_used": [],
                "handoff_to_agent": result.get("handoff_to_agent", False)
            }
        
        # Fallback: Use direct OpenAI chat without RAG
        return self._process_with_direct_chat(client_id, message, ai_model=ai_model)
    
    def _process_with_direct_chat(self, client_id: str, message: str, ai_model: str = "openai") -> Dict[str, Any]:
        """Process with direct AI chat (no RAG, no function calling)."""
        try:
            # Create a simple chat response
            if ai_model == "openai":
                agent = OpenAIAgent()
                if not agent.api_key:
                    return {
                        "answer": "I apologize, but I'm not fully configured yet. Please contact support.",
                        "sources": []
                    }
                
                response, usage = agent.chat([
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
                    "usage": usage,
                    "tools_used": []
                }
            elif ai_model == "gemini":
                agent = GeminiAgent()
                if not agent.api_key:
                    return {
                        "answer": "I apologize, but I'm not fully configured yet. Please contact support.",
                        "sources": []
                    }
                
                response, usage = agent.chat([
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
                    "usage": usage,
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
    
    def _get_merged_config(self, client_id: str, client_info: Dict[str, Any] = None) -> Dict[str, Any]:
        """Merge client results from headers with stored configuration."""
        config = self.config_manager.get_config(client_id)
        
        if client_info:
            for k, v in client_info.items():
                if v not in [None, "", {}]:
                    # For platform_credentials, we do a nested merge if both exist
                    if k == "platform_credentials" and isinstance(v, dict) and isinstance(config.get(k), dict):
                        config[k] = {**config[k], **v}
                    else:
                        config[k] = v
        
        return config

    def _load_rag_agent(self, client_id: str, ai_model: str = "openai") -> Any:
        """Load RAG agent for client - uses Pinecone cloud storage."""
        
        print(f"[RAG DEBUG] Client: {client_id}")
        print(f"[RAG DEBUG] Using Pinecone cloud storage")
        print(f"[RAG DEBUG] AI model: {ai_model}")
        
        if pinecone_storage and pinecone_storage.enabled:
            print(f"[RAG DEBUG] Pinecone enabled, loading PineconeAgent...")
            agent = PineconeAgent(client_id=client_id, ai_model=ai_model)
            print(f"[RAG DEBUG] PineconeAgent loaded")
            return agent
        
        print(f"[RAG DEBUG] Pinecone not available, falling back to direct chat")
        return None
    
    def _build_message_history(self, context: Dict) -> List[Dict]:
        """Build message history for LLM context, including metadata for tool logic."""
        messages = []
        recent = context.get("recent_messages", [])
        if not isinstance(recent, list):
            return []
            
        for msg in recent:
            if not isinstance(msg, dict):
                continue
                
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
                "metadata": msg.get("metadata", {})
            })
        return messages[-10:]  # Keep last 10 messages
    
    def _extract_multi_indices(self, message: str, max_count: int) -> List[int]:
        """Extract multiple indices (0-indexed) from a message (e.g. '1 and 2', '1, 3')."""
        import re
        indices = []
        # Support digits 1-9
        digit_matches = re.findall(r'\b([1-9])\b', message)
        for d in digit_matches:
            idx = int(d) - 1
            if 0 <= idx < max_count:
                indices.append(idx)
        
        # Support textual ordinals
        ordinal_map = {
            "first": 0, "1st": 0, 
            "second": 1, "2nd": 1,
            "third": 2, "3rd": 2,
            "fourth": 3, "4th": 3,
            "fifth": 4, "5th": 4
        }
        for word, idx in ordinal_map.items():
            if word in message.lower():
                if 0 <= idx < max_count and idx not in indices:
                    indices.append(idx)
        
        return sorted(list(set(indices)))

    def _handle_product_selection(
        self,
        conversation_id: int,
        message: str,
        pending_products: List[Dict],
        client_id: str,
        client_info: Dict[str, Any] = None
    ) -> Optional[Dict[str, Any]]:
        """Handle user selecting from multiple product options."""
        message_lower = message.strip().lower()
        
        # Get store URL
        config = self._get_merged_config(client_id, client_info)
        platform_creds = config.get("platform_credentials") or {}
        store_url = platform_creds.get("store_url", "")
        if store_url:
            store_url = store_url.rstrip("/")
        
        # Parse textual ordinals
        ordinal_map = {
            "first": "1", "1st": "1", 
            "second": "2", "2nd": "2",
            "third": "3", "3rd": "3",
            "fourth": "4", "4th": "4",
            "fifth": "5", "5th": "5"
        }
        for key, val in ordinal_map.items():
            if key in message_lower.split() or f"{key} one" in message_lower:
                message_lower = val
                break
        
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
                        # Invalid selection found - Only show error if it's a small number
                        if sel_num < 10:
                            response_text = f"Invalid selection: {sel_num}. Please choose numbers between 1 and {len(pending_products)}."
                            self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                            return {
                                "success": True,
                                "answer": response_text,
                                "tools_used": [],
                                "sources": [],
                                "conversation_id": conversation_id
                            }
                        else:
                            # Likely an Order ID or SKU, abort selection handling
                            return None
                
                if selected_products:
                    # Clear pending products
                    self.memory.clear_pending_products(conversation_id, client_id=client_id)

                    
                    # Create confirmation response for multiple products
                    response_text = f"Great! You selected {len(selected_products)} products:\n\n"
                    total_price = 0
                    for idx, product in enumerate(selected_products, 1):
                        p_name = product.get('title') or product.get('product', 'Unknown Product')
                        p_price = product.get('price', '0.00')
                        response_text += f"{idx}. ✅ {p_name}"
                        if product.get('variant'):
                            response_text += f" - {product['variant']}"
                        response_text += f" - ${p_price}\n"
                        try:
                            total_price += float(str(p_price).replace('$', '').replace(',', ''))
                        except:
                            pass
                    
                    response_text += f"\n💰 Total: ${total_price:.2f}"
                    
                    if store_url:
                        response_text += f"\n\n🔗 To place your order, please checkout here: {store_url} \n"
                    else:
                        response_text += f"\n\n🔗 To place your order, please visit our website.\n"
                    response_text += "Let me know if you'd like to see more details! 😊"
                    
                    # Save assistant response
                    self.memory.add_message(
                        conversation_id,
                        "assistant",
                        response_text,
                        metadata={"selected_products": selected_products, "multi_selection": True},
                        client_id=client_id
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

                
                # Create confirmation response
                p_name = selected_product.get('title') or selected_product.get('product', 'Unknown Product')
                p_price = selected_product.get('price', '0.00')
                response_text = f"Great choice! You selected:\n\n"
                response_text += f"📦 {p_name}"
                if selected_product.get('variant'):
                    response_text += f" - {selected_product['variant']}"
                response_text += f"\n💰 ${p_price}"
                if selected_product.get('description'):
                    response_text += f"\n\n{selected_product['description']}"
                    
                if store_url:
                    response_text += f"\n\n🔗 To order '{p_name}', please checkout here: {store_url} \n"
                else:
                    response_text += f"\n\n🔗 To order, please search for '{p_name}' on our website.\n"
                response_text += "Let me know if you'd like to see more details! 😊"
                
                # Save assistant response
                self.memory.add_message(
                    conversation_id,
                    "assistant",
                    response_text,
                    metadata={"selected_product": selected_product},
                    client_id=client_id
                )
                
                return {
                    "success": True,
                    "answer": response_text,
                    "tools_used": [],
                    "sources": [],
                    "conversation_id": conversation_id,
                    "selected_product": selected_product
                }
            else:
                # Number out of range - Only show error if it's a small number (likely a selection attempt)
                if selection_num < 10:
                    response_text = f"Invalid selection: {selection_num}. Please choose numbers between 1 and {len(pending_products)}."
                    self.memory.add_message(conversation_id, "assistant", response_text, client_id=client_id)
                    return {
                        "success": True,
                        "answer": response_text,
                        "tools_used": [],
                        "sources": [],
                        "conversation_id": conversation_id
                    }
                else:
                    # Treat as a non-selection (e.g. Order ID or SKU) and let normal intent detection handle it
                    return None
        except ValueError:
            pass
        
        # Check if message matches product title
        # FIX: Don't match if it's a common greeting or keyword (prevent 'hi' matching 'shirt')
        reserved_keywords = {
            'hi', 'hello', 'hey', 'hii', 'hii', 'helo', 'sup', 'yo', 'heya',
            'yes', 'no', 'ok', 'okay', 'yep', 'yeah', 'sure', 'go ahead',
            'thanks', 'thank you', 'thx', 'tysm',
            'cancel', 'stop', 'quit', 'nevermind'
        }
        
        if message_lower in reserved_keywords or len(message_lower) < 3:
            return None

        for idx, product in enumerate(pending_products):
            p_name = product.get('title') or product.get('product', '')
            # Match if exactly the same OR a substantial part of the name
            # Requirement: message must be at least 4 chars for substring match to avoid 'hi' -> 'shirt'
            is_match = False
            if p_name:
                if message_lower == p_name.lower():
                    is_match = True
                elif len(message_lower) >= 4 and message_lower in p_name.lower():
                    is_match = True
                    
            if is_match:
                self.memory.clear_pending_products(conversation_id, client_id=client_id)

                
                p_price = product.get('price', '0.00')
                response_text = f"Great choice! You selected:\n\n"
                response_text += f"📦 {p_name}"
                if product.get('variant'):
                    response_text += f" - {product['variant']}"
                response_text += f"\n💰 ${p_price}"
                
                if store_url:
                    store_url = store_url.rstrip("/")
                    response_text += f"\n\n🔗 To order, please checkout here: {store_url}/{product.get('handle', '')} "
                else:
                    response_text += f"\n\n🔗 To order, please search for '{p_name}' on our website. "
                
                response_text += "\n\nLet me know if you'd like to see more details! 😊"
                
                self.memory.add_message(
                    conversation_id,
                    "assistant",
                    response_text,
                    metadata={"selected_product": product},
                    client_id=client_id
                )
                
                return {
                    "success": True,
                    "answer": response_text,
                    "tools_used": [],
                    "sources": [],
                    "conversation_id": conversation_id,
                    "selected_product": product
                }
        
        # If no match, return None to allow standard intent detection
        return None
    
    def clear_conversation(self, client_id: str, user_id: str):
        """Clear conversation history for a user."""
        self.memory.clear_conversation(client_id, user_id)
    def _calculate_total_cost(self, usages: list) -> float:
        """Calculate total USD cost based on token usage.
        
        Rates (per 1K tokens):
        - GPT-4o mini: $0.00015 Input / $0.0006 Output
        - GPT-4: $0.03 Input / $0.06 Output (fallback/general)
        - GPT-3.5 Turbo: $0.0005 Input / $0.0015 Output
        - Gemini 1.5 Flash: $0.000075 Input / $0.0003 Output
        """
        total_cost = 0.0
        
        for usage in usages:
            if not isinstance(usage, dict): continue
            
            model = usage.get("model", "").lower()
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            
            if "gpt-4o-mini" in model:
                total_cost += (prompt_tokens / 1000) * 0.00015
                total_cost += (completion_tokens / 1000) * 0.0006
            elif "gpt-3.5" in model:
                total_cost += (prompt_tokens / 1000) * 0.0005
                total_cost += (completion_tokens / 1000) * 0.0015
            elif "gpt-4" in model:
                total_cost += (prompt_tokens / 1000) * 0.03
                total_cost += (completion_tokens / 1000) * 0.06
            elif "gemini" in model:
                total_cost += (prompt_tokens / 1000) * 0.000075
                total_cost += (completion_tokens / 1000) * 0.0003
            else:
                # Default to GPT-3.5 rates as a safe average
                total_cost += (prompt_tokens / 1000) * 0.0005
                total_cost += (completion_tokens / 1000) * 0.0015
                
        return round(total_cost, 6)

    def _sanitize_response_urls(self, text: str) -> str:
        """
        Regex-based safety tool to ensure all URLs in the output are followed 
        by a space and an emoji to prevent platform "sticky link" bugs.
        Also removes common hallucinated placeholder URLs.
        """
        if not text: return text
        
        # Remove common placeholder URLs
        placeholders = [
            r'www\.example\.com[^\s]*',
            r'example\.com[^\s]*',
            r'www\.examplestore\.com[^\s]*',
            r'examplestore\.com[^\s]*',
            r'companywebsite\.com[^\s]*',
            r'yourstore\.com[^\s]*'
        ]
        for pattern in placeholders:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)
            
        # Regex to find URLs
        url_pattern = r'(https?://[^\s\)\n]+)'
        
        def replace_url(match):
            url = match.group(0)
            # Remove any trailing punctuation that might have been grabbed
            url = url.rstrip('.,!?;:')
            # Return URL + space + shopping bag emoji + space
            return f"{url} 🛍️ "
            
        return re.sub(url_pattern, replace_url, text)

    def _trim_product_list(self, products: List[Dict]) -> List[Dict]:
        """Minimal product data for history storage to avoid Pinecone size limits."""
        if not products: return []
        return [self._trim_single_product(p) for p in products[:5]]

    def _trim_single_product(self, p: Dict) -> Dict:
        """Strip heavy fields from a product dict for metadata stability."""
        if not p: return {}
        return {
            "id": p.get("id"),
            "title": p.get("title", p.get("product", "Unknown")),
            "price": p.get("price"),
            "url": p.get("url"),
            "image": p.get("image", p.get("image_url"))
        }

    def _is_selection_styled_message(self, message: str, list_len: int) -> bool:
        """Helper to detect if a message is likely a product selection (number or ordinal)."""
        words = message.lower().replace('?','').replace('.','').split()
        if not words: return False
        
        # 1. Is it a plain number within range?
        if len(words) == 1 and words[0].isdigit():
            val = int(words[0])
            return 1 <= val <= list_len
            
        # 2. Is it a common ordinal?
        ordinals = {'1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th', '10th', 
                    'first', 'second', 'third', 'fourth', 'fifth'}
        if any(w in ordinals for w in words):
            return True
            
        # 3. Does it start with "number ..." or "#"
        if len(words) >= 2 and (words[0] == 'number' or words[0] == '#') and words[1].isdigit():
            return True
            
        return False
