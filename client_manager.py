"""
Client Manager
Manages client registry and information
Works with per-client database mode (data/clients/{client_id}/conversations.db)
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime


class ClientManager:
    """Manages client information and registry."""
    
    def __init__(self, registry_path: str = "data/clients.json"):
        """Initialize client manager.
        
        Per-Client Database Mode:
        - Each client gets separate database at data/clients/{client_id}/conversations.db
        - Registry file tracks client metadata (name, website, model, etc.)
        - Automatic creation: clients can be auto-created on first chat
        - Pre-registration: use manage_clients.py to register before use
        """
        self.registry_path = registry_path
        self.clients = self._load_registry()
    
    def _load_registry(self) -> Dict[str, Any]:
        """Load client registry from JSON file."""
        if os.path.exists(self.registry_path):
            try:
                with open(self.registry_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_registry(self) -> None:
        """Save client registry to file."""
        os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
        with open(self.registry_path, 'w') as f:
            json.dump(self.clients, f, indent=2)
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Get client information."""
        return self.clients.get(client_id)
    
    def add_client(
        self, 
        client_id: str, 
        name: str,
        website_url: str,
        whatsapp_number: str,
        ai_model: str = "openai",
        platform: str = None,
        platform_credentials: Dict[str, str] = None
    ) -> bool:
        """Add a new client to registry.
        
        Args:
            client_id: Unique client identifier (e.g., "walmart")
            name: Client business name
            website_url: Client's website
            whatsapp_number: Contact number
            ai_model: AI model to use ("openai" or "gemini")
            platform: Platform type ("shopify", "woocommerce", "meta", "custom", etc.)
            platform_credentials: Platform-specific credentials (dict)
                - Shopify: {"store_url": "...", "access_token": "..."}
                - WooCommerce: {"site_url": "...", "consumer_key": "...", "consumer_secret": "..."}
                - Meta: {"access_token": "...", "catalog_id": "..."}
                - Custom: {"excel_url": "..."} or empty for auto-discovery
        
        Returns:
            True if successful, False otherwise
        
        Side Effect:
            Creates data/clients/{client_id}/conversations.db on first chat
        """
        try:
            client_info = {
                "client_id": client_id,
                "name": name,
                "website_url": website_url,
                "whatsapp_number": whatsapp_number,
                "ai_model": ai_model,
                "platform": platform,
                "platform_credentials": platform_credentials or {},
                "created_at": datetime.now().isoformat(),
                "last_crawled": None,
                "database_path": f"data/clients/{client_id}/conversations.db"
            }
            self.clients[client_id] = client_info
            self._save_registry()
            
            # Create client directory
            os.makedirs(f"data/clients/{client_id}", exist_ok=True)
            
            return True
        except Exception as e:
            print(f"Error adding client: {e}")
            return False
    
    def remove_client(self, client_id: str) -> bool:
        """Remove client from registry (doesn't delete database).
        
        Args:
            client_id: Client to remove
        
        Returns:
            True if successful, False if not found
        
        Note:
            Database file data/clients/{client_id}/conversations.db is NOT deleted
            to preserve conversation history. Delete manually if needed.
        """
        if client_id in self.clients:
            del self.clients[client_id]
            self._save_registry()
            return True
        return False
    
    def list_clients(self) -> List[Dict]:
        """List all clients with full information."""
        return list(self.clients.values())
    
    def client_exists(self, client_id: str) -> bool:
        """Check if client is registered."""
        return client_id in self.clients
    
    def update_last_crawled(self, client_id: str, timestamp: str = None) -> bool:
        """Update last crawled timestamp for a client."""
        if client_id not in self.clients:
            return False
        
        self.clients[client_id]["last_crawled"] = timestamp or datetime.now().isoformat()
        self._save_registry()
        return True
    
    def get_database_path(self, client_id: str) -> str:
        """Get database path for a client.
        
        Returns:
            Per-client database path: data/clients/{client_id}/conversations.db
        """
        return f"data/clients/{client_id}/conversations.db"
    
    def get_all_client_ids(self) -> List[str]:
        """Get list of all registered client IDs."""
        return list(self.clients.keys())
