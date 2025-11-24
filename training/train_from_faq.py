"""
Train Client AI from FAQ/Company Info
API-based training for frequently asked questions and company details
"""

import sys
import os
import json
import requests

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig


def train_from_faq(client_id: str, faq_data: dict = None, faq_file: str = None):
    """
    Train AI chatbot from FAQ/Company Info data.
    
    Args:
        client_id: Client identifier
        faq_data: Dictionary with 'company_info' and 'faqs' keys
        faq_file: Path to JSON file with FAQ data (if faq_data not provided)
    
    Example faq_data:
    {
        "company_info": {
            "name": "My Store",
            "hours": "9am-6pm Mon-Fri",
            "phone": "+1-555-0100",
            "email": "support@mystore.com",
            "return_policy": "30 days",
            "shipping": "Free shipping over $50"
        },
        "faqs": [
            {"question": "How long is shipping?", "answer": "3-5 business days"},
            {"question": "Do you offer returns?", "answer": "Yes, within 30 days"}
        ]
    }
    """
    print(f"\n{'='*70}")
    print(f"Training AI FAQ for {client_id}")
    print(f"{'='*70}\n")
    
    # Load FAQ data
    if not faq_data and not faq_file:
        # Try default location
        faq_file = f"./data/clients/{client_id}/faq.json"
        if not os.path.exists(faq_file):
            print(f"❌ FAQ file not found at: {faq_file}")
            print(f"Please provide faq_data or faq_file path")
            return
    
    if faq_file:
        print(f"📂 Loading FAQ from: {faq_file}")
        with open(faq_file, 'r') as f:
            faq_data = json.load(f)
    
    # Validate structure
    if not isinstance(faq_data, dict):
        print("❌ FAQ data must be a dictionary")
        return
    
    company_info = faq_data.get("company_info", {})
    faqs = faq_data.get("faqs", [])
    
    print(f"\n[1/3] Preparing FAQ data...")
    print(f"  ✓ Company info fields: {len(company_info)}")
    print(f"  ✓ FAQs: {len(faqs)}")
    
    # Convert to text for embedding
    print(f"\n[2/3] Converting to text for embedding...")
    text_content = _faq_to_text(company_info, faqs)
    print(f"  ✓ Generated {len(text_content)} characters")
    
    # Split into chunks
    print(f"\n[3/3] Creating vector database...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        length_function=len
    )
    
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Get config
    config_manager = ClientConfig()
    config = config_manager.get_config(client_id)
    ai_model = config.get('ai_settings', {}).get('model', 'openai')
    
    # Create embeddings
    if ai_model == "gemini":
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    else:
        embeddings = OpenAIEmbeddings()
    
    # Store in ChromaDB with FAQ metadata
    chroma_path = f"./data/clients/{client_id}/chroma_db"
    os.makedirs(chroma_path, exist_ok=True)
    
    # Add FAQ tag to each chunk for filtering
    metadatas = [{"type": "faq", "source": "company_faq"} for _ in chunks]
    
    vector_store = Chroma.from_texts(
        texts=chunks,
        embedding=embeddings,
        metadatas=metadatas,
        persist_directory=chroma_path
    )
    
    vector_store.persist()
    
    # Save FAQ JSON as reference
    faq_json_path = f"./data/clients/{client_id}/faq_data.json"
    with open(faq_json_path, 'w') as f:
        json.dump(faq_data, f, indent=2)
    
    print(f"\n✅ FAQ Training Complete!")
    print(f"  ✓ Vectors stored in: {chroma_path}")
    print(f"  ✓ FAQ data saved: {faq_json_path}")
    print(f"\n📝 Total trainable content:")
    print(f"  • {len(company_info)} company info items")
    print(f"  • {len(faqs)} FAQ items")
    print(f"  • {len(chunks)} vector chunks")


def _faq_to_text(company_info: dict, faqs: list) -> str:
    """Convert FAQ data to text for embedding."""
    parts = []
    
    # Company info section
    if company_info:
        parts.append("COMPANY INFORMATION")
        parts.append("=" * 40)
        for key, value in company_info.items():
            if value:
                # Convert snake_case to Title Case
                label = key.replace("_", " ").title()
                parts.append(f"{label}: {value}")
        parts.append("")
    
    # FAQ section
    if faqs:
        parts.append("FREQUENTLY ASKED QUESTIONS")
        parts.append("=" * 40)
        for i, faq in enumerate(faqs, 1):
            question = faq.get("question", "")
            answer = faq.get("answer", "")
            if question and answer:
                parts.append(f"Q{i}: {question}")
                parts.append(f"A{i}: {answer}")
                parts.append("")
    
    return "\n".join(parts)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python train_from_faq.py <client_id> [faq_file]")
        print("\nExample:")
        print("  python train_from_faq.py shopify1")
        print("  python train_from_faq.py shopify1 ./my_faq.json")
        sys.exit(1)
    
    client_id = sys.argv[1]
    faq_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    train_from_faq(client_id, faq_file=faq_file)
