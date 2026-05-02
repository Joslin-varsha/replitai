
import os
import sys
sys.path.append('.')
from ai_agent import OpenAIAgent
from unittest.mock import MagicMock

def test_unavailable_product_pivot():
    print("Testing Unavailable Product Pivot...")
    
    # 1. Mock products (all T-shirts)
    docs = [
        MagicMock(page_content="Product: Red T-Shirt\nPrice: $20\nAvailability: in stock", metadata={"product": "Red T-Shirt", "price": "$20", "url": "https://example.com/red-t"}),
        MagicMock(page_content="Product: Blue T-Shirt\nPrice: $25\nAvailability: in stock", metadata={"product": "Blue T-Shirt", "price": "$25", "url": "https://example.com/blue-t"})
    ]
    
    # 2. Mock vector store
    mock_vs = MagicMock()
    mock_vs.max_marginal_relevance_search = MagicMock(return_value=docs)
    
    agent = OpenAIAgent()
    agent.vector_store = mock_vs
    
    # CASE: User asks for "shoes" (which are NOT in the docs)
    question = "Do you have any shoes?"
    intent = "search_by_attribute"
    
    print(f"\nSearching for: '{question}'")
    result = agent.answer_question(question, intent=intent, conversation_history=[])
    
    print(f"Answer: {result['answer']}")
    print(f"Sources: {result['sources']}")
    
    # VERIFICATION
    if len(result['sources']) == 0:
        print("\n✅ SUCCESS: No unrelated sources were returned for 'shoes'.")
    else:
        print("\n❌ FAILED: Unrelated sources were still returned!")
        
    if "t-shirt" in result['answer'].lower() or "shirt" in result['answer'].lower():
        print("✅ SUCCESS: The bot pivoted and suggested alternatives (T-shirts/Shirts).")
    else:
        print("❌ FAILED: The bot did not suggest alternatives.")

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("Please set OPENAI_API_KEY to run live verification.")
    else:
        test_unavailable_product_pivot()
