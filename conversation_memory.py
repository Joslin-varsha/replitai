"""
Conversation Memory System
Stores and retrieves chat history for multi-turn conversations
"""

import sqlite3
import json
from typing import List, Dict, Optional, Any
from datetime import datetime
import os


class ConversationMemory:
    """Manages conversation history for all clients and users."""
    
    def __init__(self, db_path: str = "data/conversations.db"):
        """Initialize conversation memory with SQLite database."""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Conversations table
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
        
        # Messages table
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
        
        # Tool executions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tool_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                tool_name TEXT NOT NULL,
                arguments TEXT NOT NULL,
                result TEXT,
                success INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        """)
        
        conn.commit()
        conn.close()
    
    def get_or_create_conversation(self, client_id: str, user_id: str) -> int:
        """Get existing conversation or create new one."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id FROM conversations WHERE client_id = ? AND user_id = ?",
            (client_id, user_id)
        )
        result = cursor.fetchone()
        
        if result:
            conv_id = result[0]
            # Update timestamp
            cursor.execute(
                "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (conv_id,)
            )
        else:
            cursor.execute(
                "INSERT INTO conversations (client_id, user_id) VALUES (?, ?)",
                (client_id, user_id)
            )
            conv_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        return conv_id
    
    def add_message(
        self,
        conversation_id: int,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ):
        """Add a message to conversation."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "INSERT INTO messages (conversation_id, role, content, metadata) VALUES (?, ?, ?, ?)",
            (conversation_id, role, content, json.dumps(metadata) if metadata else None)
        )
        
        conn.commit()
        conn.close()
    
    def get_conversation_history(
        self,
        conversation_id: int,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recent messages from conversation."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            """
            SELECT role, content, metadata, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (conversation_id, limit)
        )
        
        messages = []
        for row in cursor.fetchall():
            messages.append({
                "role": row[0],
                "content": row[1],
                "metadata": json.loads(row[2]) if row[2] else {},
                "timestamp": row[3]
            })
        
        conn.close()
        return list(reversed(messages))
    
    def update_conversation_summary(
        self,
        conversation_id: int,
        summary: str,
        last_intent: Optional[str] = None
    ):
        """Update conversation summary and last detected intent."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE conversations SET summary = ?, last_intent = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (summary, last_intent, conversation_id)
        )
        
        conn.commit()
        conn.close()
    
    def store_pending_products(
        self,
        conversation_id: int,
        products: List[Dict[str, Any]]
    ):
        """Store pending product selections for user to choose from."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE conversations SET last_intent = ? WHERE id = ?",
            (json.dumps({"type": "pending_product_selection", "products": products}), conversation_id)
        )
        
        conn.commit()
        conn.close()
    
    def get_pending_products(self, conversation_id: int) -> Optional[List[Dict[str, Any]]]:
        """Get pending product selections if any."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT last_intent FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0]:
            try:
                intent_data = json.loads(result[0])
                if intent_data.get("type") == "pending_product_selection":
                    return intent_data.get("products", [])
            except:
                pass
        return None
    
    def clear_pending_products(self, conversation_id: int):
        """Clear pending product selections."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE conversations SET last_intent = NULL WHERE id = ?",
            (conversation_id,)
        )
        
        conn.commit()
        conn.close()
    
    def log_tool_execution(
        self,
        conversation_id: int,
        tool_name: str,
        arguments: Dict,
        result: Any,
        success: bool = True
    ):
        """Log tool execution for audit and debugging."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            """
            INSERT INTO tool_executions
            (conversation_id, tool_name, arguments, result, success)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                conversation_id,
                tool_name,
                json.dumps(arguments),
                json.dumps(result) if result else None,
                1 if success else 0
            )
        )
        
        conn.commit()
        conn.close()
    
    def get_user_context(self, client_id: str, user_id: str) -> Dict[str, Any]:
        """Get full user context including summary and recent history."""
        conv_id = self.get_or_create_conversation(client_id, user_id)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT summary, last_intent FROM conversations WHERE id = ?",
            (conv_id,)
        )
        summary_data = cursor.fetchone()
        conn.close()
        
        history = self.get_conversation_history(conv_id, limit=10)
        
        return {
            "conversation_id": conv_id,
            "summary": summary_data[0] if summary_data else None,
            "last_intent": summary_data[1] if summary_data else None,
            "recent_messages": history
        }
    
    def clear_conversation(self, client_id: str, user_id: str):
        """Clear conversation history for a user."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT id FROM conversations WHERE client_id = ? AND user_id = ?",
            (client_id, user_id)
        )
        result = cursor.fetchone()
        
        if result:
            conv_id = result[0]
            cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
            cursor.execute("DELETE FROM tool_executions WHERE conversation_id = ?", (conv_id,))
            cursor.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        
        conn.commit()
        conn.close()
    
    def store_order_cart(self, conversation_id: int, cart_items: List[Dict]):
        """Store order cart with multiple products."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE conversations SET last_intent = ? WHERE id = ?",
            (json.dumps({"cart": cart_items, "cart_state": "collecting"}), conversation_id)
        )
        
        conn.commit()
        conn.close()
    
    def get_order_cart(self, conversation_id: int) -> Optional[Dict]:
        """Get current order cart."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT last_intent FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        result = cursor.fetchone()
        conn.close()
        
        if result and result[0]:
            try:
                intent_data = json.loads(result[0])
                if isinstance(intent_data, dict) and "cart" in intent_data:
                    return intent_data
            except:
                pass
        return None
    
    def update_cart_item(self, conversation_id: int, item_index: int, updates: Dict):
        """Update details for a specific cart item."""
        cart_data = self.get_order_cart(conversation_id)
        if cart_data and "cart" in cart_data:
            if 0 <= item_index < len(cart_data["cart"]):
                cart_data["cart"][item_index].update(updates)
                self.store_order_cart(conversation_id, cart_data["cart"])
    
    def clear_cart(self, conversation_id: int):
        """Clear order cart."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "UPDATE conversations SET last_intent = NULL WHERE id = ?",
            (conversation_id,)
        )
        
        conn.commit()
        conn.close()
