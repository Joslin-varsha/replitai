"""
Client Manager
Manages client registry and information
Uses MySQL database for storage (AWS RDS)
"""

import json
import os
from typing import Dict, List, Optional, Any
from datetime import datetime
import pymysql
from contextlib import contextmanager


class ClientManager:
    """Manages client information using MySQL database."""
    
    def __init__(self):
        """Initialize client manager with MySQL connection."""
        self.db_config = {
            'host': os.getenv('MYSQL_HOST'),
            'port': int(os.getenv('MYSQL_PORT', 3306)),
            'user': os.getenv('MYSQL_USER'),
            'password': os.getenv('MYSQL_PASSWORD'),
            'database': os.getenv('MYSQL_DATABASE'),
            'charset': 'utf8mb4',
            'cursorclass': pymysql.cursors.DictCursor
        }
        self._test_connection()
    
    def _test_connection(self):
        """Test database connection on startup."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    print(f"✅ MySQL connected: {self.db_config['host']}")
        except Exception as e:
            print(f"⚠️ MySQL connection failed: {e}")
    
    @contextmanager
    def _get_connection(self):
        """Get database connection context manager."""
        conn = pymysql.connect(**self.db_config)
        try:
            yield conn
        finally:
            conn.close()
    
    def get_client(self, client_id: str) -> Optional[Dict]:
        """Get client information by client_id."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT * FROM chatbot_clients WHERE client_id = %s",
                        (client_id,)
                    )
                    row = cursor.fetchone()
                    if row:
                        return self._row_to_client(row)
                    return None
        except Exception as e:
            print(f"Error getting client {client_id}: {e}")
            return None
    
    def _row_to_client(self, row: Dict) -> Dict:
        """Convert database row to client dict format."""
        platform_credentials = {}
        if row.get('platform_credentials'):
            try:
                platform_credentials = json.loads(row['platform_credentials'])
            except:
                pass
        
        return {
            "client_id": row['client_id'],
            "name": row['name'],
            "website_url": row.get('website_url', ''),
            "whatsapp_number": row.get('whatsapp_number', ''),
            "ai_model": row.get('ai_model', 'openai'),
            "platform": row.get('platform', 'meta'),
            "platform_credentials": platform_credentials,
            "status": row.get('status', 'active'),
            "products_trained": row.get('products_trained', 0),
            "last_trained_at": row.get('last_trained_at'),
            "created_at": row.get('created_at'),
            "updated_at": row.get('updated_at'),
            "database_path": f"data/clients/{row['client_id']}/conversations.db"
        }
    
    def add_client(
        self, 
        client_id: str, 
        name: str,
        website_url: str = "",
        whatsapp_number: str = "",
        ai_model: str = "openai",
        platform: str = "meta",
        platform_credentials: Dict[str, str] = None
    ) -> bool:
        """Add a new client to database.
        
        Args:
            client_id: Unique client identifier (e.g., "walmart")
            name: Client business name
            website_url: Client's website
            whatsapp_number: Contact number
            ai_model: AI model to use ("openai" or "gemini")
            platform: Platform type ("shopify", "woocommerce", "meta")
            platform_credentials: Platform-specific credentials (dict)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            creds_json = json.dumps(platform_credentials) if platform_credentials else None
            
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO chatbot_clients 
                        (client_id, name, website_url, whatsapp_number, ai_model, platform, platform_credentials)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                        name = VALUES(name),
                        website_url = VALUES(website_url),
                        whatsapp_number = VALUES(whatsapp_number),
                        ai_model = VALUES(ai_model),
                        platform = VALUES(platform),
                        platform_credentials = VALUES(platform_credentials)
                    """, (client_id, name, website_url, whatsapp_number, ai_model, platform, creds_json))
                conn.commit()
            
            os.makedirs(f"data/clients/{client_id}", exist_ok=True)
            print(f"✅ Client '{client_id}' added to MySQL")
            return True
        except Exception as e:
            print(f"Error adding client: {e}")
            return False
    
    def update_client(self, client_id: str, **kwargs) -> bool:
        """Update client fields.
        
        Args:
            client_id: Client to update
            **kwargs: Fields to update (name, website_url, ai_model, platform, etc.)
        
        Returns:
            True if successful
        """
        if not kwargs:
            return True
            
        try:
            allowed_fields = ['name', 'website_url', 'whatsapp_number', 'ai_model', 
                            'platform', 'platform_credentials', 'status', 'products_trained']
            
            updates = []
            values = []
            for key, value in kwargs.items():
                if key in allowed_fields:
                    if key == 'platform_credentials' and isinstance(value, dict):
                        value = json.dumps(value)
                    updates.append(f"{key} = %s")
                    values.append(value)
            
            if not updates:
                return True
            
            values.append(client_id)
            
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    sql = f"UPDATE chatbot_clients SET {', '.join(updates)} WHERE client_id = %s"
                    cursor.execute(sql, values)
                conn.commit()
            
            return True
        except Exception as e:
            print(f"Error updating client {client_id}: {e}")
            return False
    
    def remove_client(self, client_id: str) -> bool:
        """Remove client from database.
        
        Args:
            client_id: Client to remove
        
        Returns:
            True if successful
        
        Note:
            Database file data/clients/{client_id}/conversations.db is NOT deleted
        """
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM chatbot_clients WHERE client_id = %s",
                        (client_id,)
                    )
                conn.commit()
            print(f"✅ Client '{client_id}' removed from MySQL")
            return True
        except Exception as e:
            print(f"Error removing client: {e}")
            return False
    
    def list_clients(self) -> List[Dict]:
        """List all clients with full information."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT * FROM chatbot_clients ORDER BY created_at DESC")
                    rows = cursor.fetchall()
                    return [self._row_to_client(row) for row in rows]
        except Exception as e:
            print(f"Error listing clients: {e}")
            return []
    
    def client_exists(self, client_id: str) -> bool:
        """Check if client is registered."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT 1 FROM chatbot_clients WHERE client_id = %s",
                        (client_id,)
                    )
                    return cursor.fetchone() is not None
        except Exception as e:
            print(f"Error checking client: {e}")
            return False
    
    def update_last_crawled(self, client_id: str, timestamp: str = None) -> bool:
        """Update last crawled timestamp for a client."""
        try:
            ts = timestamp or datetime.now().isoformat()
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "UPDATE chatbot_clients SET last_trained_at = %s WHERE client_id = %s",
                        (ts, client_id)
                    )
                conn.commit()
            return True
        except Exception as e:
            print(f"Error updating last_crawled: {e}")
            return False
    
    def update_training_status(self, client_id: str, products_count: int) -> bool:
        """Update training status after successful training."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """UPDATE chatbot_clients 
                           SET products_trained = %s, last_trained_at = NOW() 
                           WHERE client_id = %s""",
                        (products_count, client_id)
                    )
                conn.commit()
            return True
        except Exception as e:
            print(f"Error updating training status: {e}")
            return False
    
    def get_database_path(self, client_id: str) -> str:
        """Get database path for a client's conversations."""
        return f"data/clients/{client_id}/conversations.db"
    
    def get_all_client_ids(self) -> List[str]:
        """Get list of all registered client IDs."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT client_id FROM chatbot_clients")
                    rows = cursor.fetchall()
                    return [row['client_id'] for row in rows]
        except Exception as e:
            print(f"Error getting client IDs: {e}")
            return []
    
    def get_clients_by_platform(self, platform: str) -> List[Dict]:
        """Get all clients for a specific platform."""
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "SELECT * FROM chatbot_clients WHERE platform = %s",
                        (platform,)
                    )
                    rows = cursor.fetchall()
                    return [self._row_to_client(row) for row in rows]
        except Exception as e:
            print(f"Error getting clients by platform: {e}")
            return []
    
    def migrate_from_json(self, json_path: str = "data/clients.json") -> int:
        """Migrate existing clients from JSON file to MySQL.
        
        Args:
            json_path: Path to existing clients.json file
            
        Returns:
            Number of clients migrated
        """
        if not os.path.exists(json_path):
            print(f"No JSON file found at {json_path}")
            return 0
        
        try:
            with open(json_path, 'r') as f:
                clients = json.load(f)
            
            migrated = 0
            for client_id, data in clients.items():
                success = self.add_client(
                    client_id=client_id,
                    name=data.get('name', client_id),
                    website_url=data.get('website_url', ''),
                    whatsapp_number=data.get('whatsapp_number', ''),
                    ai_model=data.get('ai_model', 'openai'),
                    platform=data.get('platform', 'meta'),
                    platform_credentials=data.get('platform_credentials')
                )
                if success:
                    migrated += 1
            
            print(f"✅ Migrated {migrated}/{len(clients)} clients from JSON to MySQL")
            return migrated
        except Exception as e:
            print(f"Error migrating from JSON: {e}")
            return 0
