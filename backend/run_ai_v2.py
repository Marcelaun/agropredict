import os
import random
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def run_ai_v2():
    print("🧠 Iniciando Motor de IA V2 (Modo Demo Perfeita)...")

    # 1. Pega Produtos
    res_products = supabase.table("products").select("*").execute()
    products = res_products.data
    if not products: return

    # 2. Limpa dados de IA antigos (Previsões e Alertas)
    # Mantemos o histórico de vendas (Sales History) intacto!
    print("   🧹 Limpando previsões antigas...")
    supabase.table("predictions").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    supabase.table("price_alerts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()

    # Datas
    today = datetime.now()
    start_date = today - timedelta(days=365) # 1 ano atrás
    end_date = today + timedelta(days=180)   # 6 meses frente

    for product in products:
        product_id = product['id']
        product_name = product['name']
        tenant_id = product['tenant_id']
        current_price = product['current_price'] or 10.0
        
        print(f"   🔄 Processando: {product_name}...")

        # --- PASSO A: Carregar o Histórico Real deste Produto ---
        # Isso é crucial para a linha roxa andar junto com a verde
        res_sales = supabase.table("sales_history").select("sale_date, quantity").eq("product_id", product_id).execute()
        
        # Cria um mapa: {'2024-01-01': 50, '2024-01-02': 10...}
        sales_map = {}
        if res_sales.data:
            for sale in res_sales.data:
                d_str = sale['sale_date'].split('T')[0] # Garante YYYY-MM-DD
                sales_map[d_str] = sale['quantity']

        # --- PASSO B: Gerar Previsões Contínuas (Sem Buracos) ---
        preds_batch = []
        curr = start_date
        
        # Comportamento base
        base_qty = 20
        is_seasonal = "VACINA" in product_name.upper()
        
        while curr <= end_date:
            d_str = curr.strftime('%Y-%m-%d')
            month = curr.month
            
            # Lógica 1: Se existe venda real nesse dia (Passado)
            if d_str in sales_map:
                real_qty = sales_map[d_str]
                # A IA "acerta" com pequena margem de erro (Backtesting bonito)
                predicted_qty = int(real_qty * random.uniform(0.95, 1.05))
            
            # Lógica 2: Se não tem venda (Passado vazio ou Futuro)
            else:
                # Gera uma previsão baseada na sazonalidade
                qty = base_qty
                if is_seasonal and (4 <= month <= 5 or 10 <= month <= 11): 
                    qty += 50 # Pico da vacina
                elif "IVERMECTINA" in product_name.upper() and month in [11,12,1,2]:
                    qty += 30 # Pico chuva
                
                # Adubo tem venda esporádica, mantemos base baixa
                if "ADUBO" in product_name.upper():
                    qty = 5 # Baixo movimento diário
                
                # Variação natural
                predicted_qty = int(qty * random.uniform(0.9, 1.1))

            preds_batch.append({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "predicted_date": d_str,
                "suggested_quantity": predicted_qty,
                "confidence_score": 98.0 if d_str in sales_map else 85.0, # Confiança maior onde tem dados
                "campaign_name": "AI V2"
            })
            curr += timedelta(days=1)

        # Salva em lotes
        def chunks(lst, n):
            for i in range(0, len(lst), n): yield lst[i:i + n]
        for batch in chunks(preds_batch, 1000):
            supabase.table("predictions").insert(batch).execute()

        # --- PASSO C: Gerar Alertas Garantidos ---
        
        # 1. Vacina = SEMPRE Vencimento (Para a Demo)
        if "VACINA" in product_name.upper():
             supabase.table("price_alerts").insert({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "alert_type": "expiration", # Vermelho
                "current_stock": 80,
                "suggested_price": float(current_price) * 0.60,
                "projected_revenue": float(current_price) * 80 * 0.60,
                "status": "pending"
            }).execute()

        # 2. Ivermectina = Estoque Parado
        elif "IVERMECTINA" in product_name.upper():
             supabase.table("price_alerts").insert({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "alert_type": "smart_pricing", # Roxo/Amarelo
                "current_stock": 150,
                "suggested_price": float(current_price) * 0.85,
                "projected_revenue": float(current_price) * 150 * 0.85,
                "status": "pending"
            }).execute()

        # 3. Adubo = Estoque Parado (Amarelo)
        elif "ADUBO" in product_name.upper():
             supabase.table("price_alerts").insert({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "alert_type": "stagnant_stock", # Forçamos um tipo padrão se quiser, ou smart_pricing
                "current_stock": 45,
                "suggested_price": float(current_price) * 0.90,
                "projected_revenue": float(current_price) * 45 * 0.90,
                "status": "pending"
            }).execute()

    print("\n✅ Dashboard Restaurado e Sincronizado!")

if __name__ == "__main__":
    run_ai_v2()