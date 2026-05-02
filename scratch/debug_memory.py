"""Debug: Show the ACTUAL metadata from Pinecone for the most recent messages."""
import sys, json
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'd:/mutichatgit')

from dotenv import load_dotenv
load_dotenv()

from conversation_memory import ConversationMemory
memory = ConversationMemory()
print(f"Store type: {type(memory.store).__name__}")

context = memory.get_user_context("shopify_store_1", "customer_123")
print(f"Conversation ID: {context['conversation_id']}")
print(f"Total recent messages: {len(context.get('recent_messages', []))}")
print()

# Show LAST 6 messages with FULL metadata details
for i, msg in enumerate(context.get("recent_messages", [])[-6:]):
    role = msg.get("role", "?")
    content = str(msg.get("content", ""))[:100].replace('\n', ' ')
    meta = msg.get("metadata", {})
    
    if isinstance(meta, str):
        try: meta = json.loads(meta)
        except: meta = {"_raw_string": meta[:100]}
    
    print(f"--- Message [{i}] ---")
    print(f"  Role: {role}")
    print(f"  Content: {content}")
    print(f"  Metadata type: {type(meta).__name__}")
    print(f"  Metadata keys: {list(meta.keys()) if isinstance(meta, dict) else 'N/A'}")
    
    if isinstance(meta, dict):
        # Check selected_product
        sp = meta.get("selected_product")
        if sp:
            sp_type = type(sp).__name__
            if isinstance(sp, dict):
                print(f"  selected_product: ({sp_type}) name='{sp.get('title', sp.get('product', '?'))}'")
            elif isinstance(sp, str):
                print(f"  selected_product: ({sp_type}) '{sp[:80]}'")
            else:
                print(f"  selected_product: ({sp_type}) {str(sp)[:80]}")
        
        # Check sources
        sources = meta.get("sources")
        if sources is not None:
            src_type = type(sources).__name__
            if isinstance(sources, list):
                print(f"  sources: ({src_type}) count={len(sources)}")
                for j, s in enumerate(sources[:3]):
                    s_item_type = type(s).__name__
                    if isinstance(s, dict):
                        print(f"    [{j}] ({s_item_type}) product='{s.get('product', s.get('title', '?'))}'")
                    else:
                        print(f"    [{j}] ({s_item_type}) '{str(s)[:60]}'")
            else:
                print(f"  sources: ({src_type}) '{str(sources)[:100]}'")
        
        # Check tools_used
        tu = meta.get("tools_used")
        if tu is not None:
            print(f"  tools_used: {type(tu).__name__} = {tu}")
    print()
