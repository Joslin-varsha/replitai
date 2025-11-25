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
        self.is_gcp = os.getenv("GAE_APPLICATION") is not None or os.getenv("CLOUD_RUN_JOB_NAME") is not None or os.getenv("K_CONFIGURATION") is not None
        self.bucket_name = os.getenv("GCS_BUCKET", "salegrowy-ai-chatbot-data")
        self.use_gcs = self.is_gcp
        self.gcs_client = None
        self.bucket = None
        
        if self.use_gcs:
            try:
                from google.cloud import storage
                self.gcs_client = storage.Client()
                self.bucket = self.gcs_client.bucket(self.bucket_name)
                print(f"✅ GCS Storage initialized: gs://{self.bucket_name}")
            except Exception as e:
                print(f"⚠️ GCS Storage failed: {e}, falling back to local storage")
                self.use_gcs = False
    
    def get_local_chroma_path(self, client_id: str) -> str:
        """Get local ChromaDB path for client (always local filesystem)."""
        return f"data/clients/{client_id}/chroma_db"
    
    def get_gcs_chroma_prefix(self, client_id: str) -> str:
        """Get GCS prefix for ChromaDB storage."""
        return f"data/clients/{client_id}/chroma_db"
    
    def ensure_client_dir(self, client_id: str) -> bool:
        """Ensure local client directory exists."""
        try:
            path = f"data/clients/{client_id}"
            os.makedirs(path, exist_ok=True)
            os.makedirs(f"{path}/chroma_db", exist_ok=True)
            return True
        except Exception as e:
            print(f"Error creating client dir: {e}")
            return False
    
    def sync_to_gcs(self, client_id: str) -> bool:
        """Sync local ChromaDB to GCS after training."""
        if not self.use_gcs:
            print("[GCS] Not in GCP environment, skipping GCS sync")
            return True
        
        try:
            from google.cloud import storage
            
            local_path = self.get_local_chroma_path(client_id)
            gcs_prefix = self.get_gcs_chroma_prefix(client_id)
            
            if not os.path.exists(local_path):
                print(f"[GCS] Local path {local_path} doesn't exist, nothing to sync")
                return False
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            
            file_count = 0
            for root, dirs, files in os.walk(local_path):
                for file in files:
                    local_file = os.path.join(root, file)
                    relative_path = os.path.relpath(local_file, local_path)
                    gcs_path = f"{gcs_prefix}/{relative_path}"
                    
                    blob = bucket.blob(gcs_path)
                    blob.upload_from_filename(local_file)
                    file_count += 1
            
            print(f"✅ [GCS] Synced {file_count} files to gs://{self.bucket_name}/{gcs_prefix}")
            return True
            
        except Exception as e:
            print(f"⚠️ [GCS] Sync to GCS failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def download_from_gcs(self, client_id: str) -> bool:
        """Download ChromaDB from GCS to local (for loading on startup)."""
        if not self.use_gcs:
            return True
        
        try:
            from google.cloud import storage
            
            local_path = self.get_local_chroma_path(client_id)
            gcs_prefix = self.get_gcs_chroma_prefix(client_id)
            
            os.makedirs(local_path, exist_ok=True)
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            
            blobs = list(bucket.list_blobs(prefix=gcs_prefix))
            
            if not blobs:
                print(f"[GCS] No data found in gs://{self.bucket_name}/{gcs_prefix}")
                return False
            
            file_count = 0
            for blob in blobs:
                if blob.name.endswith('/'):
                    continue
                    
                relative_path = blob.name[len(gcs_prefix):].lstrip('/')
                local_file = os.path.join(local_path, relative_path)
                
                os.makedirs(os.path.dirname(local_file), exist_ok=True)
                blob.download_to_filename(local_file)
                file_count += 1
            
            print(f"✅ [GCS] Downloaded {file_count} files from gs://{self.bucket_name}/{gcs_prefix}")
            return True
            
        except Exception as e:
            print(f"⚠️ [GCS] Download from GCS failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def has_data_in_gcs(self, client_id: str) -> bool:
        """Check if client has data in GCS."""
        if not self.use_gcs:
            return False
        
        try:
            from google.cloud import storage
            
            gcs_prefix = self.get_gcs_chroma_prefix(client_id)
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            
            blobs = list(bucket.list_blobs(prefix=gcs_prefix, max_results=1))
            return len(blobs) > 0
            
        except Exception as e:
            print(f"[GCS] Error checking GCS data: {e}")
            return False
    
    def is_production(self) -> bool:
        """Check if running in production (GCP)."""
        return self.use_gcs


gcs_storage = GCSStorage()
