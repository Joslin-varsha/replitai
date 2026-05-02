"""
Debug script to trace EXACTLY what happens with selected_product metadata
when stored and retrieved via Pinecone.

This exposes why follow-up messages show a DIFFERENT product.
"""
import os, sys, json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from pinecone_storage import pinecone_storage

print("=" * 70)
print("  DEBUGGING: Pinecone metadata round-trip for selected_product")
print("=" * 70)

# Simulate what happens when a product is selected
test_selected_product = {
    "id": "gid://shopify/Product/1002",
    "product": "Women's Red Floral T-Shirt",
    "title": "Women's Red Floral T-Shirt",
    "price": "799.00",
    "url": "https://example.com/products/red-floral-tshirt",
    "description": "Beautiful red floral print t-shirt"
}

# Step 1: Simulate storing a message with selected_product metadata
# This is what chat_controller does when a user selects product #2
metadata_to_store = {"selected_product": test_selected_product}

print("\n--- STEP 1: Metadata being stored ---")
print(json.dumps(metadata_to_store, indent=2))

# Step 2: See what pinecone_storage.upsert_chat_message does with it
# From pinecone_storage.py lines 316-323:
import json as json_mod
msg_metadata = {
    'user_id': 'test_debug',
    'conversation_id': 999999,
    'role': 'assistant',
    'content': 'Great choice! You selected Red Floral...',
    'timestamp': 1234567890.0,
    'type': 'chat_message'
}

# THIS is the serialization logic from pinecone_storage.py
for k, v in metadata_to_store.items():
    if isinstance(v, (list, dict)):
        msg_metadata[f"ext_{k}"] = f"json:{json_mod.dumps(v)}"
    else:
        msg_metadata[f"ext_{k}"] = str(v)

print("\n--- STEP 2: What gets stored in Pinecone ---")
print(f"  ext_selected_product = {msg_metadata.get('ext_selected_product', 'MISSING')[:200]}")

# Step 3: Simulate retrieval — deserialization from get_chat_history
# From pinecone_storage.py lines 371-381:
ext_metadata = {}
for k, v in msg_metadata.items():
    if k.startswith('ext_'):
        key = k.replace('ext_', '')
        val = v
        if isinstance(v, str) and v.startswith('json:'):
            try:
                val = json_mod.loads(v[5:])
            except:
                pass
        ext_metadata[key] = val

print("\n--- STEP 3: What gets retrieved from Pinecone ---")
retrieved_selected = ext_metadata.get('selected_product')
print(f"  Type: {type(retrieved_selected)}")
print(f"  Value: {json_mod.dumps(retrieved_selected, indent=2) if isinstance(retrieved_selected, dict) else repr(retrieved_selected)[:200]}")

# Step 4: Now simulate what chat_controller does with it (lines 196-224)
# The memory_selected_product extraction
print("\n--- STEP 4: memory_selected_product extraction (chat_controller lines 196-224) ---")
# Simulated recent message as retrieved from Pinecone
mock_msg = {
    "role": "assistant",
    "content": "Great choice! You selected Red Floral...",
    "metadata": ext_metadata
}

meta = mock_msg.get("metadata", {})
print(f"  metadata keys: {list(meta.keys())}")
print(f"  meta.get('selected_product'): {type(meta.get('selected_product'))} = {repr(meta.get('selected_product'))[:200]}")

sel_prod = None
if meta.get("selected_product"):
    sel_prod = meta["selected_product"]
    print(f"  -> Found selected_product directly: {type(sel_prod)}")
else:
    sources = meta.get("sources", [])
    print(f"  -> No selected_product, checking sources ({len(sources)})")
    if len(sources) == 1:
        sel_prod = sources[0]

if sel_prod:
    if isinstance(sel_prod, str):
        print(f"  *** WARNING: sel_prod is a STRING, not dict! ***")
        print(f"  Value: {sel_prod[:200]}")
        try:
            sel_prod = json.loads(sel_prod)
            print(f"  -> Parsed as JSON: {type(sel_prod)}")
        except:
            if sel_prod.startswith('json:'):
                try:
                    sel_prod = json.loads(sel_prod[5:])
                    print(f"  -> Parsed as json: prefix: {type(sel_prod)}")
                except:
                    print(f"  -> FAILED to parse!")
    
    if isinstance(sel_prod, dict):
        prod_name = sel_prod.get('title', sel_prod.get('product', 'Unknown'))
        print(f"\n  RESULT: Product identified as '{prod_name}'")
        print(f"  ✅ This is correct!")
    else:
        print(f"\n  ❌ RESULT: sel_prod is NOT a dict! Type: {type(sel_prod)}")
        print(f"  This means memory_selected_product will be None!")
        print(f"  Follow-up messages will NOT know which product was selected!")
else:
    print(f"\n  ❌ RESULT: sel_prod is None/empty")
    print(f"  Follow-up messages will NOT know which product was selected!")

# Step 5: NOW test the REAL issue — what about 'sources' metadata?
print("\n\n" + "=" * 70)
print("  TESTING: sources metadata (from RAG response)")
print("=" * 70)

# When RAG returns products, they're stored as sources in metadata
mock_sources = [
    {"product": "Men's Black T-Shirt", "price": "689", "url": "https://example.com/1"},
    {"product": "Women's Red Floral T-Shirt", "price": "799", "url": "https://example.com/2"},
    {"product": "Unisex Blue T-Shirt", "price": "499", "url": "https://example.com/3"},
]

metadata_with_sources = {"sources": mock_sources, "tools_used": []}

# Serialize as pinecone does
pinecone_meta = {}
for k, v in metadata_with_sources.items():
    if isinstance(v, (list, dict)):
        serialized = f"json:{json_mod.dumps(v)}"
        pinecone_meta[f"ext_{k}"] = serialized
        print(f"\n  Storing ext_{k}: {serialized[:150]}...")
    else:
        pinecone_meta[f"ext_{k}"] = str(v)

# Deserialize
retrieved_meta = {}
for k, v in pinecone_meta.items():
    if k.startswith('ext_'):
        key = k.replace('ext_', '')
        val = v
        if isinstance(v, str) and v.startswith('json:'):
            try:
                val = json_mod.loads(v[5:])
            except:
                pass
        retrieved_meta[key] = val

retrieved_sources = retrieved_meta.get('sources', [])
print(f"\n  Retrieved sources type: {type(retrieved_sources)}")
print(f"  Retrieved sources length: {len(retrieved_sources) if isinstance(retrieved_sources, list) else 'N/A'}")

if isinstance(retrieved_sources, list) and len(retrieved_sources) > 0:
    first = retrieved_sources[0]
    print(f"  First source type: {type(first)}")
    if isinstance(first, dict):
        print(f"  First source product: {first.get('product')}")
        print(f"  ✅ Sources round-trip OK!")
    elif isinstance(first, str):
        print(f"  ❌ First source is string: {first[:100]}")
        print(f"  This means the contextual enrichment at line 557-638 won't work!")

# === CRITICAL CHECK: Pinecone metadata value size limit ===
print("\n\n" + "=" * 70)
print("  CRITICAL CHECK: Pinecone metadata value size")
print("=" * 70)

# Pinecone has a 40KB limit per metadata value
sources_json = json_mod.dumps(mock_sources)
selected_json = json_mod.dumps(test_selected_product)
print(f"  sources JSON size: {len(sources_json)} bytes")
print(f"  selected_product JSON size: {len(selected_json)} bytes")
print(f"  ext_sources stored size: {len(f'json:{sources_json}')} bytes")

# With REAL products that have long descriptions, the metadata could exceed limits
big_product = test_selected_product.copy()
big_product["description"] = "A" * 10000  # Simulate a very long description
big_json = json_mod.dumps(big_product)
print(f"  Big product JSON size: {len(big_json)} bytes")
if len(big_json) > 40960:
    print(f"  ❌ WARNING: Exceeds Pinecone 40KB metadata limit!")
else:
    print(f"  ✅ Within Pinecone limits")

print("\n" + "=" * 70)
print("  DIAGNOSIS COMPLETE")
print("=" * 70)
