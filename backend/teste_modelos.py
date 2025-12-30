# Crie um arquivo teste_modelos.py e cole isso:
import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

print("🔍 Modelos disponíveis para você:")
for m in genai.list_models():
  if 'generateContent' in m.supported_generation_methods:
    print(f" - {m.name}")