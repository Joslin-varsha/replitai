"""
AI Agent
LLM interface for OpenAI and Gemini with RAG support
"""

import os
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

load_dotenv()


class OpenAIAgent:
    """OpenAI agent wrapper with RAG support."""
    
    def __init__(self, api_key: Optional[str] = None, persist_directory: Optional[str] = None):
        """Initialize OpenAI agent."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = "gpt-3.5-turbo"
        self.persist_directory = persist_directory
        self.vector_store = None
        
        # Load vector store if path provided
        if persist_directory and os.path.exists(persist_directory):
            try:
                from langchain_community.vectorstores import Chroma
                self.vector_store = Chroma(
                    persist_directory=persist_directory,
                    embedding_function=self._get_embeddings(),
                    collection_name="products"
                )
                print(f"[OPENAI] Loaded vector store from {persist_directory} (collection: products)")
            except Exception as e:
                print(f"Warning: Could not load vector store: {e}")
    
    def _get_embeddings(self):
        """Get embeddings model."""
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(api_key=self.api_key)
    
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
    
    def answer_question(self, question: str) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval."""
        try:
            print(f"\n[OPENAI_RAG] Starting answer_question: '{question}'")
            print(f"[OPENAI_RAG] Vector store exists: {self.vector_store is not None}")
            
            if self.vector_store is None:
                print(f"[OPENAI_RAG] ⚠️ No vector store - falling back to direct chat")
                # Fallback to direct chat
                response = self.chat([
                    {"role": "system", "content": "You are a helpful customer service assistant."},
                    {"role": "user", "content": question}
                ])
                return {
                    "answer": response,
                    "sources": []
                }
            
            # Smart product retrieval: Get up to 10 candidates for better filtering
            try:
                print(f"[OPENAI_RAG] Attempting MMR search...")
                # Retrieve more candidates for better filtering
                docs = self.vector_store.max_marginal_relevance_search(question, k=10, fetch_k=20)
                print(f"[OPENAI_RAG] ✓ MMR search returned {len(docs)} documents")
            except Exception as e:
                print(f"[OPENAI_RAG] MMR search failed: {e}, falling back to similarity search")
                # Fallback to standard similarity search
                docs = self.vector_store.similarity_search(question, k=10)
                print(f"[OPENAI_RAG] ✓ Similarity search returned {len(docs)} documents")
            
            # Smart filtering:
            # 1. Check if we have exact matches (same product appearing multiple times)
            # 2. Exact match → return ALL exact matches
            # 3. No exact match → return ALL related products
            
            # Extract product IDs to detect exact matches
            product_ids = {}
            for i, doc in enumerate(docs):
                prod_id = doc.metadata.get('product_id', '')
                if prod_id:
                    if prod_id not in product_ids:
                        product_ids[prod_id] = []
                    product_ids[prod_id].append(i)
            
            # Check if we have exact matches (same product_id multiple times)
            exact_product_ids = [pid for pid, indices in product_ids.items() if len(indices) > 1]
            
            if exact_product_ids:
                # Exact match found - return ALL exact matches
                print(f"[OPENAI_RAG] ✓ Found exact matches for product IDs: {exact_product_ids}")
                exact_doc_indices = []
                for pid in exact_product_ids:
                    exact_doc_indices.extend(product_ids[pid])
                docs_for_sources = [docs[i] for i in sorted(set(exact_doc_indices))]
                print(f"[OPENAI_RAG] Returning {len(docs_for_sources)} exact match documents")
            else:
                # No exact match - return ALL retrieved products for user to pick
                docs_for_sources = docs
                print(f"[OPENAI_RAG] No exact matches - returning all {len(docs_for_sources)} related products")
            
            # Use top 2-3 for context to LLM (most relevant, regardless of match type)
            docs_for_context = docs[:3]
            print(f"[OPENAI_RAG] Using top {len(docs_for_context)} documents for LLM context, {len(docs_for_sources)} for sources")
            
            # Debug: Print metadata from retrieved docs
            for i, doc in enumerate(docs):
                print(f"[OPENAI_RAG]   Doc {i}: metadata={doc.metadata}")
            
            # Build context from most relevant docs (for LLM reasoning)
            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Generate SHORT, FRIENDLY answer (like human texting)
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a friendly customer service assistant. Answer in 1-2 sentences max, natural and conversational. Keep it short and simple like texting. Don't list specifications or details."
                },
                {
                    "role": "user",
                    "content": f"Products:\n{context}\n\nCustomer: {question}\n\nReply in 1-2 sentences, friendly and short."
                }
            ])
            
            # Extract CLEAN, CONSISTENT sources (same format across all platforms)
            # Return only best 1-5 products based on relevance
            sources = []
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
                    clean_source['image'] = source_dict['image']
                
                # If missing product name, extract from content
                if not clean_source.get('product'):
                    content_lines = doc.page_content.split('\n')
                    for line in content_lines[:3]:
                        if line.startswith('Product:'):
                            clean_source['product'] = line.replace('Product:', '').strip()
                            print(f"[OPENAI_RAG]     Extracted product from content: {clean_source['product']}")
                            break
                
                if clean_source.get('product'):
                    print(f"[OPENAI_RAG]     ✓ Adding source: {clean_source['product']}")
                    sources.append(clean_source)
                else:
                    print(f"[OPENAI_RAG]     ❌ No product found, skipping this source")
            
            print(f"[OPENAI_RAG] ✓ Final sources extracted: {len(sources)}")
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
        
        # Load vector store if path provided
        if persist_directory and os.path.exists(persist_directory):
            try:
                from langchain_community.vectorstores import Chroma
                from langchain_google_genai import GoogleGenerativeAIEmbeddings
                self.vector_store = Chroma(
                    persist_directory=persist_directory,
                    embedding_function=GoogleGenerativeAIEmbeddings(
                        model="models/embedding-001",
                        google_api_key=self.api_key
                    ),
                    collection_name="products"
                )
                print(f"[GEMINI] Loaded vector store from {persist_directory} (collection: products)")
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
    
    def answer_question(self, question: str) -> Dict[str, Any]:
        """Answer a question using RAG with improved retrieval."""
        try:
            if self.vector_store is None:
                # Fallback to direct chat
                response = self.chat([
                    {"role": "system", "content": "You are a helpful customer service assistant."},
                    {"role": "user", "content": question}
                ])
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
            # 1. Check if we have exact matches (same product appearing multiple times)
            # 2. Exact match → return ALL exact matches
            # 3. No exact match → return ALL related products
            
            # Extract product IDs to detect exact matches
            product_ids = {}
            for i, doc in enumerate(docs):
                prod_id = doc.metadata.get('product_id', '')
                if prod_id:
                    if prod_id not in product_ids:
                        product_ids[prod_id] = []
                    product_ids[prod_id].append(i)
            
            # Check if we have exact matches (same product_id multiple times)
            exact_product_ids = [pid for pid, indices in product_ids.items() if len(indices) > 1]
            
            if exact_product_ids:
                # Exact match found - return ALL exact matches
                exact_doc_indices = []
                for pid in exact_product_ids:
                    exact_doc_indices.extend(product_ids[pid])
                docs_for_sources = [docs[i] for i in sorted(set(exact_doc_indices))]
            else:
                # No exact match - return ALL retrieved products for user to pick
                docs_for_sources = docs
            
            # Use top 2-3 for context to LLM (most relevant, regardless of match type)
            docs_for_context = docs[:3]
            
            # Build context from most relevant docs
            context = "\n\n".join([doc.page_content for doc in docs_for_context])
            
            # Generate SHORT, FRIENDLY answer (like human texting)
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a friendly customer service assistant. Answer in 1-2 sentences max, natural and conversational. Keep it short and simple like texting. Don't list specifications or details."
                },
                {
                    "role": "user",
                    "content": f"Products:\n{context}\n\nCustomer: {question}\n\nReply in 1-2 sentences, friendly and short."
                }
            ])
            
            # Extract CLEAN, CONSISTENT sources - return top 1-5 products
            sources = []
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
                    clean_source['image'] = source_dict['image']
                
                # If missing product name, extract from content
                if not clean_source.get('product'):
                    content_lines = doc.page_content.split('\n')
                    for line in content_lines[:3]:
                        if line.startswith('Product:'):
                            clean_source['product'] = line.replace('Product:', '').strip()
                            break
                
                if clean_source.get('product'):
                    sources.append(clean_source)
            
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
