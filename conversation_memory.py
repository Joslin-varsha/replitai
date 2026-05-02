"""
Conversation Memory System
Stores and retrieves chat history for multi-turn conversations
Supports local SQLite (development) and Cloud Pinecone (production) stores.
"""

import sqlite3
import json
import os
import time
from typing import List, Dict, Optional, Any, Protocol
from pinecone_storage import pinecone_storage

# Interface for memory storage providers
class MemoryStore(Protocol):
    def get_or_create_conversation(self, client_id: str, user_id: str) -> int: ...
    def add_message(self, conversation_id: int, role: str, content: str, metadata: Optional[Dict], client_id: str): ...
    def get_conversation_history(self, conversation_id: int, limit: int, client_id: str) -> List[Dict[str, Any]]: ...
    def update_conversation_summary(self, conversation_id: int, summary: str, last_intent: Optional[str], client_id: str): ...
    def store_pending_products(self, conversation_id: int, products: List[Dict[str, Any]], client_id: str): ...
    def get_pending_products(self, conversation_id: int, client_id: str) -> Optional[List[Dict[str, Any]]]: ...
    def clear_pending_products(self, conversation_id: int, client_id: str): ...
    def get_user_context(self, client_id: str, user_id: str) -> Dict[str, Any]: ...


class SQLiteMemoryStore:
    """Local storage using SQLite."""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path
    
    def _get_db_path(self, client_id: str = None) -> str:
        if self.db_path: return self.db_path
        if client_id: return f"data/clients/{client_id}/conversations.db"
        return "data/conversations.db"

    def _init_db(self, client_id: str = None):
        db_path = self._get_db_path(client_id)
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                summary TEXT,
                last_intent TEXT,
                UNIQUE(client_id, user_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        """)
        conn.commit()
        conn.close()

    def get_or_create_conversation(self, client_id: str, user_id: str) -> int:
        self._init_db(client_id)
        db_path = self._get_db_path(client_id)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM conversations WHERE client_id = ? AND user_id = ?", (client_id, user_id))
        result = cursor.fetchone()
        if result:
            conv_id = result[0]
            cursor.execute("UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (conv_id,))
        else:
            cursor.execute("INSERT INTO conversations (client_id, user_id) VALUES (?, ?)", (client_id, user_id))
            conv_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return conv_id

    def add_message(self, conversation_id: int, role: str, content: str, metadata: Optional[Dict] = None, client_id: str = None):
        self._init_db(client_id)
        db_path = self._get_db_path(client_id)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO messages (conversation_id, role, content, metadata) VALUES (?, ?, ?, ?)",
                      (conversation_id, role, content, json.dumps(metadata) if metadata else None))
        conn.commit()
        conn.close()

    def get_conversation_history(self, conversation_id: int, limit: int = 10, client_id: str = None) -> List[Dict[str, Any]]:
        self._init_db(client_id)
        db_path = self._get_db_path(client_id)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT role, content, metadata FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?", (conversation_id, limit))
        messages = []
        for row in cursor.fetchall():
            messages.append({"role": row[0], "content": row[1], "metadata": json.loads(row[2]) if row[2] else {}})
        conn.close()
        return list(reversed(messages))

    def update_conversation_summary(self, conversation_id: int, summary: str, last_intent: Optional[str] = None, client_id: str = None):
        self._init_db(client_id)
        conn = sqlite3.connect(self._get_db_path(client_id))
        cursor = conn.cursor()
        cursor.execute("UPDATE conversations SET summary = ?, last_intent = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (summary, last_intent, conversation_id))
        conn.commit()
        conn.close()

    def store_pending_products(self, conversation_id: int, products: List[Dict[str, Any]], client_id: str = None):
        self.update_conversation_summary(conversation_id, None, json.dumps({"type": "pending_product_selection", "products": products}), client_id)

    def get_pending_products(self, conversation_id: int, client_id: str = None) -> Optional[List[Dict[str, Any]]]:
        conn = sqlite3.connect(self._get_db_path(client_id))
        cursor = conn.cursor()
        cursor.execute("SELECT last_intent FROM conversations WHERE id = ?", (conversation_id,))
        result = cursor.fetchone()
        conn.close()
        if result and result[0]:
            try:
                data = json.loads(result[0])
                if data.get("type") == "pending_product_selection": return data.get("products")
            except: pass
        return None

    def clear_pending_products(self, conversation_id: int, client_id: str = None):
        self.update_conversation_summary(conversation_id, None, None, client_id)

    def get_user_context(self, client_id: str, user_id: str) -> Dict[str, Any]:
        conv_id = self.get_or_create_conversation(client_id, user_id)
        conn = sqlite3.connect(self._get_db_path(client_id))
        cursor = conn.cursor()
        cursor.execute("SELECT summary, last_intent FROM conversations WHERE id = ?", (conv_id,))
        summary_data = cursor.fetchone()
        conn.close()
        history = self.get_conversation_history(conv_id, limit=20, client_id=client_id)
        return {
            "conversation_id": conv_id,
            "summary": summary_data[0] if summary_data else None,
            "last_intent": summary_data[1] if summary_data else None,
            "recent_messages": history
        }


class PineconeMemoryStore:
    """Cloud storage using Pinecone namespaces."""
    
    def __init__(self, namespace_prefix: str = ""):
        self.namespace_prefix = namespace_prefix or os.getenv("PINECONE_HISTORY_NAMESPACE_PREFIX", "")

    def get_or_create_conversation(self, client_id: str, user_id: str) -> int:
        """For Pinecone, we use a hash of user_id as conversation_id."""
        import hashlib
        # Convert user_id string to a positive integer ID
        return int(hashlib.md5(user_id.encode()).hexdigest(), 16) % (10**9)

    def add_message(self, conversation_id: int, role: str, content: str, metadata: Optional[Dict] = None, client_id: str = None):
        # We need user_id to store in Pinecone effectively, but conversation_id is usually derived from user_id here.
        # In this multi-tenant system, api.py passes user_id to ChatController.
        # However, ChatController calls add_message(conversation_id, role, content, client_id).
        # To fix this without changing all callers, we store the user_id in the 'metadata' or 'client_id' 
        # or we accept that conversation_id is our unique field.
        # For this implementation, we'll use conversation_id as the primary filter.
        pinecone_storage.upsert_chat_message(
            client_id=client_id,
            user_id=str(conversation_id), # Using conv_id as user identifier for consistency
            conversation_id=conversation_id,
            role=role,
            content=content,
            metadata=metadata,
            namespace_prefix=self.namespace_prefix
        )

    def get_conversation_history(self, conversation_id: int, limit: int = 10, client_id: str = None) -> List[Dict[str, Any]]:
        return pinecone_storage.get_chat_history(
            client_id=client_id,
            conversation_id=conversation_id,
            limit=limit,
            namespace_prefix=self.namespace_prefix
        )

    def update_conversation_summary(self, conversation_id: int, summary: str, last_intent: Optional[str] = None, client_id: str = None):
        """Summaries are stored as special records in the history namespace."""
        pinecone_storage.upsert_chat_message(
            client_id=client_id,
            user_id=str(conversation_id),
            conversation_id=conversation_id,
            role="system_summary",
            content=summary or "",
            metadata={"last_intent": last_intent, "is_summary": True},
            namespace_prefix=self.namespace_prefix
        )

    def store_pending_products(self, conversation_id: int, products: List[Dict[str, Any]], client_id: str = None):
        # Trim products to essential fields to prevent Pinecone 40KB metadata limit errors
        trimmed = []
        for p in (products or []):
            trimmed.append({
                "id": p.get("id"),
                "product": p.get("product", p.get("title", "Unknown")),
                "title": p.get("title", p.get("product", "Unknown")),
                "price": p.get("price"),
                "url": p.get("url"),
                "variant": p.get("variant", "Default"),
                "image": p.get("image", p.get("image_url"))
            })
        self.update_conversation_summary(conversation_id, "", json.dumps({"type": "pending_product_selection", "products": trimmed}), client_id)

    def get_pending_products(self, conversation_id: int, client_id: str = None) -> Optional[List[Dict[str, Any]]]:
        history = pinecone_storage.get_chat_history(client_id, conversation_id, limit=5, namespace_prefix=self.namespace_prefix)
        # Look for the last 'system_summary' message that has pending product data
        for msg in reversed(history):
            if msg.get("role") == "system_summary":
                try:
                    meta = msg.get("metadata", {})
                    last_intent = meta.get("last_intent")
                    if last_intent:
                        data = json.loads(last_intent)
                        if data.get("type") == "pending_product_selection": return data.get("products")
                except: pass
        return None

    def clear_pending_products(self, conversation_id: int, client_id: str = None):
        self.update_conversation_summary(conversation_id, None, None, client_id)

    def get_user_context(self, client_id: str, user_id: str) -> Dict[str, Any]:
        conv_id = self.get_or_create_conversation(client_id, user_id)
        history = self.get_conversation_history(conv_id, limit=20, client_id=client_id)
        
        # Extract summary and intent from history
        summary = None
        last_intent = None
        for msg in reversed(history):
            if msg.get("role") == "system_summary":
                summary = msg.get("content")
                last_intent = msg.get("metadata", {}).get("last_intent")
                break
                
        # Filter out system messages from history sent to LLM
        # NEW: Safety check for types (prevents AttributeError: 'str' object has no attribute 'get')
        clean_history = [m for m in history if isinstance(m, dict) and m.get("role") in ["user", "assistant"]]
        
        return {
            "conversation_id": conv_id,
            "summary": summary,
            "last_intent": last_intent,
            "recent_messages": clean_history
        }


class ConversationMemory:
    """Main interface for conversation memory, delegates to selected storage backend."""
    
    def __init__(self, db_path: str = None):
        memory_type = os.getenv("MEMORY_TYPE", "local").lower()
        print(f"[Memory] Initializing with type: {memory_type}")
        
        if memory_type == "pinecone" and pinecone_storage.enabled:
            self.store = PineconeMemoryStore()
        else:
            if memory_type == "pinecone":
                print("[Memory] WARNING: Pinecone requested but not enabled. Falling back to local.")
            self.store = SQLiteMemoryStore(db_path)

    def get_or_create_conversation(self, client_id: str, user_id: str) -> int:
        return self.store.get_or_create_conversation(client_id, user_id)

    def add_message(self, conversation_id: int, role: str, content: str, metadata: Optional[Dict] = None, client_id: str = None):
        self.store.add_message(conversation_id, role, content, metadata, client_id)

    def get_conversation_history(self, conversation_id: int, limit: int = 10, client_id: str = None) -> List[Dict[str, Any]]:
        return self.store.get_conversation_history(conversation_id, limit, client_id)

    def update_conversation_summary(self, conversation_id: int, summary: str, last_intent: Optional[str] = None, client_id: str = None):
        self.store.update_conversation_summary(conversation_id, summary, last_intent, client_id)

    def store_pending_products(self, conversation_id: int, products: List[Dict[str, Any]], client_id: str = None):
        self.store.store_pending_products(conversation_id, products, client_id)

    def get_pending_products(self, conversation_id: int, client_id: str = None) -> Optional[List[Dict[str, Any]]]:
        return self.store.get_pending_products(conversation_id, client_id)

    def clear_pending_products(self, conversation_id: int, client_id: str = None):
        self.store.clear_pending_products(conversation_id, client_id)

    def get_user_context(self, client_id: str, user_id: str) -> Dict[str, Any]:
        return self.store.get_user_context(client_id, user_id)

    def log_tool_execution(self, conversation_id: int, tool_name: str, arguments: Dict, result: Any, success: bool = True, client_id: str = None):
        # Tools are logged as special system messages in Pinecone or Tool table in SQLite
        if isinstance(self.store, SQLiteMemoryStore):
            db_path = self.store._get_db_path(client_id)
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("CREATE TABLE IF NOT EXISTS tool_executions (id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id INTEGER, tool_name TEXT, arguments TEXT, result TEXT, success INTEGER, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
            cursor.execute("INSERT INTO tool_executions (conversation_id, tool_name, arguments, result, success) VALUES (?, ?, ?, ?, ?)",
                          (conversation_id, tool_name, json.dumps(arguments), json.dumps(result) if result else None, 1 if success else 0))
            conn.commit()
            conn.close()
        # Pinecone doesn't strictly need tool execution logs for context, but we could add them if needed.

    def clear_conversation(self, client_id: str, user_id: str):
        if isinstance(self.store, SQLiteMemoryStore):
            db_path = self.store._get_db_path(client_id)
            if os.path.exists(db_path):
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT id FROM conversations WHERE client_id = ? AND user_id = ?", (client_id, user_id))
                res = cursor.fetchone()
                if res:
                    cid = res[0]
                    cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (cid,))
                    cursor.execute("DELETE FROM tool_executions WHERE conversation_id = ?", (cid,))
                    cursor.execute("DELETE FROM conversations WHERE id = ?", (cid,))
                conn.commit()
                conn.close()
        # Pinecone uses TTL or manual namespace deletion which is handled separately.
