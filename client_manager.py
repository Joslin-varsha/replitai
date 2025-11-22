"""
Client Manager
Manages client registry and information
"""

import json
import os
from typing import Dict, List, Optional, Any


class ClientManager:
    """Manages client information and registry."""
    
    def __init__(self, registry_path: str = "data/clients.json"):
        """Initialize client manager."""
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
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Get client information."""
        return self.clients.get(client_id)
    
    def add_client(self, client_id: str, client_info: Dict) -> bool:
        """Add a new client."""
        try:
            self.clients[client_id] = client_info
            self._save_registry()
            return True
        except:
            return False
    
    def _save_registry(self) -> None:
        """Save client registry to file."""
        os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
        with open(self.registry_path, 'w') as f:
            json.dump(self.clients, f, indent=2)
    
    def list_clients(self) -> List[str]:
        """List all clients."""
        return list(self.clients.keys())
