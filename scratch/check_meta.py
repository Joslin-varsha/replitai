"""Check Meta Commerce integration status."""
import sys, json, os
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, 'd:/mutichatgit')
os.environ['SKIP_FASTAPI'] = '1'
from dotenv import load_dotenv
load_dotenv()

# Check Pinecone namespaces first
from pinecone_storage import pinecone_storage
if pinecone_storage.enabled:
    stats = pinecone_storage.index.describe_index_stats()
    namespaces = stats.get('namespaces', {})
    print("=== PINECONE NAMESPACES ===")
    for ns, info in sorted(namespaces.items()):
        count = info.get('vector_count', 0)
        if count > 0:
            print(f"  {ns}: {count} vectors")
    
    meta_ns = [ns for ns in namespaces if 'meta' in ns.lower()]
    if meta_ns:
        print(f"\n=== META NAMESPACES FOUND ===")
        for ns in meta_ns:
            print(f"  {ns}: {namespaces[ns].get('vector_count', 0)} vectors")
    else:
        print("\n  >> No Meta namespaces found in Pinecone (not trained yet)")
else:
    print("Pinecone not enabled")

# Check local client config
print("\n=== LOCAL CLIENT DIRECTORIES ===")
data_dir = "d:/mutichatgit/data/clients"
if os.path.exists(data_dir):
    for d in sorted(os.listdir(data_dir)):
        db_path = f"{data_dir}/{d}/conversations.db"
        config_path = f"{data_dir}/{d}/config.json"
        
        platform = "?"
        if os.path.exists(config_path):
            try:
                with open(config_path) as f:
                    cfg = json.load(f)
                    platform = cfg.get('platform', '?')
            except: pass
        
        print(f"  {d}: DB={os.path.exists(db_path)}, platform={platform}")

# Check client_registry.json
registry_path = "d:/mutichatgit/data/client_registry.json"
if os.path.exists(registry_path):
    with open(registry_path) as f:
        registry = json.load(f)
    print(f"\n=== CLIENT REGISTRY ({len(registry)} clients) ===")
    for cid, info in registry.items():
        platform = info.get('platform', '?')
        has_creds = bool(info.get('platform_credentials'))
        model = info.get('ai_model', '?')
        print(f"  {cid}: platform={platform}, model={model}, creds={has_creds}")
        if platform == 'meta':
            creds = info.get('platform_credentials', {})
            print(f"    >> Meta credentials: {list(creds.keys()) if creds else 'NONE'}")
else:
    print(f"\n  Registry not found at {registry_path}")
    # Try alternate location
    alt = "d:/mutichatgit/client_registry.json"
    if os.path.exists(alt):
        with open(alt) as f:
            registry = json.load(f)
        print(f"\n=== CLIENT REGISTRY (alt) ({len(registry)} clients) ===")
        for cid, info in registry.items():
            platform = info.get('platform', '?')
            has_creds = bool(info.get('platform_credentials'))
            print(f"  {cid}: platform={platform}, creds={has_creds}")
