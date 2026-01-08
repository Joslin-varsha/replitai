"""
Pinecone Vector Storage Helper
Replaces ChromaDB + GCS with cloud-based Pinecone storage.
Uses namespaces for client isolation (~250 clients in one index).
"""

import os
from typing import List, Dict, Any, Optional
from pinecone import Pinecone

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_HOST = os.getenv("PINECONE_HOST")

class PineconeStorage:
    def __init__(self):
        self.enabled = bool(PINECONE_API_KEY and PINECONE_HOST)
        self.pc = None
        self.index = None
        
        if self.enabled:
            try:
                self.pc = Pinecone(api_key=PINECONE_API_KEY)
                self.index = self.pc.Index(host=PINECONE_HOST)
                print(f"[Pinecone] Connected to index at {PINECONE_HOST}")
            except Exception as e:
                print(f"[Pinecone] Failed to connect: {e}")
                self.enabled = False
    
    def upsert_products(self, client_id: str, documents: List[Dict[str, Any]], embeddings: List[List[float]], batch_size: int = 100) -> bool:
        """
        Upsert product embeddings to Pinecone in batches for speed.
        Each client gets their own namespace for isolation.
        
        Args:
            client_id: Client identifier (used as namespace)
            documents: List of document dicts with 'page_content' and 'metadata'
            embeddings: List of embedding vectors
            batch_size: Number of vectors per batch (default 100)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            print("[Pinecone] Not enabled, skipping upsert")
            return False
        
        try:
            vectors = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                product_id = doc.get('metadata', {}).get('product_id', f'product_{i}')
                meta = doc.get('metadata', {})
                vectors.append({
                    'id': str(product_id),
                    'values': embedding,
                    'metadata': {
                        'page_content': doc.get('page_content', ''),
                        'product_id': str(product_id),
                        'name': meta.get('name', ''),
                        'price': str(meta.get('price', '')),
                        'compare_at_price': str(meta.get('compare_at_price', '')),
                        'currency': meta.get('currency', ''),
                        'sku': meta.get('sku', ''),
                        'category': meta.get('category', ''),
                        'vendor': meta.get('vendor', ''),
                        'tags': meta.get('tags', ''),
                        'image': meta.get('image', ''),
                        'url': meta.get('url', ''),
                        'availability': meta.get('availability', ''),
                        'on_sale': meta.get('on_sale', 'false'),
                        'source': meta.get('source', 'portal'),
                    }
                })
            
            total_batches = (len(vectors) + batch_size - 1) // batch_size
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.index.upsert(vectors=batch, namespace=client_id)
                batch_num = (i // batch_size) + 1
                if total_batches > 1:
                    print(f"[Pinecone] Batch {batch_num}/{total_batches}: {len(batch)} vectors")
            
            print(f"[Pinecone] ✓ Upserted {len(vectors)} products to namespace '{client_id}'")
            return True
            
        except Exception as e:
            print(f"[Pinecone] Upsert failed: {e}")
            return False
    
    def upsert_company_info(self, client_id: str, documents: List[Dict[str, Any]], embeddings: List[List[float]]) -> bool:
        """
        Upsert company info embeddings to Pinecone.
        Uses a separate namespace suffix for company info.
        """
        if not self.enabled:
            return False
        
        try:
            vectors = []
            for i, (doc, embedding) in enumerate(zip(documents, embeddings)):
                vectors.append({
                    'id': f'company_info_{i}',
                    'values': embedding,
                    'metadata': {
                        'page_content': doc.get('page_content', ''),
                        'type': 'company_info',
                        'source': doc.get('metadata', {}).get('source', 'upload'),
                    }
                })
            
            namespace = f"{client_id}_company"
            self.index.upsert(vectors=vectors, namespace=namespace)
            print(f"[Pinecone] Upserted {len(vectors)} company info docs to namespace '{namespace}'")
            return True
            
        except Exception as e:
            print(f"[Pinecone] Company info upsert failed: {e}")
            return False
    
    def search_products(self, client_id: str, query_embedding: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar products in a client's namespace.
        
        Returns:
            List of dicts with 'page_content', 'metadata', and 'score'
        """
        if not self.enabled:
            return []
        
        try:
            results = self.index.query(
                vector=query_embedding,
                namespace=client_id,
                top_k=top_k,
                include_metadata=True
            )
            
            documents = []
            for match in results.get('matches', []):
                metadata = match.get('metadata', {})
                documents.append({
                    'page_content': metadata.get('page_content', ''),
                    'metadata': metadata,
                    'score': match.get('score', 0)
                })
            
            return documents
            
        except Exception as e:
            print(f"[Pinecone] Search failed: {e}")
            return []
    
    def search_company_info(self, client_id: str, query_embedding: List[float], top_k: int = 3) -> List[Dict[str, Any]]:
        """Search company info namespace."""
        if not self.enabled:
            return []
        
        try:
            namespace = f"{client_id}_company"
            results = self.index.query(
                vector=query_embedding,
                namespace=namespace,
                top_k=top_k,
                include_metadata=True
            )
            
            documents = []
            for match in results.get('matches', []):
                metadata = match.get('metadata', {})
                documents.append({
                    'page_content': metadata.get('page_content', ''),
                    'metadata': metadata,
                    'score': match.get('score', 0)
                })
            
            return documents
            
        except Exception as e:
            print(f"[Pinecone] Company info search failed: {e}")
            return []
    
    def delete_namespace(self, client_id: str, include_company: bool = True) -> bool:
        """Delete all vectors in a client's namespace (for retraining)."""
        if not self.enabled:
            return False
        
        try:
            self.index.delete(delete_all=True, namespace=client_id)
            print(f"[Pinecone] Deleted namespace '{client_id}'")
            
            if include_company:
                namespace = f"{client_id}_company"
                self.index.delete(delete_all=True, namespace=namespace)
                print(f"[Pinecone] Deleted namespace '{namespace}'")
            
            return True
            
        except Exception as e:
            print(f"[Pinecone] Delete failed: {e}")
            return False
    
    def get_namespace_stats(self, client_id: str) -> Dict[str, Any]:
        """Get stats for a client's namespace."""
        if not self.enabled:
            return {'enabled': False}
        
        try:
            stats = self.index.describe_index_stats()
            namespaces = stats.get('namespaces', {})
            
            products_count = namespaces.get(client_id, {}).get('vector_count', 0)
            company_count = namespaces.get(f"{client_id}_company", {}).get('vector_count', 0)
            
            return {
                'enabled': True,
                'products_count': products_count,
                'company_info_count': company_count,
                'total_vectors': stats.get('total_vector_count', 0)
            }
            
        except Exception as e:
            print(f"[Pinecone] Stats failed: {e}")
            return {'enabled': True, 'error': str(e)}


pinecone_storage = PineconeStorage()
