"""
AI Query API - Agentic AI with Memory & Function Calling
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
from dotenv import load_dotenv

from client_manager import ClientManager
from ai_agent import OpenAIAgent, GeminiAgent
from chat_controller import ChatController

load_dotenv()

app = FastAPI(title="AI Query API", version="3.0.0")

client_manager = ClientManager()
ai_agents = {}
chat_controller = ChatController()


class QueryRequest(BaseModel):
    """Request model for AI queries."""
    client_id: str
    question: str


class QueryResponse(BaseModel):
    """Response model with AI answer."""
    success: bool
    client_id: str
    question: str
    answer: str
    sources: list
    error: Optional[str] = None


class ChatRequest(BaseModel):
    """Request model for chat with memory."""
    client_id: str
    user_id: str
    message: str


class ChatResponse(BaseModel):
    """Response model for chat."""
    success: bool
    answer: str
    tools_used: List[Dict] = []
    sources: List[Dict] = []
    conversation_id: Optional[int] = None
    error: Optional[str] = None


@app.get("/")
async def root():
    """API status."""
    return {
        "name": "AI Query API - Agentic",
        "version": "3.0.0",
        "status": "running",
        "features": ["conversation_memory", "function_calling", "ecommerce_tools"],
        "clients": len(client_manager.list_clients())
    }


@app.post("/query", response_model=QueryResponse)
async def query_ai(request: QueryRequest) -> QueryResponse:
    """Query AI agent for a specific client."""
    try:
        client_info = client_manager.get_client(request.client_id)
        
        if not client_info:
            return QueryResponse(
                success=False,
                client_id=request.client_id,
                question=request.question,
                answer="",
                sources=[],
                error=f"Client '{request.client_id}' not found"
            )
        
        if request.client_id not in ai_agents:
            ai_agents[request.client_id] = _load_agent_for_client(request.client_id, client_info)
        
        agent = ai_agents[request.client_id]
        
        if not agent:
            return QueryResponse(
                success=False,
                client_id=request.client_id,
                question=request.question,
                answer="",
                sources=[],
                error="AI agent not trained. Run: python train_client.py " + request.client_id
            )
        
        result = agent.answer_question(request.question)
        
        return QueryResponse(
            success=True,
            client_id=request.client_id,
            question=request.question,
            answer=result["answer"],
            sources=result["sources"]
        )
        
    except Exception as e:
        return QueryResponse(
            success=False,
            client_id=request.client_id,
            question=request.question,
            answer="",
            sources=[],
            error=str(e)
        )


@app.get("/clients")
async def list_clients():
    """List all clients."""
    return {
        "success": True,
        "clients": client_manager.list_clients()
    }


@app.get("/client/{client_id}")
async def get_client(client_id: str):
    """Get specific client info."""
    client_info = client_manager.get_client(client_id)
    
    if not client_info:
        raise HTTPException(status_code=404, detail="Client not found")
    
    return {
        "success": True,
        "client": client_info
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Conversational endpoint with memory and function calling.
    
    This is the main agentic AI endpoint that:
    - Remembers conversation history
    - Can call e-commerce tools (order tracking, product search)
    - Provides contextual responses
    
    Example:
    {
        "client_id": "demo",
        "user_id": "+1234567890",
        "message": "What's the status of my order #12345?"
    }
    """
    try:
        result = chat_controller.chat(
            client_id=request.client_id,
            user_id=request.user_id,
            message=request.message
        )
        
        if result.get("success"):
            return ChatResponse(
                success=True,
                answer=result["answer"],
                tools_used=result.get("tools_used", []),
                sources=result.get("sources", []),
                conversation_id=result.get("conversation_id")
            )
        else:
            return ChatResponse(
                success=False,
                answer=result.get("answer", "Error processing request"),
                error=result.get("error")
            )
    
    except Exception as e:
        return ChatResponse(
            success=False,
            answer="I apologize, but I encountered an error processing your message.",
            error=str(e)
        )


@app.delete("/chat/{client_id}/{user_id}")
async def clear_chat(client_id: str, user_id: str):
    """Clear conversation history for a user."""
    try:
        chat_controller.clear_conversation(client_id, user_id)
        return {
            "success": True,
            "message": "Conversation history cleared"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def _load_agent_for_client(client_id: str, client_info: dict):
    """Load AI agent for a specific client."""
    try:
        ai_model = client_info.get("ai_model", "openai")
        vector_store_path = client_info.get("vector_store_path")
        
        if not vector_store_path:
            print(f"No vector store path for {client_id}")
            return None
        
        # Check if ChromaDB data exists
        chroma_db_file = os.path.join(vector_store_path, "chroma.sqlite3")
        if not os.path.exists(chroma_db_file):
            print(f"Vector store not found: {chroma_db_file}")
            return None
        
        if ai_model == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("OPENAI_API_KEY not found in environment")
                return None
            agent = OpenAIAgent(api_key=api_key, persist_directory=vector_store_path)
            
            if not agent.vectorstore:
                print(f"Failed to load vector store for {client_id}")
                return None
            return agent
        
        elif ai_model == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print("GEMINI_API_KEY not found in environment")
                return None
            agent = GeminiAgent(api_key=api_key, persist_directory=vector_store_path)
            
            if not agent.vectorstore:
                print(f"Failed to load vector store for {client_id}")
                return None
            return agent
        
        else:
            print(f"Unknown AI model: {ai_model}")
            return None
            
    except Exception as e:
        print(f"Error loading agent: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
