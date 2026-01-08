"""
AI Agent
LLM interface for OpenAI and Gemini with RAG support
"""

import os
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv
from difflib import SequenceMatcher

load_dotenv()

# Import GCS storage for production deployments
try:
    from gcs_storage import gcs_storage
except:
    gcs_storage = None


class OpenAIAgent:
    """OpenAI agent wrapper with RAG support."""
    
    def __init__(self, api_key: Optional[str] = None, persist_directory: Optional[str] = None):
        """Initialize OpenAI agent."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = "gpt-3.5-turbo"
        self.persist_directory = persist_directory
        self.vector_store = None
        self.company_store = None
        
        # Load vector store if path provided
        if persist_directory:
            # Handle both local and GCS paths
            try:
                from langchain_community.vectorstores import Chroma
                
                # For GCS paths, try to load with gcsfs
                if persist_directory.startswith("gs://") and gcs_storage:
                    print(f"[OPENAI] Loading from GCS: {persist_directory}")
                    # ChromaDB with GCS - will use gcsfs automatically
                    self.vector_store = Chroma(
                        persist_directory=persist_directory,
                        embedding_function=self._get_embeddings()
                    )
                    print(f"[OPENAI] Loaded GCS vector store from {persist_directory}")
                elif os.path.exists(persist_directory):
                    # Local filesystem - load products collection
                    self.vector_store = Chroma(
                        persist_directory=persist_directory,
                        embedding_function=self._get_embeddings(),
                        collection_name="products"
                    )
                    print(f"[OPENAI] Loaded 'products' collection from {persist_directory}")
                    
                    # Also try to load company_info collection for comprehensive search
                    try:
                        self.company_store = Chroma(
                            persist_directory=persist_directory,
                            embedding_function=self._get_embeddings(),
                            collection_name="company_info"
                        )
                        print(f"[OPENAI] Also loaded 'company_info' collection")
                    except:
                        self.company_store = None
            except Exception as e:
                print(f"Warning: Could not load vector store: {e}")
    
    def _get_embeddings(self):
        """Get embeddings model - must match training model (1024 dim for Pinecone)."""
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model="text-embedding-3-small", dimensions=1024, api_key=self.api_key)
    
    def chat(self, messages: list, **kwargs) -> str:
        """Chat with OpenAI."""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                **kwargs
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error: {str(e)}"
    
    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval and conversation memory.
        
        Args:
            question: User's question
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
        """
        try:
            print(f"\n[OPENAI_RAG] Starting answer_question: '{question}'")
            print(f"[OPENAI_RAG] Intent: {intent}")
            print(f"[OPENAI_RAG] Conversation history: {len(conversation_history or [])} messages")
            print(f"[OPENAI_RAG] Vector store exists: {self.vector_store is not None}")
            print(f"[OPENAI_RAG] Company store exists: {self.company_store is not None}")
            
            # Human-like system prompt with personality
            system_prompt = """You are a friendly, helpful customer service assistant. Your personality:
- Be warm and conversational (like talking to a friend, not a robot)
- Use the customer's context from previous messages when relevant
- Keep answers SHORT (2-3 sentences max) - no long paragraphs
- If something is unclear, ask a simple follow-up question
- Be empathetic and understanding

Remember previous conversation context to give personalized responses."""

            # Build messages with conversation history
            messages = [{"role": "system", "content": system_prompt}]
            
            # Add last 5 messages from conversation history for context
            if conversation_history:
                for msg in conversation_history[-5:]:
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
                            
                            messages.append({"role": "user", "content": f"Company Information:\n{context}\n\nCustomer asks: {question}\n\nAnswer naturally in 2-3 sentences:"})
                            response = self.chat(messages)
                            
                            return {
                                "answer": response,
                                "sources": []  # No product sources for company info
                            }
                    except Exception as e:
                        print(f"[OPENAI_RAG] Company search failed: {e}")
                
                # No company info found - use direct chat WITHOUT product sources
                print(f"[OPENAI_RAG] No company info available - using direct chat (no products)")
                messages.append({"role": "user", "content": question})
                response = self.chat(messages)
                return {
                    "answer": response,
                    "sources": []  # NO product sources for general questions
                }
            
            if self.vector_store is None:
                print(f"[OPENAI_RAG] ⚠️ No vector store - falling back to direct chat")
                # Fallback to direct chat with conversation context
                messages.append({"role": "user", "content": question})
                response = self.chat(messages)
                return {
                    "answer": response,
                    "sources": []
                }
            
            # Smart product retrieval: Get up to 10 candidates for better filtering
            try:
                print(f"[OPENAI_RAG] Attempting MMR search on products...")
                # Retrieve more candidates for better filtering
                docs = self.vector_store.max_marginal_relevance_search(question, k=10, fetch_k=20)
                print(f"[OPENAI_RAG] ✓ MMR search returned {len(docs)} documents")
            except Exception as e:
                print(f"[OPENAI_RAG] MMR search failed: {e}, falling back to similarity search")
                # Fallback to standard similarity search
                docs = self.vector_store.similarity_search(question, k=10)
                print(f"[OPENAI_RAG] ✓ Similarity search returned {len(docs)} documents")
            
            # Smart filtering:
            # 1. Check if search query keywords appear in product names (exact match)
            # 2. Exact match → return ALL products with exact keywords
            # 3. No exact match → return ALL related products
            
            # Extract key search terms from question (ignore common words)
            search_terms = question.lower().split()
            common_words = {'need', 'want', 'show', 'do', 'you', 'have', 'for', 'a', 'an', 'the', 'me', 'i', 'find', 'looking'}
            search_keywords = [term.strip('?!.,') for term in search_terms if term.lower() not in common_words and len(term) > 2]
            
            print(f"[OPENAI_RAG] Search question: '{question}'")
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
                    # No fuzzy match either - return ALL retrieved products for user to pick
                    docs_for_sources = docs
                    print(f"[OPENAI_RAG] No fuzzy matches - returning all {len(docs_for_sources)} related products")
            
            # Use top 2-3 for context to LLM (most relevant, regardless of match type)
            docs_for_context = docs[:3]
            print(f"[OPENAI_RAG] Using top {len(docs_for_context)} documents for LLM context, {len(docs_for_sources)} for sources")
            
            # Debug: Print metadata from retrieved docs
            for i, doc in enumerate(docs):
                print(f"[OPENAI_RAG]   Doc {i}: metadata={doc.metadata}")
            
            # Build context from most relevant docs (for LLM reasoning)
            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Generate SHORT, FRIENDLY answer with conversation history
            messages.append({
                "role": "user",
                "content": f"Products available:\n{context}\n\nCustomer asks: {question}\n\nReply naturally in 1-2 sentences, friendly and helpful."
            })
            response = self.chat(messages)
            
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
                if source_dict.get('url'):
                    clean_source['url'] = source_dict['url']
                if source_dict.get('image'):
                    # Convert HTTP to HTTPS for images
                    image_url = source_dict['image']
                    if image_url.startswith('http://'):
                        image_url = image_url.replace('http://', 'https://', 1)
                    clean_source['image'] = image_url
                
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
                "sources": sources
            }
        except Exception as e:
            print(f"Error in answer_question: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": f"I apologize, I encountered an error: {str(e)}",
                "sources": []
            }


class GeminiAgent:
    """Gemini agent wrapper with RAG support."""
    
    def __init__(self, api_key: Optional[str] = None, persist_directory: Optional[str] = None):
        """Initialize Gemini agent."""
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.persist_directory = persist_directory
        self.vector_store = None
        self.company_store = None
        
        # Load vector store if path provided
        if persist_directory and os.path.exists(persist_directory):
            try:
                from langchain_community.vectorstores import Chroma
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                
                embeddings = GoogleGenerativeAIEmbeddings(
                    model="models/embedding-001",
                    google_api_key=self.api_key
                )
                
                # Load products collection
                self.vector_store = Chroma(
                    persist_directory=persist_directory,
                    embedding_function=embeddings,
                    collection_name="products"
                )
                print(f"[GEMINI] Loaded 'products' collection from {persist_directory}")
                
                # Also try to load company_info collection
                try:
                    self.company_store = Chroma(
                        persist_directory=persist_directory,
                        embedding_function=embeddings,
                        collection_name="company_info"
                    )
                    print(f"[GEMINI] Also loaded 'company_info' collection")
                except:
                    self.company_store = None
            except Exception as e:
                print(f"Warning: Could not load vector store: {e}")
    
    def chat(self, messages: list, **kwargs) -> str:
        """Chat with Gemini."""
        try:
            from google import genai
            client = genai.Client(api_key=self.api_key)
            
            # Convert to Gemini format
            content = messages[-1].get("content", "") if messages else ""
            
            response = client.models.generate_content(
                model="gemini-pro",
                contents=content,
                **kwargs
            )
            return response.text
        except Exception as e:
            return f"Error: {str(e)}"
    
    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval and conversation memory.
        
        Args:
            question: User's question
            intent: Detected intent - 'product_search' or 'general_question'
            conversation_history: List of previous messages for context
        """
        try:
            # Human-like system prompt with personality
            system_prompt = """You are a friendly, helpful customer service assistant. Your personality:
- Be warm and conversational (like talking to a friend, not a robot)
- Use the customer's context from previous messages when relevant
- Keep answers SHORT (2-3 sentences max) - no long paragraphs
- If something is unclear, ask a simple follow-up question
- Be empathetic and understanding

Remember previous conversation context to give personalized responses."""

            # Build conversation context for Gemini (simpler format)
            history_context = ""
            if conversation_history:
                for msg in conversation_history[-5:]:
                    role = "Customer" if msg["role"] == "user" else "Assistant"
                    history_context += f"{role}: {msg['content']}\n"
            
            # For general questions (policies, company info), search company_store first
            if intent == "general_question":
                print(f"[GEMINI_RAG] Intent is 'general_question' - searching company_info collection...")
                
                if self.company_store is not None:
                    try:
                        company_docs = self.company_store.similarity_search(question, k=5)
                        print(f"[GEMINI_RAG] Found {len(company_docs)} company info documents")
                        
                        if company_docs:
                            context = "\n\n".join([doc.page_content for doc in company_docs])
                            
                            prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nCompany Information:\n{context}\n\nCustomer asks: {question}\n\nAnswer naturally in 2-3 sentences:"
                            response = self.chat([{"role": "user", "content": prompt}])
                            
                            return {
                                "answer": response,
                                "sources": []
                            }
                    except Exception as e:
                        print(f"[GEMINI_RAG] Company search failed: {e}")
                
                # No company info found - use direct chat WITHOUT product sources
                print(f"[GEMINI_RAG] No company info available - using direct chat (no products)")
                prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nCustomer asks: {question}\n\nAnswer naturally:"
                response = self.chat([{"role": "user", "content": prompt}])
                return {
                    "answer": response,
                    "sources": []  # NO product sources for general questions
                }
            
            if self.vector_store is None:
                # Fallback to direct chat with context
                prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nCustomer asks: {question}\n\nAnswer naturally:"
                response = self.chat([{"role": "user", "content": prompt}])
                return {
                    "answer": response,
                    "sources": []
                }
            
            # Smart product retrieval: Get up to 10 candidates for better filtering
            try:
                docs = self.vector_store.max_marginal_relevance_search(question, k=10, fetch_k=20)
            except:
                docs = self.vector_store.similarity_search(question, k=10)
            
            # Smart filtering:
            # 1. Check if search query keywords appear in product names (exact match)
            # 2. Exact match → return ALL products with exact keywords
            # 3. No exact match → return ALL related products
            
            # Extract key search terms from question (ignore common words)
            search_terms = question.lower().split()
            common_words = {'need', 'want', 'show', 'do', 'you', 'have', 'for', 'a', 'an', 'the', 'me', 'i', 'find', 'looking'}
            search_keywords = [term.strip('?!.,') for term in search_terms if term.lower() not in common_words and len(term) > 2]
            
            # Check each document for exact matches
            exact_match_indices = []
            for i, doc in enumerate(docs):
                product_name = doc.metadata.get('product', '').lower()
                # Check if ALL search keywords appear in product name (exact match = all keywords present)
                if all(keyword.lower() in product_name for keyword in search_keywords) if search_keywords else False:
                    exact_match_indices.append(i)
            
            if exact_match_indices:
                # Exact match found - return ALL exact matches
                docs_for_sources = [docs[i] for i in exact_match_indices]
            else:
                # No exact match - try fuzzy matching for typos (e.g., "Gaame" → "Game")
                fuzzy_match_indices = []
                
                for i, doc in enumerate(docs):
                    product_name = doc.metadata.get('product', '').lower()
                    
                    # Check if ALL keywords match (exactly or fuzzy)
                    all_keywords_match = True
                    for keyword in search_keywords:
                        keyword_lower = keyword.lower()
                        
                        # First try exact match
                        if keyword_lower in product_name:
                            continue
                        
                        # If no exact match, try fuzzy match for this keyword
                        best_similarity = 0
                        for word in product_name.split():
                            similarity = SequenceMatcher(None, keyword_lower, word.lower()).ratio()
                            best_similarity = max(best_similarity, similarity)
                        
                        if best_similarity > 0.75:  # 75% similarity for individual keyword
                            continue
                        else:
                            all_keywords_match = False
                            break
                    
                    if all_keywords_match:
                        fuzzy_match_indices.append(i)
                
                if fuzzy_match_indices:
                    # Fuzzy match found (typo tolerance)
                    docs_for_sources = [docs[i] for i in fuzzy_match_indices]
                else:
                    # No fuzzy match either - return ALL retrieved products for user to pick
                    docs_for_sources = docs
            
            # Use top 2-3 for context to LLM (most relevant, regardless of match type)
            docs_for_context = docs[:3]
            
            # Build context from most relevant docs
            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Generate SHORT, FRIENDLY answer with conversation history
            prompt = f"{system_prompt}\n\nPrevious conversation:\n{history_context}\n\nProducts available:\n{context}\n\nCustomer asks: {question}\n\nReply naturally in 1-2 sentences, friendly and helpful."
            response = self.chat([{"role": "user", "content": prompt}])
            
            # Extract CLEAN, CONSISTENT sources - deduplicate by product NAME
            sources = []
            seen_products = set()  # Track by normalized product name
            for doc in docs_for_sources:
                # Start with metadata (already clean)
                source_dict = {}
                if hasattr(doc, 'metadata') and doc.metadata:
                    source_dict = doc.metadata.copy()
                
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
                if source_dict.get('url'):
                    clean_source['url'] = source_dict['url']
                if source_dict.get('image'):
                    # Convert HTTP to HTTPS for images
                    image_url = source_dict['image']
                    if image_url.startswith('http://'):
                        image_url = image_url.replace('http://', 'https://', 1)
                    clean_source['image'] = image_url
                
                # If missing product name, extract from content
                if not clean_source.get('product'):
                    content_lines = doc.page_content.split('\n')
                    for line in content_lines[:3]:
                        if line.startswith('Product:'):
                            clean_source['product'] = line.replace('Product:', '').strip()
                            break
                
                # Deduplicate by normalized product name
                product_name = clean_source.get('product', '').lower().strip()
                if product_name and product_name in seen_products:
                    continue
                
                if clean_source.get('product'):
                    sources.append(clean_source)
                    seen_products.add(product_name)
            
            return {
                "answer": response,
                "sources": sources
            }
        except Exception as e:
            print(f"Error in answer_question: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": f"I apologize, I encountered an error: {str(e)}",
                "sources": []
            }


class PineconeAgent:
    """Agent that uses Pinecone cloud vector storage instead of local ChromaDB."""
    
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
    
    def chat(self, messages: list, **kwargs) -> str:
        """Chat with LLM."""
        try:
            if self.ai_model == "gemini":
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                model = genai.GenerativeModel('gemini-1.5-flash')
                prompt = "\n".join([f"{m['role']}: {m['content']}" for m in messages])
                response = model.generate_content(prompt)
                return response.text
            else:
                from openai import OpenAI
                client = OpenAI(api_key=self.api_key)
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=messages,
                    **kwargs
                )
                return response.choices[0].message.content
        except Exception as e:
            return f"Error: {str(e)}"
    
    def _filter_relevant_products(self, docs: List[Dict[str, Any]], query: str, score_threshold: float = 0.3) -> List[Dict[str, Any]]:
        """
        Filter products by relevance using 3-tier strategy:
        1. Exact match (keyword in product name) - highest priority
        2. Fuzzy match (partial keyword match) - medium priority  
        3. Semantic match (above score threshold) - lowest priority
        
        Returns only truly relevant products.
        """
        import re
        
        query_lower = query.lower()
        stop_words = {'you', 'have', 'the', 'and', 'for', 'with', 'this', 'that', 'what', 'how', 'can', 'are', 'any', 'your',
                      'show', 'products', 'product', 'items', 'item', 'all', 'list', 'give', 'tell', 'want', 'need', 'looking',
                      'see', 'display', 'available', 'got', 'sell', 'selling', 'offer', 'buy', 'get', 'some', 'please', 'could'}
        keywords = [w for w in re.findall(r'\b\w+\b', query_lower) 
                   if len(w) > 2 and w not in stop_words]
        
        print(f"[Filter] Query keywords: {keywords}")
        
        # If no meaningful keywords, return top results by score (browsing mode)
        if not keywords:
            print(f"[Filter] No specific keywords - returning top {min(5, len(docs))} products by score")
            return sorted(docs, key=lambda x: x.get('score', 0), reverse=True)[:5]
        
        exact_matches = []
        fuzzy_matches = []
        semantic_matches = []
        
        for doc in docs:
            score = doc.get('score', 0)
            name = doc.get('metadata', {}).get('name', '').lower()
            content = doc.get('page_content', '').lower()
            
            # Count how many keywords match in product name and content
            name_matches = sum(1 for kw in keywords if kw in name)
            content_matches = sum(1 for kw in keywords if kw in content)
            
            # Calculate match percentages
            name_pct = (name_matches / len(keywords) * 100) if keywords else 0
            content_pct = (content_matches / len(keywords) * 100) if keywords else 0
            
            # Exact match: 85%+ keywords in product name
            # Fuzzy match: 50%+ keywords in content (but <85% in name)
            # Semantic: high similarity score only
            if name_pct >= 85:
                doc['match_type'] = 'exact'
                doc['match_pct'] = name_pct
                exact_matches.append(doc)
                print(f"[Filter] EXACT ({name_pct:.0f}%): {name[:50]}... (score={score:.3f})")
            elif content_pct >= 50 and score >= score_threshold:
                doc['match_type'] = 'fuzzy'
                doc['match_pct'] = content_pct
                fuzzy_matches.append(doc)
                print(f"[Filter] FUZZY ({content_pct:.0f}%): {name[:50]}... (score={score:.3f})")
            elif score >= score_threshold + 0.1:  # Higher threshold for semantic-only
                doc['match_type'] = 'semantic'
                semantic_matches.append(doc)
                print(f"[Filter] SEMANTIC: {name[:50]}... (score={score:.3f})")
            else:
                print(f"[Filter] REJECTED (name={name_pct:.0f}%, content={content_pct:.0f}%): {name[:50]}... (score={score:.3f})")
        
        # Prioritize: exact matches (ALL), then fuzzy + semantic (max 5 combined)
        result = exact_matches  # All exact matches
        
        # Add fuzzy and semantic up to 5 total (if no exact matches)
        if not exact_matches:
            result.extend(fuzzy_matches[:5])
            if len(result) < 5:
                result.extend(semantic_matches[:5 - len(result)])
        
        return result

    def answer_question(self, question: str, intent: str = "product_search", conversation_history: list = None) -> Dict[str, Any]:
        """Answer a question using Pinecone RAG."""
        try:
            print(f"\n[PineconeAgent] Query: '{question}' | Intent: {intent}")
            
            system_prompt = """You are a friendly, helpful customer service assistant. Your personality:
- Be warm and conversational (like talking to a friend, not a robot)
- Keep answers SHORT (2-3 sentences max)
- If something is unclear, ask a simple follow-up question
- Be empathetic and understanding"""

            messages = [{"role": "system", "content": system_prompt}]
            
            if conversation_history:
                for msg in conversation_history[-5:]:
                    messages.append({"role": msg["role"], "content": msg["content"]})
            
            if not self.enabled or not self.pinecone:
                print(f"[PineconeAgent] Pinecone not enabled, using direct chat")
                messages.append({"role": "user", "content": question})
                response = self.chat(messages)
                return {"answer": response, "sources": []}
            
            embeddings_model = self._get_embeddings_model()
            query_embedding = embeddings_model.embed_query(question)
            
            if intent == "general_question":
                docs = self.pinecone.search_company_info(self.client_id, query_embedding, top_k=3)
                if docs:
                    context = "\n\n".join([d['page_content'] for d in docs])
                    messages.append({"role": "user", "content": f"Company Info:\n{context}\n\nQuestion: {question}\n\nAnswer naturally in 2-3 sentences:"})
                    response = self.chat(messages)
                    return {"answer": response, "sources": []}
                
                messages.append({"role": "user", "content": question})
                response = self.chat(messages)
                return {"answer": response, "sources": []}
            
            docs = self.pinecone.search_products(self.client_id, query_embedding, top_k=10)
            print(f"[PineconeAgent] Found {len(docs)} raw products")
            
            # Filter by relevance score (threshold 0.3) and keyword matching
            filtered_docs = self._filter_relevant_products(docs, question)
            print(f"[PineconeAgent] After filtering: {len(filtered_docs)} relevant products")
            docs = filtered_docs
            
            if not docs:
                messages.append({"role": "user", "content": f"Customer asks: {question}\n\nNo matching products found. Politely let them know and ask if they'd like help finding something else."})
                response = self.chat(messages)
                return {"answer": response, "sources": []}
            
            context = "\n\n---\n\n".join([d['page_content'] for d in docs[:5]])
            
            messages.append({"role": "user", "content": f"""Available Products:
{context}

Customer asks: "{question}"

Based on the products above, give a helpful, conversational response in 2-3 sentences. Mention specific products by name if relevant."""})
            
            response = self.chat(messages)
            
            sources = []
            for doc in docs[:5]:
                meta = doc.get('metadata', {})
                source = {
                    'product': meta.get('name', ''),
                    'product_id': meta.get('product_id', ''),
                    'price': meta.get('price', ''),
                    'currency': meta.get('currency', 'USD'),
                }
                if meta.get('compare_at_price'):
                    source['compare_at_price'] = meta['compare_at_price']
                if meta.get('sku'):
                    source['sku'] = meta['sku']
                if meta.get('category'):
                    source['category'] = meta['category']
                if meta.get('vendor'):
                    source['vendor'] = meta['vendor']
                if meta.get('image'):
                    image_url = meta['image']
                    if image_url.startswith('http://'):
                        image_url = image_url.replace('http://', 'https://', 1)
                    source['image'] = image_url
                if meta.get('url'):
                    source['url'] = meta['url']
                if meta.get('availability'):
                    source['availability'] = meta['availability']
                if meta.get('on_sale') == 'true':
                    source['on_sale'] = True
                if source.get('product'):
                    sources.append(source)
            
            return {
                "answer": response,
                "sources": sources
            }
            
        except Exception as e:
            print(f"[PineconeAgent] Error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": "I apologize, but I encountered an error. Please try again.",
                "sources": []
            }
