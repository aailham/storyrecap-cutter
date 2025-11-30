import google.generativeai as genai
import os
import json

CONFIG_FILE = os.path.expanduser("~/.storyrecap_cutter_config.json")

def load_api_key():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                config = json.load(f)
                return config.get("api_key")
        except:
            return None
    return None

api_key = load_api_key()
if not api_key:
    print("API Key not found in config.")
else:
    genai.configure(api_key=api_key)
    print("Listing available models:")
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(m.name)
    except Exception as e:
        print(f"Error listing models: {e}")
