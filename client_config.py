"""
Client Configuration Manager
Manages per-client settings, features, and credentials
"""

import json
import os
from typing import Dict, Optional, List, Any


class ClientConfig:
    """Manages configuration for individual clients."""
    
    def __init__(self, config_file: str = "data/client_configs.json"):
        """Initialize client config manager."""
        self.config_file = config_file
        self.configs = self._load_configs()
    
    def _load_configs(self) -> Dict:
        """Load client configurations from file."""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                return json.load(f)
        return {}
    
    def _save_configs(self):
        """Save configurations to file."""
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        with open(self.config_file, 'w') as f:
            json.dump(self.configs, f, indent=2)
    
    def get_config(self, client_id: str) -> Dict[str, Any]:
        """Get configuration for a client."""
        if client_id not in self.configs:
            # Return default config
            return self._default_config()
        return self.configs[client_id]
    
    def _default_config(self) -> Dict[str, Any]:
        """Return default configuration."""
        return {
            "platform_type": "general",  # shopify, woocommerce, general
            "features_enabled": {
                "conversation_memory": True,
                "sales_agent": False,
                "support_agent": False,
                "general_agent": True,
                "function_calling": False,
                "proactive_features": False
            },
            "ai_settings": {
                "model": "openai",  # openai or gemini
                "temperature": 0.7,
                "max_context_messages": 10
            },
            "ecommerce_config": {
                "api_url": None,
                "api_key": None,
                "api_secret": None,
                "store_name": None
            },
            "proactive_config": {
                "cart_abandonment_hours": 24,
                "followup_enabled": False
            }
        }
    
    def set_config(self, client_id: str, config: Dict[str, Any]):
        """Set configuration for a client."""
        self.configs[client_id] = config
        self._save_configs()
    
    def update_config(self, client_id: str, updates: Dict[str, Any]):
        """Update specific config fields for a client."""
        current = self.get_config(client_id)
        
        # Deep merge
        for key, value in updates.items():
            if isinstance(value, dict) and key in current and isinstance(current[key], dict):
                current[key].update(value)
            else:
                current[key] = value
        
        self.configs[client_id] = current
        self._save_configs()
    
    def enable_feature(self, client_id: str, feature: str):
        """Enable a specific feature for client."""
        config = self.get_config(client_id)
        if "features_enabled" not in config:
            config["features_enabled"] = {}
        config["features_enabled"][feature] = True
        self.set_config(client_id, config)
    
    def disable_feature(self, client_id: str, feature: str):
        """Disable a specific feature for client."""
        config = self.get_config(client_id)
        if "features_enabled" not in config:
            config["features_enabled"] = {}
        config["features_enabled"][feature] = False
        self.set_config(client_id, config)
    
    def is_feature_enabled(self, client_id: str, feature: str) -> bool:
        """Check if a feature is enabled for client."""
        config = self.get_config(client_id)
        return config.get("features_enabled", {}).get(feature, False)
    
    def get_platform_type(self, client_id: str) -> str:
        """Get platform type for client."""
        config = self.get_config(client_id)
        return config.get("platform_type", "general")
    
    def get_ecommerce_credentials(self, client_id: str) -> Dict[str, Optional[str]]:
        """Get e-commerce API credentials for client."""
        config = self.get_config(client_id)
        return config.get("ecommerce_config", {})
    
    def set_ecommerce_credentials(
        self,
        client_id: str,
        api_url: str,
        api_key: str,
        api_secret: Optional[str] = None,
        store_name: Optional[str] = None
    ):
        """Set e-commerce credentials for client."""
        self.update_config(client_id, {
            "ecommerce_config": {
                "api_url": api_url,
                "api_key": api_key,
                "api_secret": api_secret,
                "store_name": store_name
            }
        })
