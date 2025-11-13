"""
Setup Configuration Script
Configure client features and e-commerce integration
"""

import sys
from client_config import ClientConfig


def main():
    """Configure client settings."""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python setup_config.py enable <client_id> <feature>")
        print("  python setup_config.py disable <client_id> <feature>")
        print("  python setup_config.py set-ecommerce <client_id> <platform> <api_url> <api_key>")
        print("  python setup_config.py show <client_id>")
        print("\nFeatures: function_calling, sales_agent, support_agent, conversation_memory")
        print("Platforms: shopify, woocommerce, general")
        print("\nExamples:")
        print("  python setup_config.py enable demo function_calling")
        print("  python setup_config.py set-ecommerce demo shopify https://store.myshopify.com YOUR_API_KEY")
        sys.exit(1)
    
    command = sys.argv[1]
    config_manager = ClientConfig()
    
    if command == "enable":
        if len(sys.argv) < 4:
            print("Error: Missing arguments")
            sys.exit(1)
        
        client_id = sys.argv[2]
        feature = sys.argv[3]
        config_manager.enable_feature(client_id, feature)
        print(f"✓ Enabled {feature} for {client_id}")
    
    elif command == "disable":
        if len(sys.argv) < 4:
            print("Error: Missing arguments")
            sys.exit(1)
        
        client_id = sys.argv[2]
        feature = sys.argv[3]
        config_manager.disable_feature(client_id, feature)
        print(f"✓ Disabled {feature} for {client_id}")
    
    elif command == "set-ecommerce":
        if len(sys.argv) < 6:
            print("Error: Missing arguments")
            sys.exit(1)
        
        client_id = sys.argv[2]
        platform = sys.argv[3]
        api_url = sys.argv[4]
        api_key = sys.argv[5]
        api_secret = sys.argv[6] if len(sys.argv) > 6 else None
        
        config_manager.update_config(client_id, {"platform_type": platform})
        config_manager.set_ecommerce_credentials(
            client_id,
            api_url=api_url,
            api_key=api_key,
            api_secret=api_secret
        )
        print(f"✓ E-commerce configured for {client_id}")
        print(f"  Platform: {platform}")
        print(f"  API URL: {api_url}")
    
    elif command == "show":
        if len(sys.argv) < 3:
            print("Error: Missing client_id")
            sys.exit(1)
        
        client_id = sys.argv[2]
        config = config_manager.get_config(client_id)
        
        import json
        print(f"\nConfiguration for {client_id}:")
        print(json.dumps(config, indent=2))
    
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)


if __name__ == "__main__":
    main()
