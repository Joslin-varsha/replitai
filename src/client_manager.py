"""
Client Manager Module
Manages multiple clients and their website data.
"""

import json
import os
from typing import Dict, Optional, List
from datetime import datetime


class ClientManager:
    """Manages client information and website data."""
    
    def __init__(self, clients_file: str = "./data/clients.json"):
        """
        Initialize the client manager.
        
        Args:
            clients_file: Path to the clients database file
        """
        # Get project root directory (parent of src/)
        if os.path.basename(os.getcwd()) == 'src':
            # Running from src/ folder
            self.project_root = os.path.dirname(os.getcwd())
        else:
            # Running from project root
            self.project_root = os.getcwd()
        
        # Make clients_file path absolute relative to project root
        if not os.path.isabs(clients_file):
            self.clients_file = os.path.join(self.project_root, clients_file)
        else:
            self.clients_file = clients_file
            
        self.clients = self._load_clients()
    
    def _load_clients(self) -> Dict:
        """Load clients from file."""
        if os.path.exists(self.clients_file):
            with open(self.clients_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_clients(self):
        """Save clients to file."""
        os.makedirs(os.path.dirname(self.clients_file), exist_ok=True)
        with open(self.clients_file, 'w') as f:
            json.dump(self.clients, f, indent=2)
    
    def add_client(
        self,
        client_id: str,
        name: str,
        website_url: str,
        whatsapp_number: str,
        ai_model: str = "openai"
    ) -> bool:
        """
        Add a new client.
        
        Args:
            client_id: Unique client identifier
            name: Client name
            website_url: Client's website URL
            whatsapp_number: Client's WhatsApp number
            ai_model: AI model to use (openai or gemini)
            
        Returns:
            True if successful
        """
        # Create absolute path for vector store
        vector_store_path = os.path.join(self.project_root, "data", "clients", client_id, "chroma_db")
        
        self.clients[client_id] = {
            "name": name,
            "website_url": website_url,
            "whatsapp_number": whatsapp_number,
            "ai_model": ai_model,
            "created_at": datetime.now().isoformat(),
            "last_crawled": None,
            "vector_store_path": vector_store_path
        }
        self._save_clients()
        print(f"Added client: {name} ({client_id})")
        return True
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Get client information by ID."""
        return self.clients.get(client_id)
    
    def get_client_by_whatsapp(self, whatsapp_number: str) -> Optional[Dict]:
        """Get client information by WhatsApp number."""
        for client_id, client_data in self.clients.items():
            if client_data.get("whatsapp_number") == whatsapp_number:
                return {
                    "client_id": client_id,
                    **client_data
                }
        return None
    
    def update_crawl_time(self, client_id: str):
        """Update the last crawled timestamp for a client."""
        if client_id in self.clients:
            self.clients[client_id]["last_crawled"] = datetime.now().isoformat()
            self._save_clients()
    
    def list_clients(self) -> List[Dict]:
        """List all clients."""
        return [
            {"client_id": cid, **data}
            for cid, data in self.clients.items()
        ]
    
    def remove_client(self, client_id: str) -> bool:
        """Remove a client."""
        if client_id in self.clients:
            del self.clients[client_id]
            self._save_clients()
            print(f"Removed client: {client_id}")
            return True
        return False
