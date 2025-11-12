"""
Main Application
FastAPI server for WhatsApp chatbot automation.
"""

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Optional
import os
from dotenv import load_dotenv

from whatsapp_handler import WhatsAppHandler
from client_manager import ClientManager
from ai_agent import OpenAIAgent, GeminiAgent

load_dotenv()

app = FastAPI(title="WhatsApp AI Chatbot", version="1.0.0")

whatsapp = WhatsAppHandler()
client_manager = ClientManager()

ai_agents = {}


class MessageResponse(BaseModel):
    """Response model for message endpoints."""
    success: bool
    message: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "WhatsApp AI Chatbot",
        "version": "1.0.0",
        "status": "running",
        "clients": len(client_manager.list_clients())
    }


@app.get("/webhook")
async def verify_webhook(
    request: Request,
    hub_mode: Optional[str] = None,
    hub_verify_token: Optional[str] = None,
    hub_challenge: Optional[str] = None
):
    """Verify WhatsApp webhook."""
    mode = hub_mode or request.query_params.get("hub.mode")
    token = hub_verify_token or request.query_params.get("hub.verify_token")
    challenge = hub_challenge or request.query_params.get("hub.challenge")
    
    result = whatsapp.verify_webhook(mode, token, challenge)
    
    if result:
        return PlainTextResponse(content=result)
    else:
        raise HTTPException(status_code=403, detail="Verification failed")


@app.post("/webhook")
async def handle_webhook(request: Request):
    """Handle incoming WhatsApp messages."""
    try:
        data = await request.json()
        
        message_data = whatsapp.parse_webhook_message(data)
        
        if not message_data:
            return {"status": "ok"}
        
        from_number = message_data.get("from")
        message_text = message_data.get("text")
        
        if not message_text:
            return {"status": "ok"}
        
        client_info = client_manager.get_client_by_whatsapp(from_number)
        
        if not client_info:
            response = "Sorry, I couldn't identify your account. Please contact support."
            whatsapp.send_message(from_number, response)
            return {"status": "ok"}
        
        client_id = client_info["client_id"]
        
        if client_id not in ai_agents:
            ai_agents[client_id] = _load_agent_for_client(client_info)
        
        agent = ai_agents[client_id]
        
        if not agent:
            response = "I'm not ready to help yet. Please contact support to set up your AI assistant."
            whatsapp.send_message(from_number, response)
            return {"status": "ok"}
        
        result = agent.answer_question(message_text)
        answer = result.get("answer", "I apologize, but I couldn't process your question.")
        
        whatsapp.send_message(from_number, answer)
        
        return {"status": "ok"}
        
    except Exception as e:
        print(f"Error handling webhook: {e}")
        return {"status": "error", "message": str(e)}


@app.get("/clients")
async def list_clients():
    """List all clients."""
    return {
        "clients": client_manager.list_clients()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "whatsapp_configured": bool(whatsapp.access_token and whatsapp.phone_number_id)
    }


def _load_agent_for_client(client_info: dict):
    """Load AI agent for a specific client."""
    try:
        ai_model = client_info.get("ai_model", "openai")
        vector_store_path = client_info.get("vector_store_path")
        
        if ai_model == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                print("OpenAI API key not found")
                return None
            return OpenAIAgent(api_key=api_key, persist_directory=vector_store_path)
        
        elif ai_model == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                print("Gemini API key not found")
                return None
            return GeminiAgent(api_key=api_key, persist_directory=vector_store_path)
        
        else:
            print(f"Unknown AI model: {ai_model}")
            return None
            
    except Exception as e:
        print(f"Error loading agent: {e}")
        return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
