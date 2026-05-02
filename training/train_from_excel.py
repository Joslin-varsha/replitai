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
    
    # Step 4: Create embeddings and store in Pinecone
    print(f"\n[4/4] Syncing to Pinecone...")
    
    try:
        from pinecone_storage import pinecone_storage
        
        # Convert chunks to generic document dicts/objects for PineconeStorage
        from langchain_core.documents import Document
        doc_objects = [Document(page_content=chunk, metadata={"source": "excel", "client_id": client_id}) for chunk in chunks]
        
        success = pinecone_storage.upsert_company_info(client_id, doc_objects)
        
        if success:
            print(f"  ✓ Sync to Pinecone complete!")
            # Update client config
            config_manager.update_config(client_id, {
                "data_source": "excel",
                "last_trained": __import__('datetime').datetime.now().isoformat(),
                "excel_file": excel_path
            })
            print(f"\n{'='*70}")
            print(f"✅ Training complete for {client_id}!")
            print(f"{'='*70}\n")
            print(f"Your chatbot is ready! 🎉\n")
            return True
        else:
            print(f"  ❌ Pinecone sync failed")
            return False
            
    except Exception as e:
        print(f"  ❌ Error syncing to Pinecone: {e}")
        return False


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
