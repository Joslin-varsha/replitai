"""
WhatsApp AI Chatbot API - Simple & Easy
Just send: client_id, user_id, message → Get response
No configuration needed!
"""

from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
from dotenv import load_dotenv

from chat_controller import ChatController

load_dotenv()

app = FastAPI(title="WhatsApp AI Chatbot", version="3.0.0")
chat_controller = ChatController()


class ChatRequest(BaseModel):
    """Simple chat request."""
    client_id: str        # Your store/business ID (e.g., "myshop")
    user_id: str          # WhatsApp/customer ID (e.g., "+1234567890")
    message: str          # Customer message


class ChatResponse(BaseModel):
    """Chat response."""
    success: bool
    answer: str
    sources: List[Dict] = []
    error: Optional[str] = None


@app.get("/")
async def root():
    """API status - that's it!"""
    return {
        "name": "WhatsApp AI Chatbot",
        "version": "3.0.0",
        "status": "running",
        "how_to_use": "POST /chat with {client_id, user_id, message}"
    }


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Main Chat API - One endpoint that handles everything!
    
    Just send:
    - client_id: Your business/store ID
    - user_id: Customer/WhatsApp ID  
    - message: Customer message
    
    Get back:
    - AI response with conversation memory
    - Product search results (if asked about products)
    - Order status (if asked about orders)
    
    Example:
    {
      "client_id": "myshop",
      "user_id": "+1234567890",
      "message": "Do you have Batman shirts?"
    }
    
    No setup needed! Just start chatting!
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


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
