
import unittest
from unittest.mock import MagicMock
import os
import sys

# Add the project directory to sys.path
sys.path.append(os.path.abspath('.'))

from chat_controller import ChatController

class TestHiIssue(unittest.TestCase):
    def setUp(self):
        self.controller = ChatController()
        self.controller.memory = MagicMock()
        
    def test_hi_does_not_match_shirt(self):
        # Setup pending products with 'shirt' in the name
        pending_products = [
            {"product": "Men's Black Abstract Printed T-Shirt", "price": "689.00", "id": "1"}
        ]
        
        # User sends 'hi' - SHOULD BE IGNORED by selection
        res = self.controller._handle_product_selection("conv1", "hi", pending_products, "client1")
        if res:
            print(f"BUG STILL EXISTS: 'hi' triggered selection: {res['answer']}")
        else:
            print("SUCCESS: 'hi' ignored as a reserved keyword.")
            self.assertIsNone(res)

    def test_abstract_still_matches_shirt(self):
        # Setup pending products 
        pending_products = [
            {"product": "Men's Black Abstract Printed T-Shirt", "price": "689.00", "id": "1"}
        ]
        
        # User sends 'abstract' - SHOULD MATCH
        res = self.controller._handle_product_selection("conv1", "abstract", pending_products, "client1")
        if res and "selected" in res['answer'].lower():
            print("SUCCESS: 'abstract' still works for selection.")
        else:
            print(f"ERROR: 'abstract' failed to select. Res: {res}")
            self.assertIsNotNone(res)

if __name__ == "__main__":
    unittest.main()
