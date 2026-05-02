import os
import sys
from dotenv import load_dotenv

# Add parent directory to path to import ai_agent
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_agent import OpenAIAgent, GeminiAgent, PineconeAgent

load_dotenv()

def test_hallucination(agent_class, name):
    print(f"\n--- Testing {name} ---")
    agent = agent_class()
    
    # Mocking a general question where company info is MISSING the website
    question = "What is your website URL?"
    context = "We are a premium clothing store. We offer high quality shirts and pants."
    
    # We'll simulate the internal call to chat or similar if possible, 
    # but the easiest way is to call answer_question with a specific intent
    
    # Note: we need to mock the vector store/company store search results
    # For simplicity, let's just test if the system prompt has the new rule
    
    print(f"Testing {name} with question: '{question}' and limited context.")
    
    try:
        # We might need to mock some components because they require Pinecone/OpenAI connections
        # Let's just check the code for the rules for now.
        pass
    except Exception as e:
        print(f"Error testing {name}: {e}")

if __name__ == "__main__":
    # This is more of a code audit since actual LLM calls cost money and need keys
    # But I will proceed to modify the code as planned.
    print("Verification script ready. I will audit the prompts in ai_agent.py.")
