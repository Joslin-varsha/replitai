"""
WhatsApp Handler Module
Handles WhatsApp Business API integration.
"""

import requests
from typing import Dict, Optional
import os


class WhatsAppHandler:
    """Handles WhatsApp Business API interactions."""
    
    def __init__(
        self,
        access_token: Optional[str] = None,
        phone_number_id: Optional[str] = None,
        verify_token: Optional[str] = None
    ):
        """
        Initialize WhatsApp handler.
        
        Args:
            access_token: WhatsApp Business API access token
            phone_number_id: WhatsApp phone number ID
            verify_token: Webhook verification token
        """
        self.access_token = access_token or os.getenv("WHATSAPP_ACCESS_TOKEN")
        self.phone_number_id = phone_number_id or os.getenv("WHATSAPP_PHONE_NUMBER_ID")
        self.verify_token = verify_token or os.getenv("WHATSAPP_VERIFY_TOKEN", "whatsapp_chatbot_verify")
        self.api_url = f"https://graph.facebook.com/v18.0/{self.phone_number_id}/messages"
    
    def send_message(self, to: str, message: str) -> bool:
        """
        Send a WhatsApp message.
        
        Args:
            to: Recipient's WhatsApp number
            message: Message text to send
            
        Returns:
            True if successful
        """
        if not self.access_token or not self.phone_number_id:
            print("WhatsApp credentials not configured")
            return False
        
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": message}
        }
        
        try:
            response = requests.post(self.api_url, json=payload, headers=headers)
            response.raise_for_status()
            print(f"Message sent to {to}")
            return True
        except Exception as e:
            print(f"Error sending message: {e}")
            return False
    
    def parse_webhook_message(self, webhook_data: Dict) -> Optional[Dict]:
        """
        Parse incoming webhook message.
        
        Args:
            webhook_data: Webhook payload from WhatsApp
            
        Returns:
            Parsed message data or None
        """
        try:
            entry = webhook_data.get("entry", [])[0]
            changes = entry.get("changes", [])[0]
            value = changes.get("value", {})
            
            if "messages" in value:
                message = value["messages"][0]
                
                return {
                    "from": message.get("from"),
                    "message_id": message.get("id"),
                    "timestamp": message.get("timestamp"),
                    "type": message.get("type"),
                    "text": message.get("text", {}).get("body", "") if message.get("type") == "text" else ""
                }
            
            return None
            
        except Exception as e:
            print(f"Error parsing webhook: {e}")
            return None
    
    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        """
        Verify webhook for WhatsApp setup.
        
        Args:
            mode: Verification mode
            token: Verification token
            challenge: Challenge string
            
        Returns:
            Challenge string if verified, None otherwise
        """
        if mode == "subscribe" and token == self.verify_token:
            print("Webhook verified successfully")
            return challenge
        return None
