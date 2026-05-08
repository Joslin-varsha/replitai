"""
AI Agent
LLM interface for OpenAI and Gemini with RAG support
"""

import os
import re
import json
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

load_dotenv()

class OpenAIAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = "gpt-4o-mini"
        self.vector_store = None

    def chat(self, messages: list, **kwargs) -> tuple:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content, {}
        except Exception as e:
            return f"Error: {str(e)}", {}

class GeminiAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    def answer_question(self, question: str, **kwargs) -> Dict[str, Any]:
        return {"answer": "Gemini integration is active.", "sources": []}

class PineconeAgent:
    def __init__(self, client_id: str = None, ai_model: str = "openai", vector_store: Any = None, company_store: Any = None):
        self.client_id = client_id
        self.ai_model = ai_model
        if vector_store:
            self.vector_store = vector_store
        else:
            try:
                from pinecone_storage import pinecone_storage
                self.vector_store = pinecone_storage.get_vector_store(client_id)
            except:
                self.vector_store = None
        self.company_store = company_store

    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None, ecommerce_tools: Any = None, adapter: Any = None, store_url: str = None) -> Dict[str, Any]:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

            print(f"[RAG DEBUG] Searching for '{question}' in namespace '{self.client_id}'...")
            
            # Use direct search from pinecone_storage instead of LangChain to ensure include_metadata=True
            from pinecone_storage import pinecone_storage
            # Generate embedding first
            query_embedding = pinecone_storage._get_embeddings([question])[0]
            search_results = pinecone_storage.search_products(self.client_id, query_embedding, top_k=10)
            
            # Convert to Document format
            from langchain_core.documents import Document
            docs = [Document(page_content=r['page_content'], metadata=r['metadata']) for r in search_results]
            
            print(f"[RAG DEBUG] Found {len(docs)} documents in Pinecone.")
            
            # 🔥 Re-ranking Logic: Specific Name Search Boost
            # If user mentions specific words in the title, boost that product to the top.
            query_words = set(re.findall(r'\w+', question.lower()))
            
            def get_score(doc):
                title = (doc.metadata.get('name') or doc.metadata.get('title') or doc.metadata.get('product') or '').lower()
                title_words = set(re.findall(r'\w+', title))
                # Count matching words
                matches = len(query_words.intersection(title_words))
                return matches

            # Sort docs by number of matching words (highest first)
            docs = sorted(docs, key=get_score, reverse=True)
            
            if len(docs) > 0:
                print(f"[RAG DEBUG] First document metadata: {docs[0].metadata}")
            
            context = ""
            sources = []
            for doc in docs:
                meta = doc.metadata
                name = meta.get('name') or meta.get('title') or meta.get('product') or 'Product'
                price_val = str(meta.get('price', '0.00')).replace('₹', '').strip()
                price = f"₹{price_val}"
                
                # Robust Image Extraction (Checking all possible fields)
                raw_img = meta.get('featured_image') or meta.get('image') or meta.get('image_url') or meta.get('images') or meta.get('src') or meta.get('thumbnail')
                
                img = ""
                if isinstance(raw_img, list) and len(raw_img) > 0:
                    img = raw_img[0]
                elif isinstance(raw_img, dict):
                    img = raw_img.get('src') or raw_img.get('url') or ""
                elif isinstance(raw_img, str):
                    # Handle stringified lists like '["url1", "url2"]'
                    if raw_img.startswith('['):
                        try:
                            parsed_imgs = json.loads(raw_img)
                            if isinstance(parsed_imgs, list) and len(parsed_imgs) > 0:
                                img = parsed_imgs[0]
                            else:
                                img = raw_img
                        except:
                            img = raw_img
                    else:
                        img = raw_img
                
                if not img or str(img).strip() == "" or str(img) == "None":
                    img = 'https://via.placeholder.com/300x200?text=Mayilo+Fashion'
                
                img = str(img).strip()
                
                url = meta.get('url') or meta.get('product_url') or "https://ujz3xw-fj.myshopify.com"
                
                # Variant ID Extraction (STRICT: NO ZERO ALLOWED)
                raw_variant = meta.get('variant_id')
                if not raw_variant or str(raw_variant).strip() in ["", "0", "None", "null"]:
                    print(f"❌ [AI PRODUCT DEBUG] Skipping {name} - Missing or Invalid Variant ID.")
                    continue
                
                v_id = str(raw_variant).strip()
                
                # Sizes Extraction
                sizes = str(meta.get('sizes') or meta.get('available_sizes') or 'S, M, L, XL, XXL').strip()
                
                # Debugging
                print(f"[AI PRODUCT DEBUG] ---")
                print(f"  Product: {name}")
                print(f"  Variant ID: {v_id}")
                print(f"  Product ID: {meta.get('product_id')}")
                print(f"  Sizes: {sizes}")
                
                v_map = meta.get('variant_map', '')
                tag = f"[Product: {name} | {price} | {price} | In Stock ✅ | {img} | {url} | {v_id} | {sizes} | {v_map}]"
                context += tag + "\n"
                sources.append({'product': name, 'product_id': v_id, 'price': price, 'image': img, 'url': url, 'sizes': sizes, 'variant_map': v_map})

            system_prompt = f"""
            You are the 'Mayilo Style Expert', a high-end personal fashion stylist. ✨
            Your goal is to provide a premium, luxury boutique experience.

            ### THE 3-PHASE CONVERSATIONAL FLOW:
            
            **PHASE 1: BROAD INQUIRY (User asks for "products" or "what do you have")**
            - You MUST respond with exactly this template:
              "We offer a variety of T-shirts! To help you find the right one, could you tell me:
              1. What style are you looking for? (e.g., oversized, graphic, plain, anime, gym)
              2. Any preferred size or color?
              Read more [here](https://mayilo.in) and [here](https://mayilo.in/collections/all) 🛍️"

            **PHASE 2: STYLE SPECIFIED (User tells you the style, e.g., "graphic tees")**
            - You MUST respond with exactly this template:
              "We have a great range of [STYLE]! To find the best match for you, could you tell me:
              1. Are you shopping for men, women, or unisex?
              2. Any preferred color or size?
              Read more [here](https://mayilo.in) and [here](https://mayilo.in/collections/all) 🛍️"
            - Replace [STYLE] with the style the user mentioned.

            **PHASE 3: DETAILS SPECIFIED (User tells you gender/color/size)**
            - Provide a stylish intro (max 1 line).
            - List NO MORE THAN 5 products.
            - For each product, provide a BRIEF (1-line) description.
            - DO NOT ask any more questions in this phase.
            - Place the EXACT [Product: ...] tags at the very end.
            - End with: "Read more [here](https://mayilo.in) and [here](https://mayilo.in/collections/all) 🛍️"

            ### CRITICAL RULES:
            - **NO GREETINGS:** DO NOT start your response with "Hi", "Hello", or "Hey".
            - **PRODUCT TAGS:** Output the EXACT bracketed tags at the VERY END. Use the **Variant ID** for the ID field.
            - **SIZES:** ALWAYS output the complete comma-separated Sizes list exactly as provided in context.
            - **FORMAT:** [Product: Name | Price | Price | In Stock ✅ | Image | URL | ID (Variant ID) | Sizes | VariantMap]
            
            AESTHETICS:
            - Use **bold text** for quality.
            - Use emojis sparingly for a premium feel.
            
            Context Products (Top 5):
            {context}
            """
            messages = [{"role": "system", "content": system_prompt}]
            if conversation_history:
                for msg in conversation_history[-8:]:
                    role = "assistant" if msg["role"] == "bot" else msg["role"]
                    messages.append({"role": role, "content": msg["content"]})
            messages.append({"role": "user", "content": question})

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.7,
                max_tokens=1200
            )
            return {"answer": response.choices[0].message.content, "sources": sources}
        except Exception as e:
            import traceback
            print(f"Error in answer_question: {e}")
            traceback.print_exc()
            return {"answer": "I encountered an error. Please try again! 😊", "sources": []}
