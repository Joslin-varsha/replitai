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
                    embedding_function=self._get_embeddings()
                )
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
            if not self.vector_store:
                # Fallback to direct chat
                response = self.chat([
                    {"role": "system", "content": "You are a helpful customer service assistant."},
                    {"role": "user", "content": question}
                ])
                return {
                    "answer": response,
                    "sources": []
                }
            
            # Improved retrieval with multiple search strategies
            # First: Get more candidates and use MMR (Maximal Marginal Relevance) for diversity
            try:
                # Try MMR search for better relevance (fewer duplicates)
                docs = self.vector_store.max_marginal_relevance_search(question, k=5, fetch_k=10)
            except:
                # Fallback to standard similarity search
                docs = self.vector_store.similarity_search(question, k=5)
            
            # Filter to top 3 most relevant
            docs = docs[:3]
            
            # Build context from retrieved documents
            context = "\n\n".join([doc.page_content for doc in docs])
            
            # Generate answer with context
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a helpful customer service assistant. Answer based on the provided product information. Be accurate about product details."
                },
                {
                    "role": "user",
                    "content": f"Product Information:\n{context}\n\nCustomer Question: {question}\n\nProvide accurate product details from the information above."
                }
            ])
            
            # Extract sources from documents as dictionaries
            sources = []
            for doc in docs:
                # Extract product info from content and metadata
                source_dict = {}
                
                if hasattr(doc, 'metadata') and doc.metadata:
                    source_dict = doc.metadata.copy()
                
                # Parse product info from content
                content_lines = doc.page_content.split('\n')
                for line in content_lines[:8]:  # First 8 lines for more complete info
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip().lower()
                        value = value.strip()
                        if value and value != '-' and not value.startswith('<'):
                            source_dict[key] = value
                
                # Ensure we have at least a name/product field
                if not source_dict.get('name') and not source_dict.get('product'):
                    first_line = content_lines[0] if content_lines else 'Product'
                    source_dict['product'] = first_line[:100]
                
                if source_dict:
                    sources.append(source_dict)
            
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
                    )
                )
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
            if not self.vector_store:
                # Fallback to direct chat
                response = self.chat([
                    {"role": "system", "content": "You are a helpful customer service assistant."},
                    {"role": "user", "content": question}
                ])
                return {
                    "answer": response,
                    "sources": []
                }
            
            # Improved retrieval with better relevance
            try:
                docs = self.vector_store.max_marginal_relevance_search(question, k=5, fetch_k=10)
            except:
                docs = self.vector_store.similarity_search(question, k=5)
            
            docs = docs[:3]
            
            # Build context from retrieved documents
            context = "\n\n".join([doc.page_content for doc in docs])
            
            # Generate answer with context
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a helpful customer service assistant. Answer based on the provided product information. Be accurate about product details."
                },
                {
                    "role": "user",
                    "content": f"Product Information:\n{context}\n\nCustomer Question: {question}\n\nProvide accurate product details from the information above."
                }
            ])
            
            # Extract sources from documents as dictionaries
            sources = []
            for doc in docs:
                source_dict = {}
                
                if hasattr(doc, 'metadata') and doc.metadata:
                    source_dict = doc.metadata.copy()
                
                # Parse product info from content
                content_lines = doc.page_content.split('\n')
                for line in content_lines[:8]:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip().lower()
                        value = value.strip()
                        if value and value != '-' and not value.startswith('<'):
                            source_dict[key] = value
                
                # Ensure we have at least a product field
                if not source_dict.get('name') and not source_dict.get('product'):
                    first_line = content_lines[0] if content_lines else 'Product'
                    source_dict['product'] = first_line[:100]
                
                if source_dict:
                    sources.append(source_dict)
            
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
