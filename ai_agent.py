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
        """Answer a question using RAG (retrieves from vector store)."""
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
            
            # Query vector store
            docs = self.vector_store.similarity_search(question, k=3)
            
            # Build context from retrieved documents
            context = "\n\n".join([doc.page_content for doc in docs])
            
            # Generate answer with context
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a helpful customer service assistant. Answer based on the provided product information."
                },
                {
                    "role": "user",
                    "content": f"Product Information:\n{context}\n\nQuestion: {question}"
                }
            ])
            
            # Extract sources from documents
            sources = []
            for doc in docs:
                # Try to extract product name from metadata or content
                if hasattr(doc, 'metadata') and doc.metadata:
                    sources.append(doc.metadata.get('source', 'Product'))
                else:
                    # Extract first line as source
                    first_line = doc.page_content.split('\n')[0]
                    sources.append(first_line[:100])  # First 100 chars
            
            return {
                "answer": response,
                "sources": sources
            }
        except Exception as e:
            print(f"Error in answer_question: {e}")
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
        """Answer a question using RAG (retrieves from vector store)."""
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
            
            # Query vector store
            docs = self.vector_store.similarity_search(question, k=3)
            
            # Build context from retrieved documents
            context = "\n\n".join([doc.page_content for doc in docs])
            
            # Generate answer with context
            response = self.chat([
                {
                    "role": "system",
                    "content": "You are a helpful customer service assistant. Answer based on the provided product information."
                },
                {
                    "role": "user",
                    "content": f"Product Information:\n{context}\n\nQuestion: {question}"
                }
            ])
            
            # Extract sources from documents
            sources = []
            for doc in docs:
                if hasattr(doc, 'metadata') and doc.metadata:
                    sources.append(doc.metadata.get('source', 'Product'))
                else:
                    first_line = doc.page_content.split('\n')[0]
                    sources.append(first_line[:100])
            
            return {
                "answer": response,
                "sources": sources
            }
        except Exception as e:
            print(f"Error in answer_question: {e}")
            return {
                "answer": f"I apologize, I encountered an error: {str(e)}",
                "sources": []
            }
