import os
import sys
from dotenv import load_dotenv

# Add the project root to sys.path
sys.path.append(os.getcwd())
load_dotenv()

from ai_agent import OpenAIAgent

def test_queries():
    print("--- Testing Specific Queries ---")
    
    agent = OpenAIAgent()
    
    class MockVectorStore:
        def similarity_search(self, query, k=10, fetch_k=None):
            if "t shirt" in query.lower() or "t-shirt" in query.lower():
                from langchain_core.documents import Document
                return [
                    Document(page_content="Product: Men's Red T-Shirt\nPrice: $20\nAvailability: in stock", metadata={"product": "Men's Red T-Shirt", "price": "20"}),
                    Document(page_content="Product: Women's Blue T-Shirt\nPrice: $25\nAvailability: in stock", metadata={"product": "Women's Blue T-Shirt", "price": "25"})
                ]
            return []
        
        def max_marginal_relevance_search(self, query, k=10, fetch_k=20):
            return self.similarity_search(query)

    agent.vector_store = MockVectorStore()
    
    queries = [
        ("laptop", "search_by_attribute"),
        ("is laptop not available?", "check_availability"),
        ("t shirt", "search_by_category")
    ]
    
    for q, intent in queries:
        print(f"\n\n========================================")
        print(f"QUERY: '{q}' (Intent: {intent})")
        print(f"========================================")
        res = agent.answer_question(q, intent=intent, conversation_history=[])
        print(f"ANSWER:\n{res['answer']}")
        print(f"SOURCES: {len(res['sources'])}")

if __name__ == "__main__":
    test_queries()
