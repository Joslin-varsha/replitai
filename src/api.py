"""
Simplified API - Returns JSON responses for AI queries
No WhatsApp integration - just clean API endpoints
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import os
import sys
from dotenv import load_dotenv

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from client_manager import ClientManager
from ai_agent import OpenAIAgent, GeminiAgent

load_dotenv()

app = FastAPI(title="AI Query API", version="2.0.0")

client_manager = ClientManager()
ai_agents = {}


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


@app.get("/")
async def root():
    """API status."""
    return {
        "name": "AI Query API",
        "version": "2.0.0",
        "status": "running",
        "clients": len(client_manager.list_clients())
    }


@app.post("/query", response_model=QueryResponse)
async def query_ai(request: QueryRequest) -> QueryResponse:
    """
    Query AI agent for a specific client.
    
    Request JSON:
    {
        "client_id": "client1",
        "question": "What products do you offer?"
    }
    
    Response JSON:
    {
        "success": true,
        "client_id": "client1",
        "question": "What products do you offer?",
        "answer": "We offer...",
        "sources": [{"url": "...", "title": "..."}]
    }
    """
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


def _load_agent_for_client(client_id: str, client_info: dict):
    """Load AI agent for a specific client."""
    try:
        ai_model = client_info.get("ai_model", "openai")
        vector_store_path = client_info.get("vector_store_path")
        
        # Check if ChromaDB data exists
        chroma_db_file = os.path.join(vector_store_path, "chroma.sqlite3")
        if not os.path.exists(chroma_db_file):
            print(f"Vector store not found for {client_id} at {vector_store_path}")
            print(f"Looking for: {chroma_db_file}")
            return None
        
        if ai_model == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("OPENAI_API_KEY not found")
                return None
            agent = OpenAIAgent(api_key=api_key, persist_directory=vector_store_path)
            
            # Verify the agent loaded successfully
            if not agent.vectorstore:
                print(f"Failed to load vector store for {client_id}")
                return None
            return agent
        
        elif ai_model == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print("GEMINI_API_KEY not found")
                return None
            agent = GeminiAgent(api_key=api_key, persist_directory=vector_store_path)
            
            # Verify the agent loaded successfully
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
