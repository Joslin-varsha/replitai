import json
with open('d:/mutichatgit/data/clients.json') as f:
    data = json.load(f)
for k, v in data.items():
    platform = v.get('platform', '?')
    has_creds = bool(v.get('platform_credentials'))
    model = v.get('ai_model', '?')
    creds_keys = list(v.get('platform_credentials', {}).keys())
    print(f"{k}: platform={platform}, model={model}, creds={has_creds}")
    if creds_keys:
        print(f"  creds keys: {creds_keys}")
