"""
Client Manager
Manages client registry and information
Works with per-client database mode (data/clients/{client_id}/conversations.db)
With GCS persistence for Cloud Run deployments
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime


class ClientManager:
    """Manages client information and registry with GCS persistence."""
    
    def __init__(self, registry_path: str = "data/clients.json"):
        """Initialize client manager.
        
        Per-Client Database Mode:
        - Each client gets separate database at data/clients/{client_id}/conversations.db
        - Registry file tracks client metadata (name, website, model, etc.)
        - Automatic creation: clients can be auto-created on first chat
        - Pre-registration: use manage_clients.py to register before use
        
        GCS Persistence:
        - In GCP (Cloud Run), clients.json is synced to/from GCS bucket
        - On startup: downloads clients.json from GCS
        - On save: uploads clients.json to GCS
        """
        self.registry_path = registry_path
        self.gcs_path = "data/clients.json"
        self._init_gcs()
        self.clients = self._load_registry()
    
    def _init_gcs(self):
        """Initialize GCS client for persistence."""
        self.is_gcp = os.getenv("GAE_APPLICATION") is not None or \
                      os.getenv("CLOUD_RUN_JOB_NAME") is not None or \
                      os.getenv("K_CONFIGURATION") is not None
        self.bucket_name = os.getenv("GCS_BUCKET", "salegrowy-ai-chatbot-data")
        self.use_gcs = self.is_gcp
        self.gcs_client = None
        self.bucket = None
        
        if self.use_gcs:
            try:
                from google.cloud import storage
                self.gcs_client = storage.Client()
                self.bucket = self.gcs_client.bucket(self.bucket_name)
                print(f"✅ ClientManager GCS initialized: gs://{self.bucket_name}")
            except Exception as e:
                print(f"⚠️ ClientManager GCS failed: {e}, falling back to local storage")
                self.use_gcs = False
    
    def _download_from_gcs(self) -> bool:
        """Download clients.json from GCS on startup."""
        if not self.use_gcs:
            return False
        
        try:
            from google.cloud import storage
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            blob = bucket.blob(self.gcs_path)
            
            if not blob.exists():
                print(f"[GCS] No clients.json found in gs://{self.bucket_name}/{self.gcs_path}")
                return False
            
            os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
            blob.download_to_filename(self.registry_path)
            print(f"✅ [GCS] Downloaded clients.json from gs://{self.bucket_name}/{self.gcs_path}")
            return True
            
        except Exception as e:
            print(f"⚠️ [GCS] Download clients.json failed: {e}")
            return False
    
    def _upload_to_gcs(self) -> bool:
        """Upload clients.json to GCS after any change."""
        if not self.use_gcs:
            return True
        
        try:
            from google.cloud import storage
            
            if not os.path.exists(self.registry_path):
                print(f"[GCS] Local clients.json doesn't exist, nothing to upload")
                return False
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            blob = bucket.blob(self.gcs_path)
            
            blob.upload_from_filename(self.registry_path)
            print(f"✅ [GCS] Uploaded clients.json to gs://{self.bucket_name}/{self.gcs_path}")
            return True
            
        except Exception as e:
            print(f"⚠️ [GCS] Upload clients.json failed: {e}")
            return False
    
    def _load_registry(self) -> Dict[str, Any]:
        """Load client registry from JSON file (with GCS download in GCP)."""
        if self.use_gcs:
            self._download_from_gcs()
        
        if os.path.exists(self.registry_path):
            try:
                with open(self.registry_path, 'r') as f:
                    data = json.load(f)
                    print(f"✅ Loaded {len(data)} clients from registry")
                    return data
            except Exception as e:
                print(f"⚠️ Error loading registry: {e}")
                return {}
        return {}
    
    def _save_registry(self) -> None:
        """Save client registry to file (and GCS in production)."""
        os.makedirs(os.path.dirname(self.registry_path), exist_ok=True)
        with open(self.registry_path, 'w') as f:
            json.dump(self.clients, f, indent=2)
        
        if self.use_gcs:
            self._upload_to_gcs()
    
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
            Syncs to GCS in production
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
            
            os.makedirs(f"data/clients/{client_id}", exist_ok=True)
            
            print(f"✅ Client '{client_id}' added successfully")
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
            Syncs to GCS in production
        """
        if client_id in self.clients:
            del self.clients[client_id]
            self._save_registry()
            print(f"✅ Client '{client_id}' removed successfully")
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
    
    def refresh_from_gcs(self) -> bool:
        """Force refresh client registry from GCS.
        
        Useful if another instance updated the registry.
        """
        if not self.use_gcs:
            print("[GCS] Not in GCP environment, nothing to refresh")
            return False
        
        if self._download_from_gcs():
            self.clients = {}
            if os.path.exists(self.registry_path):
                try:
                    with open(self.registry_path, 'r') as f:
                        self.clients = json.load(f)
                    print(f"✅ Refreshed {len(self.clients)} clients from GCS")
                    return True
                except Exception as e:
                    print(f"⚠️ Error loading refreshed registry: {e}")
                    return False
        return False
