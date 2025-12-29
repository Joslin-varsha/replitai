"""
Train Client AI from Excel Product Catalog
Integrates Excel parsing with RAG training system
"""

import sys
import os

# Add parent directory to path to import modules from root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from excel_parser import ExcelProductParser
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma
from client_config import ClientConfig


def train_from_excel(client_id: str, excel_path: str = None):
    """
    Train AI chatbot from Excel product catalog.
    
    Args:
        client_id: Client identifier
        excel_path: Path to Excel file (optional, auto-detects if not provided)
    """
    print(f"\n{'='*70}")
    print(f"Training AI for {client_id} from Excel")
    print(f"{'='*70}\n")
    
    # Auto-detect Excel path if not provided
    if not excel_path:
        excel_path = f"./data/clients/{client_id}/products.xlsx"
        if not os.path.exists(excel_path):
            print(f"❌ Excel file not found at: {excel_path}")
            print(f"Please provide excel_path or place file at the default location")
            return
    
    print(f"📂 Excel file: {excel_path}")
    
    # Step 1: Parse Excel
    print(f"\n[1/4] Parsing Excel...")
    parser = ExcelProductParser(excel_path)
    data = parser.parse()
    
    print(f"  ✓ Products: {len(data['products'])}")
    print(f"  ✓ Company info fields: {len(data['company_info'])}")
    print(f"  ✓ FAQs: {len(data['faqs'])}")
    
    # Count total variants
    total_variants = sum(len(p.get('variants', [])) for p in data['products'])
    print(f"  ✓ Total product variants: {total_variants}")
    
    # Save parsed JSON
    json_path = f"./data/clients/{client_id}/excel_data.json"
    parser.to_json(json_path)
    print(f"  ✓ Saved JSON: {json_path}")
    
    # Step 2: Convert to text for embedding
    print(f"\n[2/4] Converting to text for embedding...")
    text_content = parser.to_text_for_embedding()
    print(f"  ✓ Generated {len(text_content)} characters of text")
    
    # Step 3: Split into chunks
    print(f"\n[3/4] Splitting into chunks...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len
    )
    
    chunks = text_splitter.split_text(text_content)
    print(f"  ✓ Created {len(chunks)} chunks")
    
    # Step 4: Create embeddings and store in vector DB
    print(f"\n[4/4] Creating vector database...")
    
    # Get AI model from config
    config_manager = ClientConfig()
    config = config_manager.get_config(client_id)
    ai_model = config.get('ai_settings', {}).get('model', 'openai')
    
    # Initialize embeddings
    if ai_model == "gemini":
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("  ⚠️  GEMINI_API_KEY not found, falling back to OpenAI")
            ai_model = "openai"
    
    if ai_model == "openai":
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("  ❌ OPENAI_API_KEY not found")
            return
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small", api_key=api_key)
        print(f"  ✓ Using OpenAI embeddings")
    else:
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
        print(f"  ✓ Using Gemini embeddings")
    
    # Vector store path
    vector_store_path = f"./data/clients/{client_id}/chroma_db"
    
    # Create vector store
    print(f"  📊 Storing in: {vector_store_path}")
    
    # Create metadata for each chunk
    metadatas = [
        {
            "source": "excel",
            "client_id": client_id,
            "chunk_index": i
        }
        for i in range(len(chunks))
    ]
    
    # Create vector store
    vectorstore = Chroma.from_texts(
        texts=chunks,
        embedding=embeddings,
        metadatas=metadatas,
        persist_directory=vector_store_path,
        collection_name="products"
    )
    
    print(f"  ✓ Vector database created with {len(chunks)} documents")
    
    # Update client config
    config_manager.update_config(client_id, {
        "data_source": "excel",
        "last_trained": __import__('datetime').datetime.now().isoformat(),
        "excel_file": excel_path
    })
    
    print(f"\n{'='*70}")
    print(f"✅ Training complete for {client_id}!")
    print(f"{'='*70}\n")
    print(f"Next steps:")
    print(f"  1. Test: python test_agentic.py chat {client_id} \"+1234567890\" \"What products do you have?\"")
    print(f"  2. Enable features: python setup_config.py enable {client_id} function_calling")
    print(f"  3. Enable memory: python setup_config.py enable {client_id} conversation_memory")
    print(f"\nYour chatbot is ready! 🎉\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python train_from_excel.py <client_id> [excel_file_path]")
        print("\nExamples:")
        print("  python train_from_excel.py awesome-store")
        print("  python train_from_excel.py awesome-store ./products.xlsx")
        print("\nIf excel_file_path not provided, will look for:")
        print("  ./data/clients/<client_id>/products.xlsx")
        sys.exit(1)
    
    client_id = sys.argv[1]
    excel_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    train_from_excel(client_id, excel_path)
