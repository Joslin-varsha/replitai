"""
Train Company Info from Text File
Simple text file parsing for company details and FAQs
"""

import sys
import os
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig


def train_company_info(client_id: str, txt_file: str = None):
    """
    Train AI chatbot from company info text file.
    
    Args:
        client_id: Client identifier
        txt_file: Path to text file with company info (optional, auto-detects if not provided)
    
    Text file format:
    ==================
    COMPANY INFORMATION
    Name: My Store
    Hours: 9am-6pm Mon-Fri, 10am-4pm Sat
    Phone: +1-555-0100
    Email: support@mystore.com
    Website: https://mystore.com
    Return Policy: 30-day returns on all items
    Shipping: Free shipping over $50, 3-5 business days
    Payment: We accept all major credit cards and PayPal
    
    FREQUENTLY ASKED QUESTIONS
    
    Q: How long does shipping take?
    A: Standard shipping: 3-5 business days. Express shipping: 1-2 business days.
    
    Q: What is your return policy?
    A: You can return items within 30 days for a full refund.
    
    Q: Do you offer international shipping?
    A: Yes! We ship to most countries.
    """
    print(f"\n{'='*70}")
    print(f"Training Company Info for {client_id}")
    print(f"{'='*70}\n")
    
    # Auto-detect text file if not provided
    if not txt_file:
        txt_file = f"./data/clients/{client_id}/company_info.txt"
    
    if not os.path.exists(txt_file):
        print(f"❌ Company info file not found at: {txt_file}")
        print(f"\nExpected format:")
        print(f"  COMPANY INFORMATION")
        print(f"  Name: ...")
        print(f"  Hours: ...")
        print(f"  Phone: ...")
        print(f"  Email: ...")
        print(f"  ...")
        print(f"\n  FREQUENTLY ASKED QUESTIONS")
        print(f"  Q: Question?")
        print(f"  A: Answer.")
        return
    
    print(f"📂 Reading company info from: {txt_file}")
    
    # Step 1: Read text file
    print(f"\n[1/3] Reading text file...")
    with open(txt_file, 'r', encoding='utf-8') as f:
        text_content = f.read()
    
    print(f"  ✓ Loaded {len(text_content)} characters")
    
    # Step 2: Split into chunks
    print(f"\n[2/3] Splitting into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        length_function=len
    )
    
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Step 3: Create embeddings and store in ChromaDB
    print(f"\n[3/3] Creating vector database...")
    
    # Get AI model from config
    config_manager = ClientConfig()
    config = config_manager.get_config(client_id)
    ai_model = config.get('ai_settings', {}).get('model', 'openai')
    
    # Initialize embeddings
    if ai_model == "gemini":
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    else:
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    
    # Store in ChromaDB with company info metadata
    chroma_path = f"./data/clients/{client_id}/chroma_db"
    os.makedirs(chroma_path, exist_ok=True)
    
    # Add metadata tag for filtering
    metadatas = [{"type": "company_info", "source": "company_info_file"} for _ in chunks]
    
    vector_store = Chroma.from_texts(
        texts=chunks,
        embedding=embeddings,
        metadatas=metadatas,
        persist_directory=chroma_path,
        collection_name="company_info"
    )
    
    vector_store.persist()
    
    # Save company info reference as JSON
    company_info_json = {
        "source_file": txt_file,
        "chunks": len(chunks),
        "character_count": len(text_content)
    }
    
    json_path = f"./data/clients/{client_id}/company_info_metadata.json"
    with open(json_path, 'w') as f:
        json.dump(company_info_json, f, indent=2)
    
    print(f"\n✅ Company Info Training Complete!")
    print(f"  ✓ Vectors stored in: {chroma_path}")
    print(f"  ✓ Metadata saved: {json_path}")
    print(f"\n📊 Summary:")
    print(f"  • {len(chunks)} trainable chunks")
    print(f"  • {len(text_content)} total characters")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python train_company_info.py <client_id> [txt_file]")
        print("\nExample:")
        print("  python train_company_info.py shopify_store_1")
        print("  python train_company_info.py shopify_store_1 ./my_company_info.txt")
        sys.exit(1)
    
    client_id = sys.argv[1]
    txt_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    train_company_info(client_id, txt_file=txt_file)
