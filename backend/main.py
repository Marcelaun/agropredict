import os
import json
import shutil
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import google.generativeai as genai
from supabase import create_client, Client
from pydantic import BaseModel
from dotenv import load_dotenv

# 1. Configuração
load_dotenv()
app = FastAPI()

# --- CONFIGURAÇÃO GEMINI ---
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-3-flash-preview') 

# --- CONFIGURAÇÃO SUPABASE ---
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Configuração de Segurança (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- MODELOS DE DADOS (Pydantic) ---

# Modelo para receber do App na hora de salvar a venda
class ItemVenda(BaseModel):
    product: str
    quantity: int
    unit_price: float
    total: float
    raw_text: str = ""
    sale_date: str = None  # <--- NOVO CAMPO: Data da venda (YYYY-MM-DD)

# Modelo para receber do App na hora de CRIAR PRODUTO NOVO
class NovoProduto(BaseModel):
    name: str
    price: float

# --- FUNÇÕES UTILITÁRIAS ---
def clean_json_response(text):
    """Limpa o texto se a IA retornar com ```json ... ```"""
    if "```json" in text:
        text = text.replace("```json", "").replace("```", "")
    elif "```" in text:
        text = text.replace("```", "")
    return text.strip()

@app.get("/")
def read_root():
    return {"status": "AgroPredict Backend Online"}

# ==========================================
# ROTA 1: BUSCAR PRODUTOS (GET)
# ==========================================
@app.get("/products")
async def get_products():
    """Retorna a lista oficial para o App (Seletor)"""
    try:
        response = supabase.table("products").select("id, name").order('name').execute()
        return response.data
    except Exception as e:
        print(f"Erro ao buscar produtos: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# ROTA 2: CRIAR NOVO PRODUTO (POST)
# ==========================================
@app.post("/products")
async def create_product(item: NovoProduto):
    """Cria produto novo via App (Cadastro Rápido)"""
    try:
        print(f"Cadastrando novo produto: {item.name}")
        
        # 1. Pega o primeiro Tenant (Para MVP)
        res_tenant = supabase.table("tenants").select("id").limit(1).execute()
        if not res_tenant.data:
             raise HTTPException(status_code=500, detail="Nenhum tenant encontrado no banco.")
        tenant_id = res_tenant.data[0]['id']

        # 2. Cria o produto
        new_prod = {
            "tenant_id": tenant_id,
            "name": item.name,
            "sku": f"APP-{os.urandom(2).hex().upper()}", # Gera SKU aleatório
            "current_price": item.price,
            "min_stock_level": 10,
            "last_restock_date": "now()" # Data de hoje
        }

        response = supabase.table("products").insert(new_prod).execute()
        
        return {"success": True, "product": response.data[0]}

    except Exception as e:
        print(f"Erro ao criar produto: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# ROTA 3: IA LÊ A FOTO (OCR + DATA) - ATUALIZADO
# ==========================================
@app.post("/analyze-receipt")
async def analyze_receipt(file: UploadFile = File(...)):
    print(f"Processando imagem: {file.filename}")
    
    temp_filename = "temp_receipt.jpg"
    with open(temp_filename, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        img_file = genai.upload_file(path=temp_filename, display_name="Nota Fiscal")

        # --- PROMPT ATUALIZADO PARA PEDIR A DATA ---
        prompt = """
        Atue como um especialista em auditoria de vendas agropecuárias.
        Analise esta imagem e extraia os dados.
        
        Procure explicitamente pela DATA da emissão da nota ou venda.

        Retorne APENAS um JSON válido nesta estrutura:
        {
            "items": [
                {
                    "product": "Descrição completa do produto",
                    "quantity": 0 (inteiro),
                    "unit_price": 0.00 (float com 2 casas),
                    "total": 0.00 (float com 2 casas)
                }
            ],
            "sale_date": "YYYY-MM-DD" (ou null se não encontrar data),
            "raw_text": "Transcrição do texto"
        }
        """

        print("Enviando para o Gemini...")
        response = model.generate_content([prompt, img_file])
        json_str = clean_json_response(response.text)
        print("Retorno da IA recebido.")
        
        data = json.loads(json_str)
        return {"success": True, "data": data}

    except Exception as e:
        print(f"Erro: {e}")
        return {"success": False, "error": str(e)}

# ==========================================
# ROTA 4: SALVAR VENDA (COM DATA CORRETA) - ATUALIZADO
# ==========================================
@app.post("/save-sale")
async def save_sale(item: ItemVenda):
    try:
        print(f"Salvando venda: {item.product} | Data: {item.sale_date}")
        
        # Se a IA não achou data, usa hoje. Se achou, usa a da IA.
        data_venda = item.sale_date if item.sale_date else datetime.now().strftime('%Y-%m-%d')

        data_to_insert = {
            "produto": item.product,
            "quantidade": item.quantity,
            "preco_unitario": item.unit_price,
            "total": item.total,
            "texto_bruto": item.raw_text,
            "created_at": data_venda, # Salva na data correta!
            "status": "pendente"
        }
        
        response = supabase.table("vendas_detectadas").insert(data_to_insert).execute()
        return {"success": True, "db_id": response.data[0]['id']}

    except Exception as e:
        print(f"Erro ao salvar: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)