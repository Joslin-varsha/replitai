
import os
import json
from ai_agent import OpenAIAgent, GeminiAgent
from unittest.mock import MagicMock

def test_source_priority():
    print("Testing Source Priority in Answers...")
    
    # 1. Create a mock product context
    context_docs = [
        MagicMock(page_content="Product: Super Blue Shirt\nPrice: ₹1500\nStatus: In Stock\nLink: https://example.com/blue-shirt", metadata={"product": "Super Blue Shirt", "price": "₹1500", "url": "https://example.com/blue-shirt"}),
        MagicMock(page_content="Product: Red Running Shoes\nPrice: ₹2500\nStatus: In Stock\nLink: https://example.com/red-shoes", metadata={"product": "Red Running Shoes", "price": "₹2500", "url": "https://example.com/red-shoes"})
    ]
    
    # Mocking vector store similarity search
    mock_vs = MagicMock()
    mock_vs.max_marginal_relevance_search = MagicMock(return_value=context_docs)
    
    # Initialize agents
    openai_agent = OpenAIAgent()
    openai_agent.vector_store = mock_vs
    
    gemini_agent = GeminiAgent()
    gemini_agent.vector_store = mock_vs
    
    question = "Show me some shirts and shoes"
    
    # Test OpenAI (Actual API call if key is present, else we'll just see the prompt construction)
    if os.getenv("OPENAI_API_KEY"):
        print("\n--- Testing OpenAI (Live) ---")
        result = openai_agent.answer_question(question, intent="product_search", conversation_history=[])
        print(f"Answer: {result['answer']}")
        print(f"Sources Found: {len(result['sources'])}")
    else:
        print("\n--- Skipping OpenAI (No Key) ---")

    # Test Gemini (Actual API call if key is present)
    if os.getenv("GEMINI_API_KEY"):
        print("\n--- Testing Gemini (Live) ---")
        result = gemini_agent.answer_question(question, intent="product_search", conversation_history=[])
        print(f"Answer: {result['answer']}")
        print(f"Sources Found: {len(result['sources'])}")
    else:
        print("\n--- Skipping Gemini (No Key) ---")

if __name__ == "__main__":
    test_source_priority()
