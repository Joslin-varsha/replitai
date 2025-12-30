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
    """Helper for GCS persistence using zip-based storage."""
    
    def __init__(self):
        """Initialize GCS storage helper."""
        self.is_gcp = os.getenv("GAE_APPLICATION") is not None or \
                      os.getenv("CLOUD_RUN_JOB_NAME") is not None or \
                      os.getenv("K_CONFIGURATION") is not None
        self.bucket_name = os.getenv("GCS_BUCKET", "salegrowy-ai-chatbot-data")
        self.use_gcs = self.is_gcp
        self.gcs_client = None
        self.bucket = None
        self._startup_complete = False
        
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
        """Get local ChromaDB path for client."""
        return f"data/clients/{client_id}/chroma_db"
    
    def get_local_zip_path(self, client_id: str) -> str:
        """Get local zip file path for client."""
        return f"data/clients/{client_id}/chroma_db.zip"
    
    def get_gcs_zip_path(self, client_id: str) -> str:
        """Get GCS zip file path for client."""
        return f"data/clients/{client_id}/chroma_db.zip"
    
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
    
    def _zip_directory(self, source_dir: str, zip_path: str) -> bool:
        """Zip a directory into a single archive."""
        try:
            if not os.path.exists(source_dir):
                print(f"[ZIP] Source directory doesn't exist: {source_dir}")
                return False
            
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(source_dir):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, source_dir)
                        zipf.write(file_path, arcname)
            
            size_mb = os.path.getsize(zip_path) / (1024 * 1024)
            print(f"✅ [ZIP] Created archive: {zip_path} ({size_mb:.2f} MB)")
            return True
        except Exception as e:
            print(f"⚠️ [ZIP] Failed to create archive: {e}")
            return False
    
    def _unzip_directory(self, zip_path: str, target_dir: str) -> bool:
        """Unzip an archive to a directory."""
        try:
            if not os.path.exists(zip_path):
                print(f"[UNZIP] Zip file doesn't exist: {zip_path}")
                return False
            
            if os.path.exists(target_dir):
                shutil.rmtree(target_dir)
            os.makedirs(target_dir, exist_ok=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                zipf.extractall(target_dir)
            
            print(f"✅ [UNZIP] Extracted to: {target_dir}")
            return True
        except Exception as e:
            print(f"⚠️ [UNZIP] Failed to extract: {e}")
            return False
    
    def _upload_zip_to_gcs_with_retry(self, local_zip: str, gcs_path: str, max_retries: int = 3) -> bool:
        """Upload zip file to GCS with retry logic."""
        for attempt in range(max_retries):
            try:
                from google.cloud import storage
                
                client = storage.Client()
                bucket = client.bucket(self.bucket_name)
                blob = bucket.blob(gcs_path)
                
                blob.upload_from_filename(local_zip)
                print(f"✅ [GCS] Uploaded {gcs_path} to gs://{self.bucket_name}")
                return True
            except Exception as e:
                print(f"⚠️ [GCS] Upload attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
        
        print(f"❌ [GCS] Upload failed after {max_retries} attempts")
        return False
    
    def _download_zip_from_gcs_with_retry(self, gcs_path: str, local_zip: str, max_retries: int = 3) -> bool:
        """Download zip file from GCS with retry logic."""
        for attempt in range(max_retries):
            try:
                from google.cloud import storage
                
                client = storage.Client()
                bucket = client.bucket(self.bucket_name)
                blob = bucket.blob(gcs_path)
                
                if not blob.exists():
                    print(f"[GCS] No zip found at gs://{self.bucket_name}/{gcs_path}")
                    return False
                
                os.makedirs(os.path.dirname(local_zip), exist_ok=True)
                blob.download_to_filename(local_zip)
                print(f"✅ [GCS] Downloaded {gcs_path} from gs://{self.bucket_name}")
                return True
            except Exception as e:
                print(f"⚠️ [GCS] Download attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
        
        print(f"❌ [GCS] Download failed after {max_retries} attempts")
        return False
    
    def sync_to_gcs_async(self, client_id: str) -> None:
        """
        Zip and upload to GCS in background thread (non-blocking).
        Training finishes immediately, upload continues in background.
        Keeps local zip on failure for retry.
        Logs completion status to client's training log file.
        """
        def _log_to_file(client_id: str, msg: str):
            """Append message to client's training log."""
            try:
                log_file = f"data/clients/{client_id}/training_log.txt"
                with open(log_file, "a", encoding="utf-8") as f:
                    f.write(msg + "\n")
            except:
                pass
        
        def _async_upload():
            import time
            start_time = time.time()
            local_path = self.get_local_chroma_path(client_id)
            local_zip = self.get_local_zip_path(client_id)
            gcs_path = self.get_gcs_zip_path(client_id)
            
            try:
                print(f"[GCS-ASYNC] Starting background upload for {client_id}...")
                
                if not self._zip_directory(local_path, local_zip):
                    msg = f"❌ [GCS-ASYNC] Failed to create zip for {client_id}"
                    print(msg)
                    _log_to_file(client_id, msg)
                    return
                
                if self._upload_zip_to_gcs_with_retry(local_zip, gcs_path):
                    if os.path.exists(local_zip):
                        os.remove(local_zip)
                    elapsed = time.time() - start_time
                    msg = f"✅ [GCS-ASYNC] Background upload complete for {client_id} ({elapsed:.2f}s)"
                    print(msg)
                    _log_to_file(client_id, msg)
                else:
                    elapsed = time.time() - start_time
                    msg = f"⚠️ [GCS-ASYNC] Upload failed for {client_id} after {elapsed:.2f}s, keeping local zip for retry"
                    print(msg)
                    _log_to_file(client_id, msg)
                    
            except Exception as e:
                msg = f"⚠️ [GCS-ASYNC] Error in background upload: {e}"
                print(msg)
                _log_to_file(client_id, msg)
        
        if not self.use_gcs:
            print("[GCS] Not in GCP environment, skipping GCS sync")
            return
        
        thread = threading.Thread(target=_async_upload, daemon=True)
        thread.start()
        print(f"[GCS] Background upload started for {client_id} (training continues)")
    
    def sync_to_gcs(self, client_id: str) -> bool:
        """
        Zip and upload to GCS (blocking version for explicit sync).
        Used when you need to ensure upload completes.
        """
        if not self.use_gcs:
            print("[GCS] Not in GCP environment, skipping GCS sync")
            return True
        
        try:
            local_path = self.get_local_chroma_path(client_id)
            local_zip = self.get_local_zip_path(client_id)
            gcs_path = self.get_gcs_zip_path(client_id)
            
            if not self._zip_directory(local_path, local_zip):
                return False
            
            if not self._upload_zip_to_gcs_with_retry(local_zip, gcs_path):
                print(f"⚠️ [GCS] Upload failed, keeping local zip for retry")
                return False
            
            if os.path.exists(local_zip):
                os.remove(local_zip)
            return True
        except Exception as e:
            print(f"⚠️ [GCS] Sync failed: {e}")
            return False
    
    def download_from_gcs(self, client_id: str) -> bool:
        """
        Download zip from GCS and extract to local (for runtime startup).
        Returns True if vector store is now available locally.
        """
        if not self.use_gcs:
            return True
        
        try:
            local_path = self.get_local_chroma_path(client_id)
            local_zip = self.get_local_zip_path(client_id)
            gcs_path = self.get_gcs_zip_path(client_id)
            
            if os.path.exists(local_path) and os.listdir(local_path):
                print(f"[GCS] Local vector store exists for {client_id}, skipping download")
                return True
            
            if not self._download_zip_from_gcs_with_retry(gcs_path, local_zip):
                return False
            
            if not self._unzip_directory(local_zip, local_path):
                return False
            
            if os.path.exists(local_zip):
                os.remove(local_zip)
            print(f"✅ [GCS] Vector store restored for {client_id}")
            return True
        except Exception as e:
            print(f"⚠️ [GCS] Download failed: {e}")
            return False
    
    def has_data_in_gcs(self, client_id: str) -> bool:
        """Check if client has zip data in GCS."""
        if not self.use_gcs:
            return False
        
        try:
            from google.cloud import storage
            
            gcs_path = self.get_gcs_zip_path(client_id)
            
            client = storage.Client()
            bucket = client.bucket(self.bucket_name)
            blob = bucket.blob(gcs_path)
            
            return blob.exists()
        except Exception as e:
            print(f"[GCS] Error checking GCS data: {e}")
            return False
    
    def has_local_vector_store(self, client_id: str) -> bool:
        """Check if client has local vector store."""
        local_path = self.get_local_chroma_path(client_id)
        return os.path.exists(local_path) and bool(os.listdir(local_path))
    
    def restore_all_clients(self, client_ids: list) -> Dict[str, bool]:
        """
        Restore vector stores for all clients on startup.
        Downloads from GCS only - runtime never accesses GCS.
        Returns dict of {client_id: success}.
        """
        results = {}
        failed = []
        
        for client_id in client_ids:
            if self.has_local_vector_store(client_id):
                results[client_id] = True
                print(f"  ✓ {client_id}: Local vector store exists")
            elif self.use_gcs:
                success = self.download_from_gcs(client_id)
                results[client_id] = success
                if success:
                    print(f"  ✓ {client_id}: Restored from GCS")
                else:
                    failed.append(client_id)
                    print(f"  ⚠️ {client_id}: No data in GCS (needs training)")
            else:
                results[client_id] = False
                failed.append(client_id)
        
        self._startup_complete = True
        
        if failed:
            print(f"\n⚠️ {len(failed)} clients need training: {', '.join(failed)}")
        
        return results
    
    def is_production(self) -> bool:
        """Check if running in production (GCP)."""
        return self.use_gcs


gcs_storage = GCSStorage()
