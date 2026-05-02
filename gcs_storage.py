"""
GCS Storage Helper - Zip-Based Architecture
- Training: Persist locally → Zip → Upload to GCS (async, non-blocking)
- Runtime: Check local → Download zip from GCS → Unzip → Load
- GCS is source of truth, Docker disk is temporary cache
"""

import os
import time
import shutil
import zipfile
import threading
from typing import Optional, Dict


class GCSStorage:
    """Helper for GCS. Optimized for Pinecone-based architecture."""
    
    def __init__(self):
        """Initialize GCS storage helper."""
        self.is_gcp = os.getenv("GAE_APPLICATION") is not None or \
                      os.getenv("CLOUD_RUN_JOB_NAME") is not None or \
                      os.getenv("K_CONFIGURATION") is not None
        self.bucket_name = os.getenv("GCS_BUCKET", "salegrowy-ai-chatbot-data")
        self.use_gcs = self.is_gcp
        self.gcs_client = None
        self.bucket = None
        self._startup_complete = True
        
        if self.use_gcs:
            try:
                from google.cloud import storage
                self.gcs_client = storage.Client()
                self.bucket = self.gcs_client.bucket(self.bucket_name)
                print(f"✅ GCS Client initialized: gs://{self.bucket_name}")
            except Exception as e:
                print(f"⚠️ GCS initialization failed: {e}")
                self.use_gcs = False

    def sync_to_gcs_async(self, client_id: str) -> None:
        """Deprecated: Vector stores are now stored in Pinecone directly."""
        pass

    def sync_to_gcs(self, client_id: str) -> bool:
        """Deprecated: Vector stores are now stored in Pinecone directly."""
        return True

    def download_from_gcs(self, client_id: str) -> bool:
        """Deprecated: Vector stores are now stored in Pinecone directly."""
        return True

    def has_data_in_gcs(self, client_id: str) -> bool:
        """Check if client has legacy zip data in GCS."""
        if not self.use_gcs or not self.bucket: return False
        try:
            blob = self.bucket.blob(f"data/clients/{client_id}/chroma_db.zip")
            return blob.exists()
        except: return False

    def restore_all_clients(self, client_ids: list) -> Dict[str, bool]:
        """No action needed for Pinecone-based agents."""
        self._startup_complete = True
        return {cid: True for cid in client_ids}

    def is_production(self) -> bool:
        return self.use_gcs


gcs_storage = GCSStorage()
