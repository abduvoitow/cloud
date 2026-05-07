import google.generativeai as genai
import sys

API_KEY = "AIzaSyB9P54ifT8V2lRv5vCsc8MXz78agDwlAbg"
genai.configure(api_key=API_KEY)

try:
    print("Listing models...")
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"Model: {m.name}")
except Exception as e:
    print(f"Error: {str(e)}")
