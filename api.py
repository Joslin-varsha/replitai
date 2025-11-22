"""
WhatsApp AI Chatbot API - SaaS Ready
Multi-tenant system with complete data isolation
Just send: client_id, user_id, message → Get response
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
import os
from dotenv import load_dotenv

from chat_controller import ChatController

load_dotenv()

app = FastAPI(title="WhatsApp AI Chatbot", version="3.0.0")
chat_controller = ChatController()


class ChatRequest(BaseModel):
    """SaaS Chat Request - Requires both client_id and user_id for data isolation."""
    client_id: str = Field(..., description="Your store/business ID (e.g., 'myshop')", min_length=1)
    user_id: str = Field(..., description="Customer/WhatsApp ID (e.g., '+1234567890')", min_length=1)
    message: str = Field(..., description="Customer message", min_length=1)
    
    @validator('client_id', 'user_id', 'message')
    def no_empty_strings(cls, v):
        if not v or not v.strip():
            raise ValueError('Cannot be empty')
        return v.strip()


class ChatResponse(BaseModel):
    """Chat response with metadata."""
    success: bool
    answer: str
    sources: List[Dict] = []
    error: Optional[str] = None


@app.get("/")
async def root():
    """API status - SaaS Ready."""
    return {
        "name": "WhatsApp AI Chatbot (SaaS)",
        "version": "3.0.0",
        "status": "running",
        "how_to_use": "POST /chat with {client_id, user_id, message}",
        "data_isolation": "multi-tenant with complete client/user isolation"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Main Chat API - SaaS Ready!
    
    Complete data isolation: Every client_id + user_id pair has separate data.
    
    Parameters:
    - client_id: Your business/store ID (e.g., "myshop", "walmart")
    - user_id: Customer/WhatsApp ID (e.g., "+1234567890")
    - message: Customer message
    
    Response:
    - AI response with conversation memory
    - Product search results (if trained)
    - Order information (if available)
    
    Data Isolation:
    - Each (client_id, user_id) pair has SEPARATE conversations
    - Conversation history is NEVER mixed between clients
    - Each client has SEPARATE product database
    - Same user_id can have different conversations in different clients
    
    Example (Client A - myshop):
    {
      "client_id": "myshop",
      "user_id": "+1234567890",
      "message": "Do you have Batman shirts?"
    }
    
    Example (Client B - walmart, same user):
    {
      "client_id": "walmart",
      "user_id": "+1234567890",
      "message": "Do you have Batman shirts?"
    }
    → Different response! Different conversation history!
    → Different products searched!
    """
    try:
        # Validate client_id and user_id (SaaS security)
        if not request.client_id or not request.user_id:
            return ChatResponse(
                success=False,
                answer="Error: Both client_id and user_id are required",
                error="Missing required identifiers"
            )
        
        # Process chat with complete isolation
        result = chat_controller.chat(
            client_id=request.client_id,
            user_id=request.user_id,
            message=request.message
        )
        
        if result.get("success"):
            return ChatResponse(
                success=True,
                answer=result["answer"],
                sources=result.get("sources", [])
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
            answer="I'm sorry, I encountered an error. Please try again.",
            error=str(e)
        )


@app.delete("/chat/{client_id}/{user_id}")
async def clear_chat(client_id: str, user_id: str):
    """
    Clear conversation history for a specific user.
    
    SaaS: This ONLY deletes data for this (client_id, user_id) pair.
    Other users are NOT affected.
    """
    if not client_id or not user_id:
        return {
            "success": False,
            "error": "Both client_id and user_id required"
        }
    
    try:
        chat_controller.clear_conversation(client_id, user_id)
        return {
            "success": True,
            "message": f"Conversation history cleared for {client_id}/{user_id}"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
