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
    
    Optional Headers:
        X-Client-Name: Business name
        X-AI-Model: "openai" (default) or "gemini"
        X-Platform: "meta" (default), "shopify", or "woocommerce"
    
    Platform Credentials (passed as headers):
        Shopify:
            X-Store-URL: https://mystore.myshopify.com
            X-Access-Token: shppa_xxxxx
        
        WooCommerce:
            X-Store-URL: https://mystore.com
            X-Consumer-Key: ck_xxxxx
            X-Consumer-Secret: cs_xxxxx
        
        Meta:
            X-Access-Token: access_token
            X-Catalog-ID: catalog_id
    
    Returns:
        Dict with client information
    """
    client_id = request.headers.get("X-Client-ID", "").strip()
    platform = request.headers.get("X-Platform", "meta").lower()
    
    # Build platform credentials from headers
    platform_credentials = {}
    
    if platform == "shopify":
        store_url = request.headers.get("X-Store-URL", "").strip()
        access_token = request.headers.get("X-Access-Token", "").strip()
        if store_url:
            platform_credentials["store_url"] = store_url
        if access_token:
            platform_credentials["access_token"] = access_token
            
    elif platform == "woocommerce":
        store_url = request.headers.get("X-Store-URL", "").strip()
        consumer_key = request.headers.get("X-Consumer-Key", "").strip()
        consumer_secret = request.headers.get("X-Consumer-Secret", "").strip()
        if store_url:
            platform_credentials["store_url"] = store_url
        if consumer_key:
            platform_credentials["consumer_key"] = consumer_key
        if consumer_secret:
            platform_credentials["consumer_secret"] = consumer_secret
            
    elif platform == "meta":
        access_token = request.headers.get("X-Access-Token", "").strip()
        catalog_id = request.headers.get("X-Catalog-ID", "").strip()
        if access_token:
            platform_credentials["access_token"] = access_token
        if catalog_id:
            platform_credentials["catalog_id"] = catalog_id
    
    return {
        "client_id": client_id,
        "name": request.headers.get("X-Client-Name", client_id),
        "ai_model": request.headers.get("X-AI-Model", "openai").lower(),
        "platform": platform,
        "platform_credentials": platform_credentials if platform_credentials else None,
        "database_path": f"data/clients/{client_id}/conversations.db" if client_id else None,
        "website_url": request.headers.get("X-Website-URL", "").strip()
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
    Client manager that loads client info from data/clients.json.
    """
    
    def __init__(self, registry_path: str = "data/clients.json"):
        """Initialize and load client registry."""
        self.registry_path = registry_path
        self.clients = self._load_registry()
        print(f"✅ ClientManager initialized (loaded {len(self.clients)} clients)")
    
    def _load_registry(self) -> Dict:
        """Load client registry from JSON."""
        import json
        if os.path.exists(self.registry_path):
            try:
                with open(self.registry_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Return full client information from registry."""
        return self.clients.get(client_id)
    
    def client_exists(self, client_id: str) -> bool:
        """Check if client exists in registry."""
        return client_id in self.clients
    
    def get_database_path(self, client_id: str) -> str:
        """Get database path for a client."""
        return f"data/clients/{client_id}/conversations.db"
    
    def get_all_client_ids(self) -> list:
        """Return empty list - clients managed externally."""
        return []
    
    def list_clients(self) -> list:
        """Return empty list - clients managed externally."""
        return []
