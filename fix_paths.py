"""
One-time script to fix existing client paths to absolute paths
"""
import json
import os

def fix_client_paths():
    """Update existing clients to use absolute paths."""
    
    # Determine project root
    project_root = os.getcwd()
    
    clients_file = os.path.join(project_root, "data", "clients.json")
    
    if not os.path.exists(clients_file):
        print(f"No clients file found at {clients_file}")
        return
    
    # Load clients
    with open(clients_file, 'r') as f:
        clients = json.load(f)
    
    # Update paths
    updated = False
    for client_id, client_data in clients.items():
        old_path = client_data.get('vector_store_path', '')
        
        # If it's a relative path, make it absolute
        if old_path and not os.path.isabs(old_path):
            # Remove leading ./ if present
            old_path = old_path.lstrip('./')
            new_path = os.path.join(project_root, old_path)
            
            client_data['vector_store_path'] = new_path
            print(f"Updated {client_id}:")
            print(f"  Old: {old_path}")
            print(f"  New: {new_path}")
            updated = True
    
    if updated:
        # Save updated clients
        with open(clients_file, 'w') as f:
            json.dump(clients, f, indent=2)
        print("\n✓ Client paths updated successfully!")
    else:
        print("All client paths are already absolute")

if __name__ == "__main__":
    fix_paths()
