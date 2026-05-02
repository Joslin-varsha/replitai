
import unittest
from unittest.mock import MagicMock, patch
import os
import sys

# Add the project directory to sys.path
sys.path.append(os.path.abspath('.'))

from chat_controller import ChatController

class TestReproduceIssue(unittest.TestCase):
    def setUp(self):
        self.controller = ChatController()
        # Mock dependencies to avoid external calls
        self.controller.memory = MagicMock()
        self.controller.config_manager = MagicMock()
        self.controller._detect_intent_with_ai = MagicMock()
        self.controller._load_rag_agent = MagicMock()
        self.controller._get_merged_config = MagicMock()
        
    def test_reproduce_title_error_in_selection(self):
        """Test if _handle_product_selection crashes when 'title' is missing but 'product' exists."""
        # Setup case where memory has products with 'product' key instead of 'title'
        pending_products = [
            {"product": "Test Product", "price": "100", "id": "123"}
        ]
        
        try:
            res = self.controller._handle_product_selection(
                conversation_id=1,
                message="1",
                pending_products=pending_products,
                client_id="client1"
            )
            print("Selection result SUCCESS (no KeyError)")
        except KeyError as e:
            print(f"FAILED: RAISED KEYERROR: {e}")
            raise e

    @patch('chat_controller.re.search')
    def test_reproduce_title_error_in_id_search(self, mock_re):
        """Test if check_availability crashes on direct ID lookup."""
        mock_re.return_value = MagicMock(group=lambda x: "362301485286")
        
        self.controller.config_manager.get_config.return_value = {
            "platform": "shopify",
            "platform_credentials": {"store_name": "test"}
        }
        self.controller._detect_intent_with_ai.return_value = ("check_availability", {"total_tokens": 0})
        
        # Mock adapter
        mock_adapter = MagicMock()
        # Simulate adapter returning product with 'product' name but maybe something else missing
        mock_adapter.get_product.return_value = {"id": "1", "name": "Wrong Key"} 
        
        with patch('ecommerce_tools.EcommerceTools.create_adapter', return_value=mock_adapter):
            with patch('ecommerce_tools.EcommerceTools.check_availability') as mock_avail:
                mock_avail.return_value = {"success": True, "in_stock": True}
                
                # Check line 218: product_title = product_data.get("title") if product_data else f"ID {product_id}"
                # This is safe. So where is the 'title' error in ID search?
                
                # Wait, what if total_usage calculation?
                self.controller._calculate_total_cost = MagicMock(return_value=0.0)
                
                try:
                    res = self.controller.chat("client1", "user1", "362301485286 available?")
                    print("ID search result:", res)
                except KeyError as e:
                    print(f"RAISED KEYERROR in ID search: {e}")

if __name__ == "__main__":
    unittest.main()
