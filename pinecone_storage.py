"""
Pinecone Vector Storage Helper
Replaces ChromaDB + GCS with cloud-based Pinecone storage.
Uses namespaces for client isolation (~250 clients in one index).
"""

import os
from typing import List, Dict, Any, Optional
from pinecone import Pinecone

from dotenv import load_dotenv

class PineconeStorage:
    def __init__(self):
        # Ensure env vars are loaded if they haven't been yet
        load_dotenv()
        
        self.api_key = os.getenv("PINECONE_API_KEY")
        self.host = os.getenv("PINECONE_HOST")
        self.enabled = bool(self.api_key and self.host)
        self.pc = None
        self.index = None
        
        if self.enabled:
            try:
                print(f"[Pinecone] Connecting to host: {self.host}...")
                self.pc = Pinecone(api_key=self.api_key)
                self.index = self.pc.Index(host=self.host)
                print(f"[Pinecone] Connected to index at {self.host}")
            except Exception as e:
                print(f"[Pinecone] Failed to connect: {e}")
                self.enabled = False
    
    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate vectors for a list of texts using OpenAI."""
        if not texts:
            return []
            
        try:
            from langchain_openai import OpenAIEmbeddings
            embeddings_model = OpenAIEmbeddings(
                model="text-embedding-3-small",
                dimensions=1024,
                api_key=os.getenv("OPENAI_API_KEY")
            )
            return embeddings_model.embed_documents(texts)
        except Exception as e:
            print(f"[Pinecone] Embedding generation failed: {e}")
            return []

    def upsert_products(self, client_id: str, documents: List[Any], embeddings: Optional[List[List[float]]] = None, batch_size: int = 100) -> bool:
        """
        Upsert product embeddings to Pinecone.
        Handles both LangChain Document objects and raw dictionaries.
        """
        if not self.enabled:
            print("[Pinecone] Not enabled, skipping upsert")
            return False
        
        try:
            # First, delete existing products for this namespace to ensure a fresh state
            self.delete_namespace(client_id, include_company=False)
            
            processed_docs = []
            texts_to_embed = []
            
            for doc in documents:
                # Handle LangChain Document or dict
                if hasattr(doc, 'page_content'):
                    content = doc.page_content
                    meta = getattr(doc, 'metadata', {})
                else:
                    content = doc.get('page_content', '')
                    meta = doc.get('metadata', {})
                
                processed_docs.append({'page_content': content, 'metadata': meta})
                if embeddings is None:
                    texts_to_embed.append(content)
            
            # Generate embeddings if not provided
            if embeddings is None:
                print(f"[Pinecone] Generating embeddings for {len(texts_to_embed)} products...")
                embeddings = self._get_embeddings(texts_to_embed)
                if not embeddings:
                    return False
            
            vectors = []
            for i, (doc, embedding) in enumerate(zip(processed_docs, embeddings)):
                meta = doc['metadata']
                # Ensure we have a product ID
                product_id = str(meta.get('product_id', meta.get('id', f'product_{i}')))
                name = meta.get('name', meta.get('product', meta.get('title', '')))
                
                print(f"DEBUG VECTOR: id={product_id}, name={name}, variant_id={meta.get('variant_id')}")
                vectors.append({
                    'id': product_id,
                    'values': embedding,
                    'metadata': {
                        'text': doc['page_content'],
                        'page_content': doc['page_content'],
                        'product_id': product_id,
                        'name': name,
                        'price': str(meta.get('price', '')),
                        'compare_at_price': str(meta.get('compare_at_price', '')),
                        'currency': meta.get('currency', 'USD'),
                        'sku': str(meta.get('sku', '')),
                        'category': str(meta.get('category', '')),
                        'vendor': str(meta.get('vendor', '')),
                        'tags': str(meta.get('tags', '')),
                        'image': str(meta.get('image', '')),
                        'url': str(meta.get('url', '')),
                        'availability': str(meta.get('availability', '')),
                        'on_sale': str(meta.get('on_sale', 'false')).lower(),
                        'source': str(meta.get('source', 'portal')),
                        'variant_id': str(meta.get('variant_id', product_id)),
                        'sizes': str(meta.get('sizes', '')),
                        'variant_map': str(meta.get('variant_map', '')),
                    }
                })
            
            # Batch upsert
            total_batches = (len(vectors) + batch_size - 1) // batch_size
            for i in range(0, len(vectors), batch_size):
                batch = vectors[i:i + batch_size]
                self.index.upsert(vectors=batch, namespace=client_id)
                if total_batches > 1:
                    print(f"[Pinecone] Product Batch {(i // batch_size) + 1}/{total_batches}")
            
            print(f"[Pinecone] ✓ Upserted {len(vectors)} products to namespace '{client_id}'")
            return True
            
        except Exception as e:
            print(f"[Pinecone] Product upsert failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def upsert_company_info(self, client_id: str, documents: List[Any], embeddings: Optional[List[List[float]]] = None) -> bool:
        """Upsert company info embeddings to Pinecone."""
        if not self.enabled:
            return False
            
        try:
            namespace = f"{client_id}_company"
            # Refresh namespace (ignore errors if namespace doesn't exist yet)
            try:
                self.index.delete(delete_all=True, namespace=namespace)
            except Exception as del_err:
                print(f"[Pinecone] Namespace '{namespace}' delete skipped (may not exist yet): {del_err}")
            
            processed_docs = []
            texts_to_embed = []
            
            for doc in documents:
                if hasattr(doc, 'page_content'):
                    content = doc.page_content
                    meta = getattr(doc, 'metadata', {})
                else:
                    content = doc.get('page_content', '')
                    meta = doc.get('metadata', {})
                
                processed_docs.append({'page_content': content, 'metadata': meta})
                if embeddings is None:
                    texts_to_embed.append(content)
            
            if embeddings is None:
                print(f"[Pinecone] Generating embeddings for {len(texts_to_embed)} company info chunks...")
                embeddings = self._get_embeddings(texts_to_embed)
                if not embeddings:
                    return False
            
            vectors = []
            for i, (doc, embedding) in enumerate(zip(processed_docs, embeddings)):
                vectors.append({
                    'id': f'company_info_{i}',
                    'values': embedding,
                    'metadata': {
                        'page_content': doc['page_content'],
                        'type': 'company_info',
                        'source': str(doc['metadata'].get('source', 'upload')),
                    }
                })
            
            self.index.upsert(vectors=vectors, namespace=namespace)
            print(f"[Pinecone] ✓ Upserted {len(vectors)} company info docs to namespace '{namespace}'")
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
    
    def get_vector_store(self, namespace: str):
        """Returns a LangChain Pinecone vector store instance for RAG."""
        if not self.enabled:
            return None
            
        try:
            from langchain_pinecone import PineconeVectorStore
            from langchain_openai import OpenAIEmbeddings
            
            embeddings = OpenAIEmbeddings(
                model="text-embedding-3-small",
                dimensions=1024,
                api_key=os.getenv("OPENAI_API_KEY")
            )
            
            return PineconeVectorStore(
                index=self.index,
                embedding=embeddings,
                namespace=namespace,
                text_key="page_content"
            )
        except Exception as e:
            print(f"[Pinecone] Error getting vector store: {e}")
            return None
    
    def delete_namespace(self, client_id: str, include_company: bool = True) -> bool:
        """Delete all vectors in a client's namespace (for retraining)."""
        if not self.enabled:
            return False
        
        try:
            try:
                self.index.delete(delete_all=True, namespace=client_id)
                print(f"[Pinecone] Deleted namespace '{client_id}'")
            except Exception as e:
                print(f"[Pinecone] Namespace '{client_id}' delete skipped: {e}")
            
            if include_company:
                namespace = f"{client_id}_company"
                try:
                    self.index.delete(delete_all=True, namespace=namespace)
                    print(f"[Pinecone] Deleted namespace '{namespace}'")
                except Exception as e:
                    print(f"[Pinecone] Namespace '{namespace}' delete skipped: {e}")
            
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


    def upsert_chat_message(self, client_id: str, user_id: str, conversation_id: int, role: str, content: str, metadata: Optional[Dict] = None, namespace_prefix: str = "") -> bool:
        """Store a single chat message in Pinecone."""
        if not self.enabled:
            return False
            
        try:
            import time
            timestamp = time.time()
            namespace = f"{namespace_prefix}{client_id}_history"
            
            # ID must be unique but deterministic enough to avoid duplicates on retries
            # Format: {user_id}_{conversation_id}_{timestamp}
            vector_id = f"{user_id}_{conversation_id}_{timestamp}"
            
            # Generate embedding for the message content
            embeddings = self._get_embeddings([content])
            if not embeddings:
                return False
                
            msg_metadata = {
                'user_id': str(user_id),
                'conversation_id': int(conversation_id),
                'role': str(role),
                'content': str(content),
                'timestamp': float(timestamp),
                'type': 'chat_message'
            }
            
            if metadata:
                import json
                # Merge additional metadata (stringified for Pinecone safety, JSON for complex objects)
                for k, v in metadata.items():
                    if isinstance(v, (list, dict)):
                        msg_metadata[f"ext_{k}"] = f"json:{json.dumps(v)}"
                    else:
                        msg_metadata[f"ext_{k}"] = str(v)
            
            # Maintain a state vector for the conversation that tracks recent message IDs
            # ID format for state: state_{conversation_id}
            state_id = f"state_{conversation_id}"
            import json as json_mod
            
            # 1. Fetch current state to append the new message ID
            current_msg_ids = []
            try:
                state_res = self.index.fetch(ids=[state_id], namespace=namespace)
                # Correctly access vectors from FetchResponse object
                if hasattr(state_res, 'vectors') and state_id in state_res.vectors:
                    state_meta = state_res.vectors[state_id].metadata
                    if 'recent_msg_ids' in state_meta:
                        try:
                            current_msg_ids = json_mod.loads(state_meta['recent_msg_ids'])
                        except:
                            current_msg_ids = []
            except Exception as fe:
                print(f"[Pinecone] Warning: Could not fetch state vector: {fe}")
            
            # 2. Append new vector_id to the list and keep last 25
            current_msg_ids.append(vector_id)
            if len(current_msg_ids) > 25: 
                current_msg_ids = current_msg_ids[-25:]
                
            # 3. Upsert BOTH the actual message and the state vector
            state_vector = {
                'id': state_id,
                # Pinecone rejects all-zero vectors; use a tiny marker value
                'values': [0.1] * len(embeddings[0]), 
                'metadata': {
                    'type': 'conversation_state',
                    'conversation_id': int(conversation_id),
                    'recent_msg_ids': json_mod.dumps(current_msg_ids)
                }
            }
            
            self.index.upsert(
                vectors=[{
                    'id': vector_id,
                    'values': embeddings[0],
                    'metadata': msg_metadata
                }, state_vector],
                namespace=namespace
            )
            return True
        except Exception as e:
            print(f"[Pinecone] Chat upsert failed: {e}")
            return False

    def _parse_messages_from_matches(self, matches: List[Dict], limit: int) -> List[Dict[str, Any]]:
        """Helper to safely parse Pinecone matches back into message dicts."""
        messages = []
        import json
        for match in matches:
            meta = match.get('metadata', {})
            ext_metadata = {}
            for k, v in meta.items():
                if k.startswith('ext_'):
                    key = k.replace('ext_', '')
                    val = v
                    if isinstance(v, str) and v.startswith('json:'):
                        try:
                            val = json.loads(v[5:])
                        except:
                            pass
                    ext_metadata[key] = val
            
            messages.append({
                "role": meta.get('role'),
                "content": meta.get('content'),
                "timestamp": float(meta.get('timestamp', 0)),
                "metadata": ext_metadata
            })
        
        # Sort by timestamp ascending
        messages.sort(key=lambda x: x['timestamp'])
        
        # Return only the most recent 'limit' messages
        return messages[-limit:]

    def get_chat_history(self, client_id: str, conversation_id: int, limit: int = 10, namespace_prefix: str = "") -> List[Dict[str, Any]]:
        """Retrieve recent chat history using strongly consistent fetch or metadata filtering fallback."""
        if not self.enabled:
            return []
            
        try:
            namespace = f"{namespace_prefix}{client_id}_history"
            
            # --- STRONGLY CONSISTENT FETCH (Instant Retrieval) ---
            # Try to fetch the exact message IDs stored in the state pointer to avoid 
            # Pinecone's 5s indexing lag on .query()
            state_id = f"state_{conversation_id}"
            try:
                state_res = self.index.fetch(ids=[state_id], namespace=namespace)
                if hasattr(state_res, 'vectors') and state_id in state_res.vectors:
                    state_meta = state_res.vectors[state_id].metadata
                    if 'recent_msg_ids' in state_meta:
                        import json as json_mod
                        msg_ids_to_fetch = json_mod.loads(state_meta['recent_msg_ids'])
                        print(f"[Pinecone] Fast fetch: Found {len(msg_ids_to_fetch)} IDs via state pointer.")
                        
                        if msg_ids_to_fetch:
                            data_res = self.index.fetch(ids=msg_ids_to_fetch, namespace=namespace)
                            if hasattr(data_res, 'vectors'):
                                matches = []
                                # Keep chronological order!
                                for m_id in msg_ids_to_fetch:
                                    if m_id in data_res.vectors:
                                        m_vec = data_res.vectors[m_id]
                                        matches.append({'metadata': m_vec.metadata})
                                
                                return self._parse_messages_from_matches(matches, limit=limit)
            except Exception as fetch_err:
                print(f"[Pinecone] Fast fetch failed, falling back to query. Error: {fetch_err}")
                
            # --- FALLBACK: EVENTUAL CONSISTENCY QUERY ---
            # Use 1024 to match your Pinecone index dimension
            dummy_vector = [0.1] * 1024 
            
            results = self.index.query(
                vector=dummy_vector,
                filter={
                    "conversation_id": {"$eq": int(conversation_id)},
                    "type": {"$eq": "chat_message"}
                },
                namespace=namespace,
                top_k=max(limit * 2, 50),
                include_metadata=True
            )
            
            matches = results.get('matches', [])
            return self._parse_messages_from_matches(matches, limit=limit)
            
        except Exception as e:
            print(f"[Pinecone] Chat history retrieval failed: {e}")
            import traceback
            traceback.print_exc()
            return []


pinecone_storage = PineconeStorage()
