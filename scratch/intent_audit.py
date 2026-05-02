
import unittest
from unittest.mock import MagicMock, patch
import os
import sys

# Add the project directory to sys.path
sys.path.append(os.path.abspath('.'))

# Mock pinecone to avoid orjson dependency issue
sys.modules['pinecone'] = MagicMock()
sys.modules['pinecone_storage'] = MagicMock()

from chat_controller import ChatController

class IntentAudit(unittest.TestCase):
    def setUp(self):
        self.controller = ChatController()
        # Mock memory to keep it isolated
        self.controller.memory = MagicMock()
        # Mock adapter creation
        self.mock_adapter = MagicMock()
        
    def test_greeting_intent(self):
        print("\n--- Testing GREETING ---")
        with patch.object(self.controller, '_detect_intent_with_ai', return_value=('greeting', {'total_tokens': 10})):
            res = self.controller.chat("client1", "user1", "Hello there!")
            print(f"Response: {res['answer']}")
            self.assertTrue(res['success'])
            self.assertIn("Hey there", res['answer'])

    def test_availability_id_intent(self):
        print("\n--- Testing AVAILABILITY (ID) ---")
        # Simulate ID detection correctly
        with patch.object(self.controller, '_detect_intent_with_ai', return_value=('check_availability', {'total_tokens': 10})):
            with patch('ecommerce_tools.EcommerceTools.create_adapter', return_value=self.mock_adapter):
                self.mock_adapter.get_product.return_value = {"id": "362301485286", "title": "Test Shirt", "price": "20.00"}
                with patch('ecommerce_tools.EcommerceTools.check_availability', return_value={"success": True, "in_stock": True}):
                    res = self.controller.chat("client1", "user1", "362301485286 available?")
                    print(f"Response: {res['answer']}")
                    self.assertIn("Test Shirt", res['answer'])
                    self.assertIn("In Stock", res['answer'])

    def test_availability_rag_intent(self):
        print("\n--- Testing AVAILABILITY (RAG/Descriptive) ---")
        # This tests the "black t shirt available" case
        with patch.object(self.controller, '_detect_intent_with_ai', return_value=('check_availability', {'total_tokens': 10})):
            mock_rag = MagicMock()
            mock_rag.answer_question.return_value = {
                "answer": "Yes, our Black T-Shirt is in stock!",
                "sources": [{"product": "Black T-Shirt", "url": "http://test.com"}],
                "usage": {"total_tokens": 50}
            }
            with patch.object(self.controller, '_load_rag_agent', return_value=mock_rag):
                res = self.controller.chat("client1", "user1", "black t shirt available?")
                print(f"Response: {res['answer']}")
                self.assertIn("stock", res['answer'].lower())

    def test_selection_logic_safe_keys(self):
        print("\n--- Testing SELECTION (Memory Key Safety) ---")
        # Ensure 'product' vs 'title' fix works
        pending = [{"product": "Memory Product", "price": "50.00", "id": "999"}]
        res = self.controller._handle_product_selection("conv1", "1", pending, "client1")
        print(f"Response: {res['answer']}")
        self.assertIn("Memory Product", res['answer'])
        self.assertNotIn("KeyError", str(res))

    def test_store_inquiry_intent(self):
        print("\n--- Testing STORE_INQUIRY (Category Grouping) ---")
        with patch.object(self.controller, '_detect_intent_with_ai', return_value=('store_inquiry', {'total_tokens': 10})):
            mock_rag = MagicMock()
            mock_rag.answer_question.return_value = {
                "answer": "Welcome! Here is a summary of what we have:\n\n👕 T-Shirts — 42 items\n👟 Shoes — 5 items",
                "sources": [{"product": "Product A"}, {"product": "Product B"}],
                "usage": {"total_tokens": 50}
            }
            with patch.object(self.controller, '_load_rag_agent', return_value=mock_rag):
                res = self.controller.chat("client1", "user1", "what products do you have?")
                print(f"Response: {res['answer']}")
                self.assertIn("T-Shirts", res['answer'])
                self.assertIn("42 items", res['answer'])
                self.assertNotIn("Product A", res['answer']) # Should not list individual names

    def test_handoff_intent(self):
        print("\n--- Testing HANDOFF (Purpose filtering) ---")
        with patch.object(self.controller, '_detect_intent_with_ai', return_value=('handover_to_agent', {'total_tokens': 10})):
             res = self.controller.chat("client1", "user1", "I want to talk to a person")
             print("Handoff Response RECEIVED")
             self.assertIn("purpose", res['answer']) # Should ask for purpose first

if __name__ == "__main__":
    unittest.main()
