"""
GCS Storage Helper
Automatically handles persistence to Google Cloud Storage for production deployments
"""

import os
import json
from typing import Optional
import shutil


class GCSStorage:
    """Helper for GCS persistence in Cloud Run."""
    
    def __init__(self):
        """Initialize GCS storage helper."""
        # Check if running on GCP
        self.is_gcp = os.getenv("GAE_APPLICATION") is not None or os.getenv("CLOUD_RUN_JOB_NAME") is not None or os.getenv("K_CONFIGURATION") is not None
        self.bucket_name = os.getenv("GCS_BUCKET", "salegrowy-ai-chatbot-data")
        self.use_gcs = self.is_gcp
        
        if self.use_gcs:
            try:
                from google.cloud import storage
                self.gcs_client = storage.Client()
                self.bucket = self.gcs_client.bucket(self.bucket_name)
                print(f"✅ GCS Storage initialized: gs://{self.bucket_name}")
            except Exception as e:
                print(f"⚠️ GCS Storage failed: {e}, falling back to local storage")
                self.use_gcs = False
    
    def get_data_path(self, client_id: str) -> str:
        """Get data path for client (local or GCS)."""
        if self.use_gcs:
            return f"gs://{self.bucket_name}/data/clients/{client_id}"
        return f"data/clients/{client_id}"
    
    def get_chroma_path(self, client_id: str) -> str:
        """Get ChromaDB path for client."""
        if self.use_gcs:
            return f"gs://{self.bucket_name}/data/clients/{client_id}/chroma_db"
        return f"data/clients/{client_id}/chroma_db"
    
    def ensure_client_dir(self, client_id: str) -> bool:
        """Ensure client directory exists."""
        try:
            if self.use_gcs:
                # For GCS, this is handled automatically
                return True
            else:
                path = f"data/clients/{client_id}"
                os.makedirs(path, exist_ok=True)
                os.makedirs(f"{path}/chroma_db", exist_ok=True)
                return True
        except Exception as e:
            print(f"Error creating client dir: {e}")
            return False
    
    def sync_to_gcs(self, local_path: str, gcs_path: str) -> bool:
        """Sync local directory to GCS (for training completion)."""
        if not self.use_gcs:
            return True
        
        try:
            import os
            from google.cloud import storage
            from pathlib import Path
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            
            # Upload entire directory
            for root, dirs, files in os.walk(local_path):
                for file in files:
                    local_file = os.path.join(root, file)
                    relative_path = os.path.relpath(local_file, local_path)
                    remote_path = f"{gcs_path}/{relative_path}"
                    
                    blob = bucket.blob(remote_path.replace("gs://salegrowy-ai-chatbot-data/", ""))
                    blob.upload_from_filename(local_file)
            
            print(f"✅ Synced {local_path} to {gcs_path}")
            return True
        except Exception as e:
            print(f"⚠️ GCS sync failed: {e}")
            return False
    
    def is_production(self) -> bool:
        """Check if running in production (GCP)."""
        return self.use_gcs


# Global instance
gcs_storage = GCSStorage()
