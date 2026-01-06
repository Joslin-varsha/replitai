"""
Client Manager
Gets client info from API request headers.
No database required - all client details passed via headers.
"""

import os
from typing import Dict, Optional
from fastapi import Request


def get_client_from_headers(request: Request) -> Dict:
    """
    Extract client information from request headers.
    
    Required Headers:
        X-Client-ID: Unique client identifier
        X-Client-Name: Business name
    
    Optional Headers:
        X-AI-Model: "openai" (default) or "gemini"
        X-Platform: "meta" (default), "shopify", or "woocommerce"
    
    Returns:
        Dict with client information
    """
    client_id = request.headers.get("X-Client-ID", "").strip()
    
    return {
        "client_id": client_id,
        "name": request.headers.get("X-Client-Name", client_id),
        "ai_model": request.headers.get("X-AI-Model", "openai").lower(),
        "platform": request.headers.get("X-Platform", "meta").lower(),
        "database_path": f"data/clients/{client_id}/conversations.db" if client_id else None
    }


def validate_client_headers(request: Request) -> tuple[bool, str]:
    """
    Validate that required client headers are present and API key is valid.
    
    Required Headers:
        X-Client-ID: Unique client identifier
        X-API-Key: API key matching CHATBOT_API_KEY env var (if set)
    
    Returns:
        (is_valid, error_message)
    """
    api_key = os.getenv("CHATBOT_API_KEY")
    if api_key:
        provided_key = request.headers.get("X-API-Key", "").strip()
        if provided_key != api_key:
            return False, "Invalid or missing X-API-Key header"
    
    client_id = request.headers.get("X-Client-ID", "").strip()
    
    if not client_id:
        return False, "Missing required header: X-Client-ID"
    
    return True, ""


def get_database_path(client_id: str) -> str:
    """Get database path for a client's conversations."""
    return f"data/clients/{client_id}/conversations.db"


def ensure_client_directory(client_id: str) -> None:
    """Create client directory if it doesn't exist."""
    os.makedirs(f"data/clients/{client_id}", exist_ok=True)


class ClientManager:
    """
    Minimal client manager for header-based client info.
    Kept for backward compatibility with existing code.
    """
    
    def __init__(self, registry_path: str = None):
        """Initialize - no database needed."""
        print("✅ ClientManager initialized (header-based mode)")
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Return minimal client info for backward compatibility."""
        if not client_id:
            return None
        return {
            "client_id": client_id,
            "ai_model": "openai",
            "platform": "meta",
            "database_path": f"data/clients/{client_id}/conversations.db"
        }
    
    def client_exists(self, client_id: str) -> bool:
        """Always return True - validation done via headers."""
        return bool(client_id)
    
    def get_database_path(self, client_id: str) -> str:
        """Get database path for a client."""
        return f"data/clients/{client_id}/conversations.db"
    
    def get_all_client_ids(self) -> list:
        """Return empty list - clients managed externally."""
        return []
    
    def list_clients(self) -> list:
        """Return empty list - clients managed externally."""
        return []
