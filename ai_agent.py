"""
AI Agent
LLM interface for OpenAI and Gemini with RAG support
"""

import os
import re
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from difflib import SequenceMatcher


load_dotenv()

class OpenAIAgent:
    """OpenAI agent wrapper."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize OpenAI agent."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = "gpt-3.5-turbo"
        self.vector_store = None
        self.company_store = None
    
    def _get_embeddings(self):
        """Get embeddings model - 1024 dim for Pinecone."""
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model="text-embedding-3-small", dimensions=1024, api_key=self.api_key)
    
    def chat(self, messages: list, **kwargs) -> tuple:
        """Chat with OpenAI. Returns (content, usage)."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            content = response.choices[0].message.content
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
                "model": self.model
            }
            return content, usage
        except Exception as e:
            print(f"[OpenAIAgent] Error: {e}")
            return f"Error: {str(e)}", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": self.model}
    
    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None, ecommerce_tools: Any = None, adapter: Any = None, store_url: str = None) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval and conversation memory.
        
        Args:
            question: User's question
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
            store_url: Optional URL of the store to prevent hallucination
        """
        try:
            print(f"\n[OPENAI_RAG] Starting answer_question: '{question}'")
            print(f"[OPENAI_RAG] Intent: {intent}")
            print(f"[OPENAI_RAG] Conversation history: {len(conversation_history or [])} messages")
            print(f"[OPENAI_RAG] Vector store exists: {self.vector_store is not None}")
            print(f"[OPENAI_RAG] Company store exists: {self.company_store is not None}")
            
            # Human-like system prompt with personality
            system_prompt = """You are a highly professional, helpful, and empathetic e-commerce expert. Your goal is to provide a premium shopping experience.

CONVERSATIONAL RULES:
1. Use a warm, professional, and slightly enthusiastic tone.
2. If you know the user's focus from previous turns, use that context to avoid repeating information.
3. Keep responses concise but high-quality.
5. ANTI-HALLUCINATION: NEVER hallucinate fake URLs. Use ONLY links explicitly present in the source data (Company Info or Product List).
6. NAVIGATION LOCKDOWN: If a URL is NOT present in the context or the provided store URL, DO NOT use phrases like "visit our website", "check our online store", or "see details on our site". NEVER use strings containing "www.", ".com", ".net", or "http" if they are not in the context.

FORMATTING RULES (CRITICAL):
- ABSOLUTE RULE: NEVER USE ASTERISKS (*) ANYWHERE IN YOUR RESPONSE. DO NOT USE MARKDOWN BOLDING.
1. Keep the response small, neat and clear. DO NOT write long paragraphs.
2. If you absolutely cannot find any products related to the user's request, reply: "❌ Sorry, we don't have that product in our store right now."
3. Present the products cleanly using the exact format provided below.
4. DO NOT display full details or descriptions unless specifically requested.
5. ALWAYS include the product link!

E-COMMERCE RULES:
1. PRICE FILTER: If user asks for a price range (e.g. "under ₹2000"), explicitly filter retrieved items.
2. COMPARISON: If user asks to compare, provide a clear side-by-side or bulleted list of differences.
3. AVAILABILITY: Always state if an item is "In Stock ✅" or "Out of Stock ❌".
4. STOCK FILTER: For general browse requests (e.g., "what do you have?", "all products"), ONLY list items that are "In Stock". Do not mention out-of-stock items unless the user explicitly asks for them by name.
5. VARIANTS: Mention specific colors/sizes if available in the data.
6. CATEGORIES: Format broad searches with emojis and bullet points.

Always be empathetic and professional. If a specific product is requested by ID or name and is out of stock, politely inform them and suggest an alternative that IS in stock."""

            if intent == "check_availability":
                system_prompt += "\n\nCRITICAL RULE: The user is asking about STOCK/AVAILABILITY. Provide the product name, whether it is 'In Stock ✅' or 'Out of Stock ❌', and the purchase link. Do NOT provide long descriptions unless asked, but ALWAYS include the name and link."
            elif intent == "general_question":
                system_prompt += "\n\nCRITICAL RULE: The user is asking a general question (FAQ, policy, or course enquiry). Answer using a neat, structured format with Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings), bullet points, and emojis. IMPORTANT: If the source material is already well-formatted with emojis and structure, you MUST preserve that exact layout and content."
            elif intent == "product_details":
                system_prompt += "\n\nCRITICAL RULE: The user wants IN-DEPTH and COMPREHENSIVE details. Provide a beautifully structured response using Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings) (e.g., 💰 Price, ✨ Key Features, 📝 About) based on what is relevant for the item. DO NOT use 'Colors' or 'Options' if not applicable. Use bullet points for features."
            elif intent == "product_comparison":
                system_prompt += "\n\nCRITICAL RULE: The user is comparing products. Provide a side-by-side comparison. For EACH product, list:\n- Name\n- Price 💰\n- Status ✅\n- Key Features ✨\n- Best for 🎯\n- Link 🔗\n\nAt the end, provide a '🏆 AI Expert Recommendation' for specific needs."
            elif intent == "search_by_category":
                system_prompt += "\n\nCRITICAL RULE: Use a highly enthusiastic and professional tone (e.g., 'Certainly! We have an amazing and superb selection of [Category] for you!'). Follow with a clean product list and links."
            elif intent in ["product_search", "search_by_attribute"]:
                system_prompt += "\n\nCRITICAL RULE: Start with a friendly intro (e.g., 'Yes! We have some great [Attribute] options for you!'). Follow with a clean product list and links."
            elif intent == "store_inquiry":
                system_prompt += """\n\nCRITICAL RULE: The user is asking what products the store sells generally.
- DO NOT say 'Sorry, we don't have that product'. The user is NOT searching for a specific product.
- Analyze ALL the products provided below and GROUP them by their category/type.
- List each category with an emoji and mention how many products are available in that category.
- Format example:
  Welcome to our store! 🛒 Here's what we have:

  👕 T-Shirts — 5 products
  👗 Dresses — 3 products
  👟 Shoes — 4 products
  📱 Electronics — 2 products

  👉 Which category are you interested in?
- Keep it short and neat. DO NOT list individual product names, prices, or links.
- Ask them what category they'd like to explore!"""
            elif intent == "place_order":
                system_prompt += "\n\nCRITICAL RULE: The user wants to place an order. Be extremely friendly! Ask them what kind of product they need (e.g., style, size, color) to help them find it. Explain that they can browse and order directly from our website links, and after ordering, they can send their Order ID here to track the status."
            if store_url:
                system_prompt += f"\n\nSTORE URL: {store_url}\nYou can refer the user to this URL for general browsing if no specific products are found."

            # Build messages with conversation history (using more context for 'friendliness')
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add up to 10 messages from conversation history for deep context
            if conversation_history:
                for msg in conversation_history[-10:]:
                    messages.append({"role": msg["role"], "content": msg["content"]})
            
            # For general questions (policies, company info), search company_store first
            if intent == "general_question":
                print(f"[OPENAI_RAG] Intent is 'general_question' - searching company_info collection...")
                
                if self.company_store is not None:
                    try:
                        company_docs = self.company_store.similarity_search(question, k=5)
                        print(f"[OPENAI_RAG] ✓ Found {len(company_docs)} company info documents")
                        
                        if company_docs:
                            # Build context from company info
                            context = "\n\n".join([doc.page_content for doc in company_docs])
                            
                            messages.append({"role": "user", "content": f"Company Information:\n{context}\n\nCustomer asks: {question}\n\nAnswer neatly with Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings), bullet points, and emojis. Organize the information logically so it's easy to read."})
                            response, usage = self.chat(messages)
                            
                            return {
                                "answer": response,
                                "sources": [],  # No product sources for company info
                                "usage": usage
                            }
                    except Exception as e:
                        print(f"[OPENAI_RAG] Company search failed: {e}")
                
                # No company info found - use direct chat WITHOUT product sources
                print(f"[OPENAI_RAG] No company info available - using direct chat (no products)")
                fallback_msg = f"Customer asks: {question}\n\n[SYSTEM NOTE: If this question is about company policy or contact info, and no context was provided, politely inform the customer that you don't have that specific information right now. NEVER provide placeholder or fake links. DO NOT suggest visiting a website if no URL is known."
                if store_url:
                    fallback_msg += f" However, you can mention our website: {store_url}"
                fallback_msg += "]"
                
                messages.append({"role": "user", "content": fallback_msg})
                response, usage = self.chat(messages)
                return {
                    "answer": response,
                    "sources": [],  # NO product sources for general questions
                    "usage": usage,
                    "handoff_to_agent": True # Signal that human help is needed
                }
            
            if self.vector_store is None:
                print(f"[OPENAI_RAG] ⚠️ No vector store - falling back to direct chat")
                messages.append({"role": "user", "content": question})
                response, usage = self.chat(messages)
                return {
                    "answer": response,
                    "sources": [],
                    "usage": usage
                }
            
            # --- CONTEXT-AWARE QUERY REWRITING ---
            search_query = question
            if conversation_history:
                last_user_msgs = [m["content"] for m in conversation_history if m["role"] == "user"]
                # If product search or follow-up question (when/what/why)
                if last_user_msgs and (len(question.split()) <= 4 or intent in ["search_by_attribute", "product_details"]):
                    # Smart merging: take the last product context if available
                    search_query = f"{last_user_msgs[-1]} {question}"
                    print(f"[OPENAI_RAG] Rewrote query using conversation history: '{search_query}'")
            
            # --- EXPLICIT PRICE FILTER EXTRACTION ---
            price_limit = None
            price_match = re.search(r'(?:under|below|less than|within)\s?(?:rs\.?|inr|₹)?\s?(\d+)', search_query.lower())
            if price_match:
                price_limit = float(price_match.group(1))
                print(f"[OPENAI_RAG] Detected price limit: {price_limit}")
            
            # --- DIRECT ID LOOKUP INTERCEPTION ---
            
            # Using search_query instead of question allows it to catch IDs from previous turns in conversation
            direct_id_matches = list(set(re.findall(r'\b\d{8,18}\b', search_query)))
            docs = []
            direct_lookup_success = False
            
            if direct_id_matches and adapter and intent in ["product_search", "check_availability"]:
                print(f"[OPENAI_RAG] Direct IDs detected: {direct_id_matches}. bypassing vector search.")
                try:
                    from langchain_core.documents import Document
                    for product_id in direct_id_matches:
                        product_data = adapter.get_product(product_id)
                        if product_data:
                            # Fetch real-time stock
                            avail_info = {"in_stock": product_data.get("in_stock", False), "stock_quantity": product_data.get("stock_quantity")}
                            if ecommerce_tools:
                                avail = ecommerce_tools.check_availability(adapter, product_id)
                                if avail.get('success'):
                                    avail_info = avail
                            
                            is_in_stock = avail_info.get("in_stock", False)
                            stock_qty = avail_info.get("stock_quantity")
                            new_avail_str = "in stock" if is_in_stock else "out of stock"
                            qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and str(stock_qty) != "N/A" else ""
                            
                            doc_content = f"Product: {product_data.get('title')}\nPrice: {product_data.get('price')} {product_data.get('currency', 'USD')}\nDescription: {product_data.get('description')}\nAvailability: {new_avail_str}{qty_msg}"
                            
                            mock_doc = Document(
                                page_content=doc_content,
                                metadata={
                                    'product': product_data.get('title'),
                                    'product_id': product_id,
                                    'price': product_data.get('price'),
                                    'currency': product_data.get('currency', 'USD'),
                                    'image': product_data.get('image_url'),
                                    'url': product_data.get('url'),
                                    'availability': new_avail_str
                                }
                            )
                            docs.append(mock_doc)
                            
                    if docs:
                        direct_lookup_success = True
                except Exception as e:
                    print(f"[OPENAI_RAG] Direct ID lookup failed: {e}")
            
            if not direct_lookup_success:
                # Smart product retrieval: Get up to 10 candidates for better filtering
                try:
                    print(f"[OPENAI_RAG] Attempting MMR search on products...")
                    # For store_inquiry, fetch more to get broad category coverage
                    fetch_k = 20 if intent != "store_inquiry" else 50
                    result_k = 10 if intent != "store_inquiry" else 30
                    docs = self.vector_store.max_marginal_relevance_search(search_query, k=result_k, fetch_k=fetch_k)
                    print(f"[OPENAI_RAG] ✓ MMR search returned {len(docs)} documents")
                except Exception as e:
                    print(f"[OPENAI_RAG] MMR search failed: {e}, falling back to similarity search")
                    # Fallback to standard similarity search
                    docs = self.vector_store.similarity_search(search_query, k=10)
                    print(f"[OPENAI_RAG] ✓ Similarity search returned {len(docs)} documents")
            
            # For store_inquiry, skip keyword filtering and use all products for category extraction
            if intent == "store_inquiry":
                print(f"[OPENAI_RAG] store_inquiry: skipping keyword filter, using all {len(docs)} docs")
                docs_for_sources = docs
            else:
                # Smart filtering:
                # 1. Check if search query keywords appear in product names (exact match)
                # 2. Exact match → return ALL products with exact keywords
                # 3. No exact match → return ALL related products
                
                # Extract key search terms from question (ignore common words)
                search_terms = search_query.lower().split()
                common_words = {'need', 'want', 'show', 'do', 'you', 'have', 'for', 'a', 'an', 'the', 'me', 'i', 'find', 'looking'}
                search_keywords = [term.strip('?!.,') for term in search_terms if term.lower() not in common_words and len(term) > 2]
                
                print(f"[OPENAI_RAG] Search question: '{search_query}'")
                print(f"[OPENAI_RAG] Search keywords: {search_keywords}")
                
                # Check each document for exact matches
                exact_match_indices = []
                for i, doc in enumerate(docs):
                    product_name = doc.metadata.get('product', '').lower()
                    print(f"[OPENAI_RAG]   Doc {i}: product_name='{product_name}'")
                    # Check if ALL search keywords appear in product name (exact match = all keywords present)
                    has_match = all(keyword.lower() in product_name for keyword in search_keywords) if search_keywords else False
                    if has_match:
                        print(f"[OPENAI_RAG]     ✓ MATCH FOUND (all keywords present)")
                        exact_match_indices.append(i)
                    else:
                        print(f"[OPENAI_RAG]     ❌ No match (not all keywords present)")
                
                print(f"[OPENAI_RAG] Exact match indices: {exact_match_indices}")
                
                if exact_match_indices:
                    # Exact match found - return ALL exact matches
                    print(f"[OPENAI_RAG] ✓ Found {len(exact_match_indices)} exact matches")
                    docs_for_sources = [docs[i] for i in exact_match_indices]
                    print(f"[OPENAI_RAG] Returning {len(docs_for_sources)} exact match documents")
                else:
                    # No exact match - try fuzzy matching for typos (e.g., "Gaame" → "Game")
                    print(f"[OPENAI_RAG] No exact matches found, attempting fuzzy matching...")
                    fuzzy_match_indices = []
                    
                    for i, doc in enumerate(docs):
                        product_name = doc.metadata.get('product', '').lower()
                        print(f"[OPENAI_RAG]   Doc {i}: product_name='{product_name}'")
                        
                        # Check if ALL keywords match (exactly or fuzzy)
                        all_keywords_match = True
                        for keyword in search_keywords:
                            keyword_lower = keyword.lower()
                            
                            # First try exact match
                            if keyword_lower in product_name:
                                print(f"[OPENAI_RAG]     Keyword '{keyword}': exact match ✓")
                                continue
                            
                            # If no exact match, try fuzzy match for this keyword
                            best_similarity = 0
                            for word in product_name.split():
                                similarity = SequenceMatcher(None, keyword_lower, word.lower()).ratio()
                                best_similarity = max(best_similarity, similarity)
                            
                            if best_similarity > 0.75:  # 75% similarity for individual keyword
                                print(f"[OPENAI_RAG]     Keyword '{keyword}': fuzzy match {best_similarity:.1%} ✓")
                            else:
                                print(f"[OPENAI_RAG]     Keyword '{keyword}': no match (best={best_similarity:.1%}) ❌")
                                all_keywords_match = False
                                break
                        
                        if all_keywords_match:
                            print(f"[OPENAI_RAG]     ✓ ALL KEYWORDS MATCH (fuzzy)")
                            fuzzy_match_indices.append(i)
                        else:
                            print(f"[OPENAI_RAG]     ❌ NOT ALL KEYWORDS MATCH")
                    
                    if fuzzy_match_indices:
                        print(f"[OPENAI_RAG] ✓ Found {len(fuzzy_match_indices)} fuzzy matches (typo tolerance)")
                        docs_for_sources = [docs[i] for i in fuzzy_match_indices]
                        print(f"[OPENAI_RAG] Returning {len(docs_for_sources)} fuzzy match documents")
                    else:
                        # NEW: For specific product searches, be strict. If no keyword matches, return empty sources.
                        if intent in ['search_by_attribute', 'search_by_category', 'check_availability']:
                            docs_for_sources = []
                            docs_for_context = [] # CLEAR CONTEXT AS WELL
                            print(f"[OPENAI_RAG] No fuzzy matches found for specific intent '{intent}' - returning EMPTY source list")
                        else:
                            docs_for_sources = docs
                            print(f"[OPENAI_RAG] No fuzzy matches - returning all {len(docs_for_sources)} related products")
            
            # --- APPLY EXPLICIT PRICE FILTER TO DOCS ---
            if price_limit:
                filtered_docs = []
                for doc in docs_for_sources:
                    try:
                        price_str = doc.metadata.get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                        # Handle cases like "Starting at 500"
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_str)
                        if price_match:
                            actual_price = float(price_match.group(1))
                            if actual_price <= price_limit:
                                filtered_docs.append(doc)
                        else:
                            # If we can't find a price, keep it just in case, or discard?
                            # Let's keep it but mark it for the LLM to decide
                            filtered_docs.append(doc)
                    except:
                        filtered_docs.append(doc)
                
                if filtered_docs:
                    print(f"[OPENAI_RAG] Price filter applied: {len(docs_for_sources)} -> {len(filtered_docs)} products")
                    docs_for_sources = filtered_docs
                    # Also update context docs
                    docs_for_context = docs_for_sources[:3]
                else:
                    print(f"[OPENAI_RAG] Price filter returned 0 products. Keeping original for LLM to explain.")
            
            # Use top 2-3 for context to LLM (most relevant, regardless of match type)
            # ONLY if we haven't already cleared it during strict filtering
            if intent not in ['search_by_attribute', 'search_by_category', 'check_availability'] or docs_for_sources:
                 docs_for_context = docs[:3]
            else:
                 docs_for_context = []

            # ────────────────────────────────────────────────────────────────────────
            print(f"[OPENAI_RAG] Using top {len(docs_for_context)} documents for LLM context, {len(docs_for_sources)} for sources")
            
            # Debug: Print metadata from retrieved docs
            for i, doc in enumerate(docs):
                print(f"[OPENAI_RAG]   Doc {i}: metadata={doc.metadata}")
            
            # --- REAL-TIME AVAILABILITY INJECTION ---
            if ecommerce_tools and adapter:
                print(f"[OPENAI_RAG] Running live stock checks for top {min(5, len(docs_for_context))} products...")
                for doc in docs_for_context:
                    meta = doc.metadata if hasattr(doc, 'metadata') else {}
                    product_id = meta.get('product_id') or meta.get('id')
                    
                    if product_id:
                        try:
                            avail_info = ecommerce_tools.check_availability(adapter, product_id)
                            if avail_info.get('success'):
                                is_in_stock = avail_info.get('in_stock', False)
                                stock_qty = avail_info.get('stock_quantity')
                                
                                new_avail_str = "in stock" if is_in_stock else "out of stock"
                                
                                # Update metadata
                                if hasattr(doc, 'metadata'):
                                    doc.metadata['availability'] = new_avail_str
                                    doc.metadata['stock_quantity'] = stock_qty
                                
                                # Update page_content string for LLM logic
                                qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and stock_qty != "N/A" else ""
                                new_text = f"Availability: {new_avail_str}{qty_msg}"
                                if hasattr(doc, 'page_content'):
                                    doc.page_content = re.sub(r'Availability:.*?(?=\n|$)', new_text, doc.page_content)
                            else:
                                print(f"[OPENAI_RAG] Live stock false for {product_id}: {avail_info.get('message')}")
                                if hasattr(doc, 'page_content'):
                                    doc.page_content = re.sub(r'Availability:.*?(?=\n|$)', "Availability: Unknown (Check directly on store)", doc.page_content)
                        except Exception as e:
                            print(f"[OPENAI_RAG] Failed to fetch live stock for {product_id}: {e}")
                            if hasattr(doc, 'page_content'):
                                doc.page_content = re.sub(r'Availability:.*?(?=\n|$)', "Availability: Unknown (Check directly on store)", doc.page_content)

            # Build context from most relevant docs (for LLM reasoning)
            # --- URL INJECTION FOR LLM CONTEXT ---
            for doc in docs_for_context:
                url = doc.metadata.get('url')
                product_id = doc.metadata.get('product_id')
                image = doc.metadata.get('image')
                # Dynamically construct url if missing
                if not url and adapter and product_id:
                    if hasattr(adapter, 'website_url') and adapter.website_url:
                        clean_url = adapter.website_url.rstrip('/')
                        url = f"{clean_url}/products/{product_id}"
                        doc.metadata['url'] = url
                        
                if url and hasattr(doc, 'page_content'):
                    if "Link:" not in doc.page_content:
                        doc.page_content += f"\nLink: {url}"
                        
                if image and hasattr(doc, 'page_content'):
                    if "Image:" not in doc.page_content:
                        doc.page_content += f"\nImage: {image}"

            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Generate SHORT, FRIENDLY answer with conversation history

            # --- FORMATTING RULES BRANCHING ---
            if not docs_for_sources and intent in ["search_by_attribute", "search_by_category", "check_availability"]:
                # DISBALE formatting rules for products if we found none
                format_rules = "IMPORTANT: Since no products were found, DO NOT use any product lists or links. Simply inform the user we carry T-shirts and Shirts for Men, Women, and Kids."
            elif intent == "store_inquiry":
                format_rules = "List the broad categories or types of products we carry. Do NOT list specific items, prices, or links. Ask what they are looking for."
            elif intent == "check_availability":
                format_rules = """CRITICAL FORMATTING GUIDELINES:

If exactly ONE product is returned, use this exact format:
Nice choice! 😄

📦 *[Product Name]*
✅ [In Stock / Out of Stock]
[LINK_OR_IMAGE]

👉 Want me to reserve this for you?

If MULTIPLE products are returned, use this exact format:
🔥 *Here are some great picks:*

1️⃣ *[Product Name]* - [In Stock / Out of Stock]
[LINK_OR_IMAGE]
2️⃣ *[Product Name]* - [In Stock / Out of Stock]
[LINK_OR_IMAGE]
(continue for all items numbering 3️⃣, 4️⃣, etc.)

👉 Which one do you like?"""
            else:
                format_rules = """CRITICAL FORMATTING GUIDELINES:

If exactly ONE product is returned, use this exact format:
Nice choice! 😄

📦 *[Product Name]*
💰 [Price]
[LINK_OR_IMAGE]

👉 Want me to reserve this for you?

If MULTIPLE products are returned, use this exact format:
🔥 *Here are some great picks:*

1️⃣ *[Product Name]* - [Price]
[LINK_OR_IMAGE]
2️⃣ *[Product Name]* - [Price]
[LINK_OR_IMAGE]
(continue for all items numbering 3️⃣, 4️⃣, etc.)

👉 Which one do you like?"""


            # --- ALTERNATIVE SUGGESTIONS LOGIC ---
            if not docs_for_sources and intent in ["search_by_attribute", "search_by_category", "check_availability"]:
                # If no matches found, tell the AI what actually exists so it can suggest alternatives
                available_categories = "T-shirts and Shirts for Men, Women, and Kids"
                pivot_msg = f"\n\nIMPORTANT: We do NOT have the specific product the user asked for. You MUST inform them we don't carry that right now. Instead, suggest that we have {available_categories}."
                # Update the system prompt in the messages list
                if messages and messages[0]["role"] == "system":
                    messages[0]["content"] += pivot_msg
                else:
                    system_prompt += pivot_msg

            messages.append({
   "role": "user",
   "content": f"""
Products available:
{context}

Customer asks:
{question}

STRICT RULES:
1. Start with a friendly introductory sentence as specified in your intent rules.
2. If listing products, use ONLY the products provided in the list above, and you MUST include Title, Price, Status, and URL. This source data MUST be shown as the first priority in your response.
3. COPY the "Link:" URL exactly as provided in the text.
4. Use emojis for a premium feel.
5. You MUST resolve the `[LINK_OR_IMAGE]` line! IF a product provides a "Link:", replace it with `🔗 ` followed by the actual URL. IF a product does NOT have a "Link:", replace it with `📸 ` followed by the actual "Image:" URL! NEVER write the literal words "[Image URL]" and NEVER hallucinate fake URLs like examplestore.com!
{format_rules}
Answer:
"""
})
            response, usage = self.chat(messages)
            
            # Extract CLEAN, CONSISTENT sources (same format across all platforms)
            # Deduplicate by product NAME (normalized) to avoid showing same product multiple times
            sources = []
            seen_products = set()  # Track by normalized product name
            print(f"[OPENAI_RAG] Extracting sources from top {len(docs_for_sources)} documents...")
            for i, doc in enumerate(docs_for_sources):
                # Start with metadata (already clean)
                source_dict = {}
                if hasattr(doc, 'metadata') and doc.metadata:
                    source_dict = doc.metadata.copy()
                
                print(f"[OPENAI_RAG]   Source {i}: raw_metadata={source_dict}")
                
                # Only include standard fields: product, price, product_id, vendor, url, image
                clean_source = {}
                if source_dict.get('product'):
                    clean_source['product'] = source_dict['product']
                if source_dict.get('product_id'):
                    clean_source['product_id'] = source_dict['product_id']
                if source_dict.get('price'):
                    clean_source['price'] = source_dict['price']
                if source_dict.get('vendor'):
                    clean_source['vendor'] = source_dict['vendor']
                if source_dict.get('image'):
                    # Convert HTTP to HTTPS for images
                    image_url = source_dict['image']
                    if image_url.startswith('http://'):
                        image_url = image_url.replace('http://', 'https://', 1)
                    clean_source['image'] = image_url
                if source_dict.get('availability'):
                    clean_source['availability'] = source_dict['availability']
                if source_dict.get('compare_at_price'):
                    clean_source['compare_at_price'] = source_dict['compare_at_price']
                if source_dict.get('on_sale') == 'true' or source_dict.get('on_sale') is True:
                    clean_source['on_sale'] = True
                if source_dict.get('url'):
                    # Convert HTTP to HTTPS for URLs
                    product_url = source_dict['url']
                    if product_url.startswith('http://'):
                        product_url = product_url.replace('http://', 'https://', 1)
                    clean_source['url'] = product_url
                if source_dict.get('catalogid'):
                    clean_source['catalogid'] = source_dict['catalogid']
                
                # If missing product name, extract from content
                if not clean_source.get('product'):
                    content_lines = doc.page_content.split('\n')
                    for line in content_lines[:3]:
                        if line.startswith('Product:'):
                            clean_source['product'] = line.replace('Product:', '').strip()
                            print(f"[OPENAI_RAG]     Extracted product from content: {clean_source['product']}")
                            break
                
                # Deduplicate by normalized product name (case-insensitive, stripped)
                product_name = clean_source.get('product', '').lower().strip()
                if product_name and product_name in seen_products:
                    print(f"[OPENAI_RAG]     ⏭️ Skipping duplicate product: {product_name}")
                    continue
                
                if clean_source.get('product'):
                    print(f"[OPENAI_RAG]     ✓ Adding source: {clean_source['product']}")
                    sources.append(clean_source)
                    seen_products.add(product_name)
                else:
                    print(f"[OPENAI_RAG]     ❌ No product found, skipping this source")
            
            print(f"[OPENAI_RAG] ✓ Final unique sources extracted: {len(sources)}")
            return {
                "answer": response,
                "sources": sources,
                "usage": usage
            }
        except Exception as e:
            print(f"Error in answer_question: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": f"I apologize, I encountered an error: {str(e)}",
                "sources": []
            }
        
    def check_availability(self, product_name: str) -> Dict[str, Any]:
      """Directly check product availability from vector store metadata."""
      if not self.vector_store:
          return {"available": False, "message": "No product data."}
    
      # Search for similar products
      docs = self.vector_store.similarity_search(product_name, k=5)
    
      for doc in docs:
          if doc.metadata.get('product', '').lower() == product_name.lower():
             return {
                "product": product_name,
                "availability": doc.metadata.get('availability', 'Unknown')
             }
          
          return {"product": product_name, "availability": "Not found"}


class GeminiAgent:
    """Gemini agent wrapper."""
    
    def __init__(self, api_key: Optional[str] = None):
        """Initialize Gemini agent."""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.vector_store = None
        self.company_store = None
    
    def chat(self, messages: list, **kwargs) -> tuple:
        """Chat with Gemini."""
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            
            # Convert to Gemini format, separating system instructions
            system_instruction = ""
            contents = []
            
            for msg in messages:
                if msg.get("role") == "system":
                    system_instruction += msg.get("content", "") + "\n"
                else:
                    # Gemini uses 'user' and 'model' roles
                    role = "user" if msg.get("role") == "user" else "model"
                    contents.append({"role": role, "parts": [{"text": msg.get("content", "")}]})
            
            from google.genai.types import GenerateContentConfig
            config = GenerateContentConfig(
                system_instruction=system_instruction.strip() if system_instruction else None,
                temperature=kwargs.get("temperature", 0.7)
            )
            
            response = client.models.generate_content(
                model="gemini-1.5-flash",
                contents=contents,
                config=config
            )
            
            # Estimate/Extract usage
            usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "gemini-1.5-flash"}
            if hasattr(response, 'usage_metadata'):
                usage["prompt_tokens"] = response.usage_metadata.prompt_token_count
                usage["completion_tokens"] = response.usage_metadata.candidates_token_count
                usage["total_tokens"] = response.usage_metadata.total_token_count
                
            return response.text, usage
        except Exception as e:
            print(f"[GeminiAgent] Error: {e}")
            return f"Error: {str(e)}", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "gemini-1.5-flash"}
    
    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None, ecommerce_tools: Any = None, adapter: Any = None, store_url: str = None) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval and conversation memory.
        
        Args:
            question: User's question
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
            store_url: Optional URL of the store to prevent hallucination
        """
        try:
            # Human-like system prompt with personality
            system_prompt = """You are a highly professional, helpful, and empathetic e-commerce expert. Your goal is to provide a premium shopping experience.

CONVERSATIONAL RULES:
1. Use a warm, professional, and slightly enthusiastic tone.
2. If you know the user's focus from previous turns, use that context to avoid repeating info.
3. Keep responses concise but high-quality.
4. SOURCE PRIORITY: Your primary goal is to present the information from the 'Products available' list. This is the only source of truth.
5. ANTI-HALLUCINATION & NAVIGATION LOCKDOWN: NEVER hallucinate fake URLs. Use ONLY links explicitly present in the source data. If no URL is present, DO NOT use phrases like "visit our website" or "check online". NEVER use strings containing "www.", ".com", or "http" if they are not in the context.

FORMATTING RULES (CRITICAL):
- ABSOLUTE RULE: NEVER USE ASTERISKS (*) ANYWHERE IN YOUR RESPONSE. DO NOT USE MARKDOWN BOLDING.
1. Keep the response small, neat and clear. DO NOT write long paragraphs.
2. If you absolutely cannot find any products related to the user's request, reply: "❌ Sorry, we don't have that product in our store right now."
3. Present the products cleanly using the exact format provided below.
4. DO NOT display full details or descriptions unless specifically requested.
5. ALWAYS include the product link!"""

            if intent == "check_availability":
                system_prompt += "\n\nCRITICAL RULE: The user is asking about STOCK/AVAILABILITY. Provide *strictly* only the product name, whether it is 'In Stock ✅' or 'Out of Stock ❌', and the purchase link. Do NOT provide prices, descriptions, or long details."

            elif intent == "general_question":
                system_prompt += "\n\nCRITICAL RULE: The user is asking a general question (FAQ, policy, or course enquiry). Answer using a neat, structured format with Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings), bullet points, and emojis. IMPORTANT: If the source info is already neatly structured with emojis, preserve that exact structure and content."
            elif intent == "product_details":
                system_prompt += "\n\nCRITICAL RULE: The user wants IN-DEPTH details. Provide a beautifully structured response using Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings) (e.g., 💰 Price, ✨ Key Features, 📝 About) based on what is relevant for the item. DO NOT use 'Colors' or 'Options' if not applicable. Use bullet points for features."
            elif intent == "product_comparison":
                system_prompt += "\n\nCRITICAL RULE: The user is comparing products. Provide a side-by-side comparison. For EACH product, list:\n- Name\n- Price 💰\n- Status ✅\n- Key Features ✨\n- Best for 🎯\n- Link 🔗\n\nAt the end, provide a '🏆 AI Expert Recommendation' for specific needs."
            elif intent == "search_by_category":
                system_prompt += "\n\nCRITICAL RULE: Use a highly enthusiastic and professional tone (e.g., 'Certainly! We have an amazing and superb selection of categories for you!'). Follow with a clean product list and links."
            elif intent in ["product_search", "search_by_attribute"]:
                system_prompt += "\n\nCRITICAL RULE: Start with a friendly intro (e.g., 'Yes! We have some great options for you!'). Follow with a clean product list and links."
            elif intent == "store_inquiry":
                system_prompt += """\n\nCRITICAL RULE: The user is asking what products the store sells generally.
- DO NOT say 'Sorry, we don't have that product'. The user is NOT searching for a specific product.
- Analyze ALL the products provided below and GROUP them by their category/type.
- List each category with an emoji and mention how many products are available in that category.
- Format example:
  Welcome to our store! 🛒 Here's what we have:

  👕 T-Shirts — 5 products
  👗 Dresses — 3 products
  👟 Shoes — 4 products
  📱 Electronics — 2 products

  👉 Which category are you interested in?
- Keep it short and neat. DO NOT list individual product names, prices, or links.
- Ask them what category they'd like to explore!"""
            elif intent == "place_order":
                system_prompt += "\n\nCRITICAL RULE: The user wants to place an order. Be extremely friendly! Ask them what kind of product they need (e.g., style, size, color) to help them find it. Explain that they can browse and order directly from our website links, and after ordering, they can send their Order ID here to track the status."
            if store_url:
                system_prompt += f"\n\nSTORE URL: {store_url}\nYou can refer the user to this URL for general browsing if no specific products are found."
            
            # Build conversation context for Gemini (simpler format)
            history_context = ""
            if conversation_history:
                for msg in conversation_history[-5:]:
                    role = "Customer" if msg["role"] == "user" else "Assistant"
                    history_context += f"{role}: {msg['content']}\n"
            
            # For general questions (policies, company info), search company_store first
            if intent == "general_question":
                if self.company_store is not None:
                    try:
                        company_docs = self.company_store.similarity_search(question, k=5)
                        if company_docs:
                            context = "\n\n".join([doc.page_content for doc in company_docs])
                            prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nYou MUST answer the customer's question using ONLY the Company Information provided below. Answer neatly using bullet points and emojis. DO NOT make up info. NEVER provide links or URLs that are not in the info below.\n\nCompany Information:\n{context}\n\nCustomer asks: {question}\n\nAnswer:"
                            response, usage = self.chat([{"role": "user", "content": prompt}])
                            return {"answer": response, "sources": [], "usage": usage}
                    except Exception as e:
                        print(f"[GEMINI_RAG] Company search failed: {e}")
                
                # No company info found - use direct chat WITHOUT product sources
                prompt = f"{system_prompt}\n\n[SYSTEM NOTE: If the customer asks for links or website URLs, and they are not in the conversation history, politely state you don't have them. NEVER provide fake or placeholder links. DO NOT suggest visiting a website if no URL is provided."
                if store_url:
                    prompt += f" However, you can mention our website: {store_url}"
                prompt += "]\n\nPrevious conversation:\n{history_context}\n\nCustomer asks: {question}\n\nAnswer naturally:"
                response, usage = self.chat([{"role": "user", "content": prompt}])
                return {"answer": response, "sources": [], "usage": usage, "handoff_to_agent": True}
            
            if self.vector_store is None:
                # Fallback to direct chat with context
                prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nCustomer asks: {question}\n\nAnswer naturally:"
                response, usage = self.chat([{"role": "user", "content": prompt}])
                return {"answer": response, "sources": [], "usage": usage}
            
            # --- CONTEXT-AWARE QUERY REWRITING ---
            search_query = question
            if conversation_history:
                last_user_msgs = [m["content"] for m in conversation_history if m["role"] == "user"]
                if last_user_msgs and len(question.split()) <= 4:
                    search_query = f"{last_user_msgs[-1]} {question}"
            
            # --- EXPLICIT PRICE FILTER EXTRACTION ---
            price_limit = None
            price_match = re.search(r'(?:under|below|less than|within)\s?(?:rs\.?|inr|₹)?\s?(\d+)', search_query.lower())
            if price_match:
                price_limit = float(price_match.group(1))
            
            # --- DIRECT ID LOOKUP INTERCEPTION ---
            direct_id_matches = list(set(re.findall(r'\b\d{8,18}\b', search_query)))
            docs = []
            direct_lookup_success = False
            
            if direct_id_matches and adapter and intent in ["product_search", "check_availability"]:
                try:
                    from langchain_core.documents import Document
                    for product_id in direct_id_matches:
                        product_data = adapter.get_product(product_id)
                        if product_data:
                            # Fetch real-time stock
                            avail_info = {"in_stock": product_data.get("in_stock", False), "stock_quantity": product_data.get("stock_quantity")}
                            if ecommerce_tools:
                                avail = ecommerce_tools.check_availability(adapter, product_id)
                                if avail.get('success'):
                                    avail_info = avail
                            
                            is_in_stock = avail_info.get("in_stock", False)
                            stock_qty = avail_info.get("stock_quantity")
                            new_avail_str = "in stock" if is_in_stock else "out of stock"
                            qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and str(stock_qty) != "N/A" else ""
                            
                            doc_content = f"Product: {product_data.get('title')}\nPrice: {product_data.get('price')} {product_data.get('currency', 'USD')}\nDescription: {product_data.get('description')}\nAvailability: {new_avail_str}{qty_msg}"
                            
                            mock_doc = Document(
                                page_content=doc_content,
                                metadata={
                                    'product': product_data.get('title'),
                                    'product_id': product_id,
                                    'price': product_data.get('price'),
                                    'currency': product_data.get('currency', 'USD'),
                                    'image': product_data.get('image_url'),
                                    'availability': new_avail_str
                                }
                            )
                            docs.append(mock_doc)
                    if docs:
                        direct_lookup_success = True
                except Exception as e:
                    print(f"[GEMINI_RAG] Direct ID lookup failed: {e}")
            
            if not direct_lookup_success:
                try:
                    docs = self.vector_store.max_marginal_relevance_search(search_query, k=10, fetch_k=20)
                except:
                    docs = self.vector_store.similarity_search(search_query, k=10)
            
            # Extract key search terms from question
            search_terms = search_query.lower().split()
            common_words = {'need', 'want', 'show', 'do', 'you', 'have', 'for', 'a', 'an', 'the', 'me', 'i', 'find', 'looking'}
            search_keywords = [term.strip('?!.,') for term in search_terms if term.lower() not in common_words and len(term) > 2]
            
            # Exact and Fuzzy matching
            exact_match_indices = []
            for i, doc in enumerate(docs):
                product_name = doc.metadata.get('product', '').lower()
                if all(keyword.lower() in product_name for keyword in search_keywords) if search_keywords else False:
                    exact_match_indices.append(i)
            
            if exact_match_indices:
                docs_for_sources = [docs[i] for i in exact_match_indices]
            else:
                fuzzy_match_indices = []
                for i, doc in enumerate(docs):
                    product_name = doc.metadata.get('product', '').lower()
                    all_keywords_match = True
                    for keyword in search_keywords:
                        keyword_lower = keyword.lower()
                        if keyword_lower in product_name: continue
                        best_similarity = 0
                        for word in product_name.split():
                            similarity = SequenceMatcher(None, keyword_lower, word.lower()).ratio()
                            best_similarity = max(best_similarity, similarity)
                        if best_similarity > 0.75: continue
                        else:
                            all_keywords_match = False
                            break
                if fuzzy_match_indices:
                    docs_for_sources = [docs[i] for i in fuzzy_match_indices]
                    docs_for_context = docs_for_sources[:3]
                else:
                    # NEW: For specific product searches, be strict. If no keyword matches, return empty sources.
                    if intent in ['search_by_attribute', 'search_by_category', 'check_availability']:
                        docs_for_sources = []
                        docs_for_context = []
                    else:
                        docs_for_sources = docs
                        docs_for_context = docs[:3]
            
            # --- REAL-TIME AVAILABILITY INJECTION ---
            if ecommerce_tools and adapter:
                for doc in docs_for_context:
                    meta = doc.metadata if hasattr(doc, 'metadata') else {}
                    product_id = meta.get('product_id') or meta.get('id')
                    if product_id:
                        try:
                            avail_info = ecommerce_tools.check_availability(adapter, product_id)
                            if avail_info.get('success'):
                                is_in_stock = avail_info.get('in_stock', False)
                                stock_qty = avail_info.get('stock_quantity')
                                new_avail_str = "in stock" if is_in_stock else "out of stock"
                                doc.metadata['availability'] = new_avail_str
                                doc.metadata['stock_quantity'] = stock_qty
                                qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and stock_qty != "N/A" else ""
                                new_text = f"Availability: {new_avail_str}{qty_msg}"
                                doc.page_content = re.sub(r'Availability:.*?(?=\n|$)', new_text, doc.page_content)
                        except: pass

            # --- PRICE FILTER FALLBACK LOGIC ---
            price_filter_msg = ""
            if price_limit:
                p_filtered = []
                for doc in docs_for_context:
                    try:
                        price_str = doc.metadata.get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_str)
                        if price_match:
                            actual_price = float(price_match.group(1))
                            if actual_price <= price_limit:
                                p_filtered.append(doc)
                    except: pass
                
                if not p_filtered and docs_for_context:
                    # Sort all found products by their proximity to the price limit
                    def price_proximity(doc):
                        try:
                            p_str = doc.metadata.get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                            p_match = re.search(r'(\d+(?:\.\d+)?)', p_str)
                            if p_match: return abs(float(p_match.group(1)) - price_limit)
                        except: pass
                        return 999999
                    
                    docs_for_context = sorted(docs_for_context, key=price_proximity)
                    price_filter_msg = f"\n\nNOTE: I couldn't find any products strictly under your price limit of {price_limit}, but here are some of our best matching 'nearby' options that might interest you:"
                elif p_filtered:
                    docs_for_context = p_filtered

            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Updated COMPARISON prompt for Gemini
            if intent == "product_comparison":
                system_prompt += "\n\nCRITICAL RULE: The user is comparing products. Provide a highly professional side-by-side comparison. For EACH product, list:\n- Price\n- Key Features (Materials, Technology, Unique Specs)\n- Status\n- Best for (Use case)\n- Link\n\nAt the end of the comparison, you MUST provide a final 'AI Expert Recommendation' section explaining which product is better for specific types of users (e.g., 'Product A is better for budget-conscious shoppers, while Product B is superior for high-performance needs')."

            # --- FORMATTING RULES BRANCHING ---
            if not docs_for_sources and intent in ["search_by_attribute", "search_by_category", "check_availability"]:
                format_rules = "IMPORTANT: Since no products were found, DO NOT use any product lists or links. Simply inform the user we carry T-shirts and Shirts for Men, Women, and Kids."
            elif intent == "store_inquiry":
                format_rules = "List the broad categories or types of products we carry. Do NOT list specific items, prices, or links. Ask what they are looking for."
            else:
                format_rules = """CRITICAL FORMATTING GUIDELINES:

If exactly ONE product is returned, use this exact format:
Nice choice! 😄

📦 *[Product Name]*
💰 [Price]
[LINK_OR_IMAGE]

👉 Want me to reserve this for you?

If MULTIPLE products are returned, use this exact format:
🔥 *Here are some great picks:*

1️⃣ *[Product Name]* - [Price]
[LINK_OR_IMAGE]
2️⃣ *[Product Name]* - [Price]
[LINK_OR_IMAGE]
(continue for all items numbering 3️⃣, 4️⃣, etc.)

👉 Which one do you like?"""

            # --- ALTERNATIVE SUGGESTIONS LOGIC ---
            if not docs_for_sources and intent in ["search_by_attribute", "search_by_category", "check_availability"]:
                # If no matches found, tell the AI what actually exists so it can suggest alternatives
                available_categories = "T-shirts and Shirts for Men, Women, and Kids"
                system_prompt += f"\n\nIMPORTANT: We do NOT have the specific product the user asked for. You MUST inform them we don't carry that right now. Instead, suggest that we have {available_categories}."
            
            prompt = f"""
{system_prompt}

Previous conversation:
{history_context}

Products available:
{context}

Customer asks:
{question}
{price_filter_msg}

STRICT RULES:
1. Start with a friendly introductory sentence as specified in your intent rules.
2. If listing products, use ONLY the products provided in the list above, and you MUST include Title, Price, Status, and URL.
3. COPY the "Link:" URL exactly as provided in the text.
4. Use emojis for a premium feel.
5. You MUST resolve the `[LINK_OR_IMAGE]` line! IF a product provides a "Link:", replace it with `🔗 ` followed by the actual URL. IF a product does NOT have a "Link:", replace it with `📸 ` followed by the actual "Image:" URL! NEVER write the literal words "[Image URL]" and NEVER hallucinate fake URLs like example.com or examplestore.com!
{format_rules}
Answer:
"""
            response, usage = self.chat([{"role": "user", "content": prompt}])
            
            # Deduplicate sources
            sources = []
            seen_products = set()
            for doc in docs_for_sources:
                source_dict = doc.metadata.copy() if hasattr(doc, 'metadata') else {}
                clean_source = {}
                for field in ['product', 'product_id', 'price', 'vendor', 'url', 'image', 'availability', 'currency']:
                    if field in source_dict: clean_source[field] = source_dict[field]
                
                # Image HTTPS fix
                if clean_source.get('image') and clean_source['image'].startswith('http://'):
                    clean_source['image'] = clean_source['image'].replace('http://', 'https://', 1)
                
                # Extract name if missing
                if not clean_source.get('product'):
                    for line in doc.page_content.split('\n')[:3]:
                        if line.startswith('Product:'):
                            clean_source['product'] = line.replace('Product:', '').strip()
                            break
                
                product_name = clean_source.get('product', '').lower().strip()
                if product_name and product_name not in seen_products:
                    sources.append(clean_source)
                    seen_products.add(product_name)
            
                return {"answer": response, "sources": sources, "usage": usage}
        except Exception as e:
            return {"answer": f"I apologize, I encountered an error: {str(e)}", "sources": [], "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "gemini-1.5-flash"}}


class PineconeAgent:
    """Agent that uses Pinecone cloud vector storage."""
    
    def __init__(self, client_id: str, api_key: Optional[str] = None, ai_model: str = "openai"):
        """Initialize Pinecone-backed agent.
        
        Args:
            client_id: Client ID (used as Pinecone namespace)
            api_key: OpenAI or Gemini API key
            ai_model: 'openai' or 'gemini'
        """
        self.client_id = client_id
        self.ai_model = ai_model
        self.api_key = api_key
        
        if ai_model == "openai":
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        else:
            self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        
        try:
            from pinecone_storage import pinecone_storage
            self.pinecone = pinecone_storage
            self.enabled = pinecone_storage.enabled
            print(f"[PineconeAgent] Initialized for client {client_id}, enabled={self.enabled}")
        except Exception as e:
            print(f"[PineconeAgent] Failed to initialize: {e}")
            self.pinecone = None
            self.enabled = False
    
    def _get_embeddings_model(self):
        """Get embeddings model - must match training model."""
        if self.ai_model == "gemini":
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            return GoogleGenerativeAIEmbeddings(
                model="models/embedding-001",
                google_api_key=os.getenv("GEMINI_API_KEY")
            )
        else:
            from langchain_openai import OpenAIEmbeddings
            return OpenAIEmbeddings(model="text-embedding-3-small", dimensions=1024, api_key=self.api_key)
    
    def chat(self, messages: list, **kwargs) -> tuple:
        """Chat with LLM. Returns (content, usage)."""
        try:
            if self.ai_model == "gemini":
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                model = genai.GenerativeModel('gemini-1.5-flash')
                prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
                response = model.generate_content(prompt)
                
                # Gemini usage estimation (or extraction if available)
                usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "gemini-1.5-flash"}
                if hasattr(response, 'usage_metadata'):
                    usage["prompt_tokens"] = response.usage_metadata.prompt_token_count
                    usage["completion_tokens"] = response.usage_metadata.candidates_token_count
                    usage["total_tokens"] = response.usage_metadata.total_token_count
                
                try:
                    return response.text, usage
                except (AttributeError, ValueError):
                    if hasattr(response, 'candidates') and response.candidates:
                        return response.candidates[0].content.parts[0].text, usage
                    return "I apologize, but I cannot provide an answer for that right now.", usage
            else:
                from openai import OpenAI
                client = OpenAI(api_key=self.api_key)
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    **kwargs
                )
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                    "model": "gpt-3.5-turbo"
                }
                if response and response.choices:
                    return response.choices[0].message.content, usage
                return "I'm sorry, I couldn't generate a response.", usage
        except Exception as e:
            print(f"[PineconeAgent] Error: {e}")
            return f"Error: {str(e)}", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "model": "unknown"}
    
    def _filter_relevant_products(self, docs: List[Dict[str, Any]], query: str, score_threshold: float = 0.3) -> List[Dict[str, Any]]:
        """
        Filter products by relevance using 3-tier strategy:
        1. Exact match (keyword in product name) - highest priority
        2. Fuzzy match (partial keyword match) - medium priority  
        3. Semantic match (above score threshold) - lowest priority
        
        Returns only truly relevant products.
        """
        query_lower = query.lower()
        stop_words = {'you', 'have', 'the', 'and', 'for', 'with', 'this', 'that', 'what', 'how', 'can', 'are', 'any', 'your',
                      'show', 'products', 'product', 'items', 'item', 'all', 'list', 'give', 'tell', 'want', 'need', 'looking',
                      'see', 'display', 'available', 'got', 'sell', 'selling', 'offer', 'buy', 'get', 'some', 'please', 'could',
                      'is', 'it', 'in', 'stock', 'availability'}
        keywords = [w for w in re.findall(r'\b\w+\b', query_lower) 
                   if len(w) > 2 and w not in stop_words]
        
        print(f"[Filter] Query keywords: {keywords}")
        
        # If no meaningful keywords, or if it's a short follow-up query, we rely on semantic score
        if not keywords:
            print(f"[Filter] No specific keywords - returning top {min(5, len(docs))} products by score")
            return sorted(docs, key=lambda x: x.get('score', 0), reverse=True)[:5]
        
        exact_matches = []
        fuzzy_matches = []
        semantic_matches = []
        
        for doc in docs:
            score = doc.get('score', 0)
            meta = doc.get('metadata', {})
            name = meta.get('name', meta.get('product', '')).lower()
            content = doc.get('page_content', '').lower()
            
            # Count how many keywords match in product name and content
            name_matches = sum(1 for kw in keywords if kw in name)
            content_matches = sum(1 for kw in keywords if kw in content)
            
            # Calculate match percentages
            name_pct = (name_matches / len(keywords) * 100) if keywords else 0
            content_pct = (content_matches / len(keywords) * 100) if keywords else 0
            
            # For short conversational follow-ups (like 'what about red?'), semantic score is king
            if name_pct >= 50: # lowered from 85 for leniency
                doc['match_type'] = 'exact'
                doc['match_pct'] = name_pct
                exact_matches.append(doc)
                print(f"[Filter] EXACT ({name_pct:.0f}%): {name[:50]}... (score={score:.3f})")
            elif content_pct >= 30 and score >= score_threshold: # lowered from 50
                doc['match_type'] = 'fuzzy'
                doc['match_pct'] = content_pct
                fuzzy_matches.append(doc)
                print(f"[Filter] FUZZY ({content_pct:.0f}%): {name[:50]}... (score={score:.3f})")
            elif score >= score_threshold:  # Remove the +0.1 penalty to allow semantic matches for follow-ups
                doc['match_type'] = 'semantic'
                semantic_matches.append(doc)
                print(f"[Filter] SEMANTIC: {name[:50]}... (score={score:.3f})")
            else:
                print(f"[Filter] REJECTED (name={name_pct:.0f}%, content={content_pct:.0f}%): {name[:50]}... (score={score:.3f})")
        
        # Prioritize: exact matches > fuzzy > semantic, up to 5 total
        result = exact_matches
        
        if len(result) < 5:
            result.extend(fuzzy_matches[:5 - len(result)])
        if len(result) < 5:
            # Sort semantic by score
            semantic_matches = sorted(semantic_matches, key=lambda x: x.get('score', 0), reverse=True)
            result.extend(semantic_matches[:5 - len(result)])
            
        # Fallback: if STILL empty, and we have docs, we might be in a follow-up conversation 
        # where keywords don't match the product. Just return the highest scoring products!
        if not result and docs:
            print("[Filter] No matches strictly found, but returning top semantic docs as fallback for conversational continuity.")
            sorted_docs = sorted(docs, key=lambda x: x.get('score', 0), reverse=True)
            result = [d for d in sorted_docs if d.get('score', 0) >= score_threshold][:3]
        
        return result

    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None, ecommerce_tools: Any = None, adapter: Any = None, store_url: str = None) -> Dict[str, Any]:
        """Answer a question using Pinecone RAG.
        
        Args:
            question: User's question
            intent: Detected intent
            conversation_history: History
            ecommerce_tools: Tools
            adapter: Adapter
            store_url: Optional URL
        """
        try:
            from typing import Any
            print(f"\n[PineconeAgent] Query: '{question}' | Intent: {intent}")
            
            system_prompt = """You are a highly professional, helpful, and empathetic e-commerce expert. Your goal is to provide a premium shopping experience.

CONVERSATIONAL RULES:
1. Use a warm, professional, and slightly enthusiastic tone.
2. If you know the user's focus from previous turns, use that context to avoid repeating information.
3. Keep responses concise but high-quality.
4. ALWAYS include the product link if available.
5. ANTI-HALLUCINATION & NAVIGATION LOCKDOWN: NEVER hallucinate fake URLs. Use ONLY links explicitly present in the source data. If no URL is present, DO NOT use phrases like "visit our website" or "check online". NEVER use strings containing "www.", ".com", or "http" if they are not in the context.

FORMATTING RULES (CRITICAL):
- ABSOLUTE RULE: NEVER USE ASTERISKS (*) ANYWHERE IN YOUR RESPONSE. DO NOT USE MARKDOWN BOLDING.
1. Keep the response small, neat and clear. DO NOT write long paragraphs.
2. Present the products cleanly using the exact format provided below.
3. DO NOT display full details or descriptions unless specifically requested.
4. ALWAYS include the product link!
5. NEVER use markdown links like [Text](URL). You MUST print the raw URL string directly!"""

            if intent == "check_availability":
                system_prompt += "\n\nCRITICAL RULE: The user is asking about STOCK/AVAILABILITY. Provide the product name, whether it is 'In Stock ✅' or 'Out of Stock ❌', and the purchase link. Do NOT provide long descriptions unless asked, but ALWAYS include the name and link."
            elif intent == "general_question":
                system_prompt += "\n\nCRITICAL RULE: The user is asking a general question (FAQ, policy, or course enquiry). Answer using a neat, structured format with Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings), bullet points, and emojis. If the source data is already neatly formatted with emojis and structure, you MUST preserve that exact layout and content."
            elif intent == "product_details":
                system_prompt += "\n\nCRITICAL RULE: The user wants IN-DEPTH details. Provide a beautifully structured response using Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings) (e.g., 💰 Price, ✨ Key Features, 📝 About) based on what is relevant for the item. DO NOT use 'Colors' or 'Options' if not applicable (e.g. for courses). Use bullet points for clarity."
            elif intent == "product_comparison":
                system_prompt += "\n\nCRITICAL RULE: The user is comparing products. Provide a clear side-by-side analysis of differences in Price, Material, Colors, and key Features. Include links for both products.\n\nAt the end of the comparison, you MUST provide a final '*--- AI Expert Recommendation ---*' header explaining which product is better for specific types of users."
            elif intent == "search_by_category":
                system_prompt += "\n\nCRITICAL RULE: Use a highly enthusiastic and professional tone (e.g., 'Certainly! We have an amazing and superb selection of categories for you!'). Follow with a clean product list and links."
            elif intent in ["product_search", "search_by_attribute"]:
                system_prompt += "\n\nCRITICAL RULE: Start with a friendly intro (e.g., 'Yes! We have some great options for you!'). Follow with a clean product list and links."
            
            messages = [{"role": "system", "content": system_prompt}]
            
            if conversation_history:
                for msg in conversation_history[-5:]:
                    messages.append({"role": msg["role"], "content": msg["content"]})
            if not self.enabled or not self.pinecone:
                messages.append({"role": "user", "content": question})
                response, usage = self.chat(messages)
                return {"answer": response, "sources": [], "usage": usage}
            
            embeddings_model = self._get_embeddings_model()
            
            # --- CONTEXT-AWARE QUERY REWRITING ---
            search_query = question
            if conversation_history:
                last_user_msgs = [m["content"] for m in conversation_history if m["role"] == "user"]
                if last_user_msgs and len(question.split()) <= 4:
                    search_query = f"{last_user_msgs[-1]} {question}"
            
            # --- EXPLICIT PRICE FILTER EXTRACTION ---
            price_limit = None
            price_match = re.search(r'(?:under|below|less than|within)\s?(?:rs\.?|inr|₹)?\s?(\d+)', search_query.lower())
            if price_match:
                price_limit = float(price_match.group(1))
            
            # --- DIRECT ID LOOKUP INTERCEPTION ---
            direct_id_matches = list(set(re.findall(r'\b\d{8,18}\b', search_query)))
            if direct_id_matches and adapter and intent in ["product_search", "check_availability"]:
                all_product_contents = []
                sources = []
                try:
                    for product_id in direct_id_matches:
                        product_data = adapter.get_product(product_id)
                        if product_data:
                            avail_info = {"in_stock": product_data.get("in_stock", False), "stock_quantity": product_data.get("stock_quantity")}
                            if ecommerce_tools:
                                avail = ecommerce_tools.check_availability(adapter, product_id)
                                if avail.get('success'): avail_info = avail
                            
                            is_in_stock = avail_info.get("in_stock", False)
                            stock_qty = avail_info.get("stock_quantity")
                            new_avail_str = "in stock" if is_in_stock else "out of stock"
                            qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and str(stock_qty) != "N/A" else ""
                            
                            doc_content = f"Product: {product_data.get('title')}\nPrice: {product_data.get('price')} {product_data.get('currency', 'USD')}\nDescription: {product_data.get('description')}\nAvailability: {new_avail_str}{qty_msg}"
                            if product_data.get('url'): doc_content += f"\nLink: {product_data.get('url')}"
                            all_product_contents.append(doc_content)
                            
                            sources.append({
                                'product': product_data.get('title'),
                                'product_id': product_id,
                                'price': product_data.get('price'),
                                'currency': product_data.get('currency', 'USD'),
                                'image': product_data.get('image_url'),
                                'url': product_data.get('url'),
                                'availability': new_avail_str
                            })
                    
                    if all_product_contents:
                        combined_content = "\n\n".join(all_product_contents)
                        messages.append({"role": "user", "content": f"{combined_content}\n\nCustomer asks: {question}\n\nAnswer naturally based on the product info. Follow your STRICT rules for intro and formatting."})
                        response, usage = self.chat(messages)
                        return {"answer": response, "sources": sources, "usage": usage}
                except Exception as e:
                    print(f"[PineconeAgent] Direct ID lookup failed: {e}")
            
            query_embedding = embeddings_model.embed_query(search_query)
            
            if intent == "general_question":
                docs = self.pinecone.search_company_info(self.client_id, query_embedding, top_k=3)
                # Filter by score to avoid "false positives" from unrelated text chunks
                relevant_docs = [d for d in docs if d.get('score', 0) >= 0.4]
                
                if relevant_docs:
                    context = "\n\n".join([d['page_content'] for d in relevant_docs])
                    messages.append({"role": "user", "content": f"You MUST answer the customer's question using ONLY the Company Information provided below. Do NOT make up info. NEVER provide links or URLs that are not in the info below.\n\nCompany Information:\n{context}\n\nCustomer Question: {question}\n\nAnswer neatly using Side Headings (NO bolding, NO asterisks whatsoever - strictly plain text headings), bullet points, and emojis. Structure the answer professionally:"})
                    response, usage = self.chat(messages)
                    return {"answer": response, "sources": [], "usage": usage, "handoff_to_agent": False}
                
                fallback_msg = f"Customer Question: {question}\n\n[SYSTEM NOTE: If this question is about company policy or website URLs, and no context was found, politely state you don't have that info. NEVER provide placeholder or fake links. DO NOT suggest visiting a website if no URL is provided."
                if store_url:
                    fallback_msg += f" However, you can mention our website: {store_url}"
                fallback_msg += "]"
                
                messages.append({"role": "user", "content": fallback_msg})
                response, usage = self.chat(messages)
                return {"answer": response, "sources": [], "usage": usage, "handoff_to_agent": True}
            
            # For store_inquiry, fetch many more products to get a broad view of all categories
            if intent == "store_inquiry":
                docs = self.pinecone.search_products(self.client_id, query_embedding, top_k=50)
                # Do NOT filter by keywords for store_inquiry - we want ALL products to extract categories
                print(f"[PineconeAgent] store_inquiry: fetched {len(docs)} products (no keyword filter)")
            else:
                docs = self.pinecone.search_products(self.client_id, query_embedding, top_k=10)
                docs = self._filter_relevant_products(docs, search_query)
            
            # --- APPLY EXPLICIT PRICE FILTER TO DOCS ---
            if price_limit:
                p_filtered = []
                for doc in docs:
                    try:
                        meta = doc.get('metadata', {})
                        price_str = meta.get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_str)
                        if price_match:
                            actual_price = float(price_match.group(1))
                            if actual_price <= price_limit: p_filtered.append(doc)
                        else: p_filtered.append(doc)
                    except: p_filtered.append(doc)
                if p_filtered: docs = p_filtered
            
            if not docs:
                # FALLBACK: Try company info before giving up — the question might be an FAQ
                try:
                    company_docs = self.pinecone.search_company_info(self.client_id, query_embedding, top_k=3)
                    if company_docs:
                        # Check if company info is actually relevant (score > 0.3)
                        relevant_company_docs = [d for d in company_docs if d.get('score', 0) > 0.3]
                        if relevant_company_docs:
                            context = "\n\n".join([d['page_content'] for d in relevant_company_docs])
                            messages.append({"role": "user", "content": f"You MUST answer the customer's question using ONLY the Company Information provided below. Do NOT make up info. NEVER provide links or URLs (like example.com, companywebsite.com) that are not in the info below.\n\nCompany Information:\n{context}\n\nCustomer Question: {question}\n\nAnswer neatly with bullet points and emojis (structured):"})
                            response, usage = self.chat(messages)
                            return {"answer": response, "sources": [], "usage": usage}
                except Exception as e:
                    print(f"[PineconeAgent] Company info fallback failed: {e}")
                
                messages.append({"role": "user", "content": f"Customer asks: {question}\n\nNo matching products found. Politely let them know and ask if they'd like help finding something else."})
                response, usage = self.chat(messages)
                return {"answer": response, "sources": [], "usage": usage}
            
            # --- REAL-TIME AVAILABILITY INJECTION ---
            if ecommerce_tools and adapter:
                for doc in docs[:3]:
                    meta = doc.get('metadata', {})
                    product_id = meta.get('product_id') or meta.get('id')
                    if product_id:
                        try:
                            avail_info = ecommerce_tools.check_availability(adapter, product_id)
                            if avail_info.get('success'):
                                is_in_stock = avail_info.get('in_stock', False)
                                stock_qty = avail_info.get('stock_quantity')
                                new_avail_str = "in stock" if is_in_stock else "out of stock"
                                doc['metadata']['availability'] = new_avail_str
                                doc['metadata']['stock_quantity'] = stock_qty
                                qty_msg = f" (Qty: {stock_qty})" if stock_qty is not None and stock_qty != "N/A" else ""
                                new_text = f"Availability: {new_avail_str}{qty_msg}"
                                doc['page_content'] = re.sub(r'Availability:.*?(?=\n|$)', new_text, doc.get('page_content', ''))
                        except: pass
                    
                    # --- URL INJECTION FOR LLM CONTEXT ---
                    url = meta.get('url')
                    image = meta.get('image')
                    if not url and adapter and product_id:
                        if hasattr(adapter, 'website_url') and adapter.website_url:
                            clean_url = adapter.website_url.rstrip('/')
                            url = f"{clean_url}/products/{product_id}"
                            doc['metadata']['url'] = url
                        else:
                            try:
                                p_details = adapter.get_product(product_id)
                                if p_details and p_details.get('url'):
                                    url = p_details.get('url')
                                    doc['metadata']['url'] = url
                            except: pass

                    if url and 'page_content' in doc:
                        if "Link:" not in doc['page_content']:
                            doc['page_content'] += f"\nLink: {url}"
                            
                    if image and 'page_content' in doc:
                        if "Image:" not in doc['page_content']:
                            doc['page_content'] += f"\nImage: {image}"

            # --- PRICE FILTER FALLBACK LOGIC ---
            price_filter_msg = ""
            current_docs = docs[:5]
            if price_limit:
                p_filtered = []
                for doc in current_docs:
                    try:
                        price_str = doc.get('metadata', {}).get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                        price_match = re.search(r'(\d+(?:\.\d+)?)', price_str)
                        if price_match:
                            actual_price = float(price_match.group(1))
                            if actual_price <= price_limit:
                                p_filtered.append(doc)
                    except: pass
                
                if not p_filtered and current_docs:
                    # Sort all found products by their proximity to the price limit
                    def price_proximity(doc):
                        try:
                            p_str = doc.get('metadata', {}).get('price', '0').replace('₹', '').replace('$', '').replace(',', '').strip()
                            p_match = re.search(r'(\d+(?:\.\d+)?)', p_str)
                            if p_match: return abs(float(p_match.group(1)) - price_limit)
                        except: pass
                        return 999999
                    
                    current_docs = sorted(current_docs, key=price_proximity)
                    price_filter_msg = f"\n\nNOTE: I couldn't find any products strictly under your price limit of {price_limit}, but here are some of our best matching 'nearby' options that might interest you:"
                elif p_filtered:
                    current_docs = p_filtered
            
            # For store_inquiry, use ALL retrieved products to build a comprehensive category list
            if intent == "store_inquiry":
                current_docs = docs  # Use all fetched products, not just top 5
            
            context = "\n\n---\n\n".join([d['page_content'] for d in current_docs])
            
            # Updated COMPARISON prompt for Pinecone
            if intent == "product_comparison":
                system_prompt += "\n\nCRITICAL RULE: The user is comparing products. Provide a side-by-side comparison. For EACH product, list:\n- Name\n- Price 💰\n- Status ✅\n- Key Features ✨\n- Best for 🎯\n- Link 🔗\n\nAt the end, provide a '🏆 AI Expert Recommendation' for specific needs."
            elif intent == "store_inquiry":
                system_prompt += """\n\nCRITICAL RULE: The user is asking what products the store sells generally.
- DO NOT say 'Sorry, we don't have that product'. The user is NOT searching for a specific product.
- Analyze ALL the products provided below and GROUP them by their category/type.
- List each category with an emoji and mention how many products are available in that category.
- Format example:
  Welcome to our store! 🛒 Here's what we have:

  👕 T-Shirts — 5 products
  👗 Dresses — 3 products
  👟 Shoes — 4 products
  📱 Electronics — 2 products

  👉 Which category are you interested in?
- Keep it short and neat. DO NOT list individual product names, prices, or links.
- Ask them what category they'd like to explore!"""
            elif intent == "place_order":
                system_prompt += "\n\nCRITICAL RULE: The user wants to place an order. Be extremely friendly! Ask them what kind of product they need (e.g., style, size, color) to help them find it. Explain that they can browse and order directly from our website links, and after ordering, they can send their Order ID here to track the status."

            # Determine formatting guidelines based on intent
            if intent == "store_inquiry":
                format_guidelines = """CRITICAL RULE: The user is asking what products the store carries generally.
                - Analyze ALL the products provided below.
                - GROUP them by Category, Gender, or Style (e.g., Men's T-Shirts, Women's Collection, Anime Tees).
                - List each group with a relevant emoji and the COUNT of products in that group.
                - Use a friendly intro like "Welcome! 🛒 Here's a summary of what we have available for you:"
                - STIGMA RULE: DO NOT list individual product names, prices, or links here.
                - Example format:
                  👕 Men's T-Shirts — 25 items
                  👗 Women's Collection — 10 items 
                - Ask the user which category or style they would like to explore!"""
            elif intent == "check_availability":
                format_guidelines = '''CRITICAL FORMATTING GUIDELINES (AVAILABILITY):
                If exactly ONE product is returned, use this exact format:
                Nice choice! 😄

                📦 *[Product Name]*
                ✅ [In Stock / Out of Stock]
                [LINK_OR_IMAGE]

                👉 Want me to reserve this for you?

                If MULTIPLE products are returned, use this exact format:
                🔥 *Here are some great picks:*

                1️⃣ *[Product Name]* - [In Stock / Out of Stock]
                [LINK_OR_IMAGE]
                2️⃣ *[Product Name]* - [In Stock / Out of Stock]
                [LINK_OR_IMAGE]
                (continue for all items numbering 3️⃣, 4️⃣, etc.)

                👉 Which one do you like?'''
            else:
                format_guidelines = '''CRITICAL FORMATTING GUIDELINES:
                If exactly ONE product is returned, use this exact format:
                Nice choice! 😄

                📦 *[Product Name]*
                💰 [Price]
                [LINK_OR_IMAGE]

                👉 Want me to reserve this for you?

                If MULTIPLE products are returned, use this exact format:
                🔥 *Here are some great picks:*

                1️⃣ *[Product Name]* - [Price]
                [LINK_OR_IMAGE]
                2️⃣ *[Product Name]* - [Price]
                [LINK_OR_IMAGE]
                (continue for all items numbering 3️⃣, 4️⃣, etc.)

                👉 Which one do you like?'''

            messages.append({"role": "user", "content": f"""Available Products to use:
{context}

Customer Question: "{question}"
{price_filter_msg}

STRICT RULES:
1. Start with a friendly introductory sentence as specified in your intent rules.
2. If listing products, use ONLY the products provided in the list above, and you MUST include Title, Price, Status, and URL.
3. COPY the "Link:" URL exactly as provided in the text.
4. Use emojis for a premium feel.
5. You MUST resolve the `[LINK_OR_IMAGE]` line! IF a product provides a "Link:", replace it with `🔗 ` followed by the actual URL. IF a product does NOT have a "Link:", replace it with `📸 ` followed by the actual "Image:" URL! NEVER write the literal words "[Image URL]" and NEVER hallucinate fake URLs like example.com or examplestore.com!
{format_guidelines}"""})
            
            response, usage = self.chat(messages)
            
            sources = []
            seen_products = set()
            for doc in docs[:3]:
                meta = doc.get('metadata', {})
                p_name = meta.get('name', meta.get('product', meta.get('title', '')))
                if not p_name or p_name.lower() in seen_products: continue
                seen_products.add(p_name.lower())
                
                source = {
                    'product': p_name,
                    'product_id': meta.get('product_id', ''),
                    'price': meta.get('price', ''),
                    'currency': meta.get('currency', 'USD'),
                    'availability': meta.get('availability', 'in stock'),
                    'image': meta.get('image', ''),
                    'url': meta.get('url', '')
                }
                # HTTPS fix for images and URLs
                if source['image'].startswith('http://'):
                    source['image'] = source['image'].replace('http://', 'https://', 1)
                if source['url'].startswith('http://'):
                    source['url'] = source['url'].replace('http://', 'https://', 1)
                sources.append(source)
            
            return {"answer": response, "sources": sources, "usage": usage}
            
        except Exception as e:
            print(f"[PineconeAgent] FATAL Error: {e}")
            return {"answer": f"I apologize, but I encountered an error: {str(e)[:50]}...", "sources": []}
