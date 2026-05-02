"""
Client Configuration Manager
Loads and manages client settings from config files
"""

import json
import os
from typing import Dict, Optional, Any


class ClientConfig:
    """Manages client configurations."""
    
    def __init__(self, config_path: str = "data/clients_configs.json"):
        """Initialize client config manager."""
        self.config_path = config_path
        self.configs = self._load_configs()
    
    def _load_configs(self) -> Dict[str, Any]:
        """Load all client configs from JSON file."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def get_config(self, client_id: str) -> Dict[str, Any]:
        """Get configuration for a specific client."""
        return self.configs.get(client_id, {})
    
    def save_config(self, client_id: str, config: Dict) -> bool:
        """Save client configuration."""
        try:
            self.configs[client_id] = config
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump(self.configs, f, indent=2)
            return True
        except:
            return False
    
    def list_clients(self) -> list:
        """List all configured clients."""
        return list(self.configs.keys())
