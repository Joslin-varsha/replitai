"""
AI Agent Module
Handles AI-powered responses using OpenAI or Gemini with RAG.
"""

from typing import Optional, Dict, Any
from langchain_community.vectorstores import Chroma
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
import os


class AIAgent:
    """AI agent that answers questions based on website content."""
    
    def __init__(
        self,
        llm,
        embeddings,
        vectorstore: Optional[Chroma] = None,
        persist_directory: str = "./data/chroma_db"
    ):
        """
        Initialize the AI agent.
        
        Args:
            llm: Language model (OpenAI or Gemini)
            embeddings: Embedding model
            vectorstore: Optional existing vector store
            persist_directory: Directory where vector store is persisted
        """
        self.llm = llm
        self.embeddings = embeddings
        self.persist_directory = persist_directory
        
        if vectorstore:
            self.vectorstore = vectorstore
        else:
            self.vectorstore = self._load_vectorstore()
        
        self.qa_chain = self._create_qa_chain()
    
    def _load_vectorstore(self) -> Optional[Chroma]:
        """Load existing vector store if available."""
        if os.path.exists(self.persist_directory):
            try:
                vectorstore = Chroma(
                    persist_directory=self.persist_directory,
                    embedding_function=self.embeddings
                )
                print(f"Loaded existing vector store from {self.persist_directory}")
                return vectorstore
            except Exception as e:
                print(f"Error loading vector store: {e}")
                return None
        return None
    
    def _create_qa_chain(self):
        """Create the QA chain with retrieval."""
        if not self.vectorstore:
            print("No vector store available. Please train the agent first.")
            return None
        
        template = """You are a helpful customer service assistant for this business. 
Use the following pieces of context from the business website to answer the customer's question. 
If you don't know the answer based on the context, say so politely and offer to help in another way.
Always be professional, friendly, and helpful.

Context from website:
{context}

Customer Question: {question}

Helpful Answer:"""
        
        prompt = PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
        
        retriever = self.vectorstore.as_retriever(search_kwargs={"k": 4})
        
        def format_docs(docs):
            return "\n\n".join(doc.page_content for doc in docs)
        
        qa_chain = (
            {"context": retriever | format_docs, "question": RunnablePassthrough()}
            | prompt
            | self.llm
            | StrOutputParser()
        )
        
        return (qa_chain, retriever)
    
    def answer_question(self, question: str) -> Dict[str, Any]:
        """
        Answer a customer question using RAG.
        
        Args:
            question: Customer's question
            
        Returns:
            Dictionary with answer and source documents
        """
        if not self.qa_chain:
            return {
                "answer": "I apologize, but I'm not ready to answer questions yet. Please contact support.",
                "sources": []
            }
        
        try:
            chain, retriever = self.qa_chain
            
            answer = chain.invoke(question)
            
            # Use invoke instead of get_relevant_documents (new LangChain API)
            docs = retriever.invoke(question)
            sources = []
            for doc in docs:
                sources.append({
                    "url": doc.metadata.get("url", ""),
                    "title": doc.metadata.get("title", "")
                })
            
            return {
                "answer": answer,
                "sources": sources
            }
            
        except Exception as e:
            print(f"Error answering question: {e}")
            import traceback
            traceback.print_exc()
            return {
                "answer": "I apologize, but I encountered an error. Please try again or contact support.",
                "sources": []
            }
    
    def update_vectorstore(self, new_vectorstore: Chroma):
        """Update the vector store and recreate the QA chain."""
        self.vectorstore = new_vectorstore
        self.qa_chain = self._create_qa_chain()
        print("Vector store and QA chain updated")


class OpenAIAgent(AIAgent):
    """AI Agent using OpenAI."""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini", persist_directory: str = "./data/chroma_db"):
        """Initialize OpenAI agent."""
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        
        llm = ChatOpenAI(
            api_key=api_key,
            model=model,
            temperature=0.7
        )
        
        embeddings = OpenAIEmbeddings(api_key=api_key)
        
        super().__init__(llm, embeddings, persist_directory=persist_directory)


class GeminiAgent(AIAgent):
    """AI Agent using Google Gemini."""
    
    def __init__(self, api_key: str, model: str = "gemini-1.5-flash", persist_directory: str = "./data/chroma_db"):
        """Initialize Gemini agent."""
        from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
        
        llm = ChatGoogleGenerativeAI(
            google_api_key=api_key,
            model=model,
            temperature=0.7
        )
        
        embeddings = GoogleGenerativeAIEmbeddings(
            google_api_key=api_key,
            model="models/embedding-001"
        )
        
        super().__init__(llm, embeddings, persist_directory=persist_directory)
