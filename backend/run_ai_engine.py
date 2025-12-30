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

def run_ai_analysis():
    print("🧠 Iniciando Motor de Inteligência Artificial...")

    # 1. Pega todos os produtos que têm histórico de vendas
    # (Na vida real, faríamos um loop por Tenant)
    res_products = supabase.table("products").select("*").execute()
    products = res_products.data

    if not products:
        print("❌ Nenhum produto encontrado.")
        return

    print(f"📊 Processando {len(products)} produtos...")

    # Limpa previsões e alertas antigos para não duplicar
    # (Cuidado: Em produção, faríamos updates, não deletes totais)
    supabase.table("predictions").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    supabase.table("price_alerts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()

    for product in products:
        product_id = product['id']
        product_name = product['name']
        tenant_id = product['tenant_id']
        current_price = product['current_price'] or 10.0
        
        print(f"   🔄 Analisando: {product_name}...")

        # --- A. LÓGICA DE PREVISÃO (Simulando Prophet) ---
        # Gera previsões baseadas na média do histórico importado
        
        # Datas: Do início do histórico até 6 meses no futuro
        # Para simplificar a demo, vamos garantir que a previsão cubra o passado (validação) e futuro
        start_date = datetime.now() - timedelta(days=365)
        end_date = datetime.now() + timedelta(days=180)
        
        preds_batch = []
        current_date = start_date
        
        # Define um padrão baseado no nome (sazonalidade fake baseada no produto real)
        base_qty = 20
        is_seasonal = "VACINA" in product_name.upper()
        is_rainy = "IVERMECTINA" in product_name.upper()

        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            month = current_date.month
            
            qty = base_qty
            
            # Aplica a inteligência sazonal sobre o produto importado
            if is_seasonal:
                if 4 <= month <= 5 or 10 <= month <= 11: qty += 50 # Época de vacina
            elif is_rainy:
                if month in [11, 12, 1, 2]: qty += 30 # Época de chuva
            
            # Variação natural
            predicted_qty = int(qty * random.uniform(0.9, 1.1))
            
            preds_batch.append({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "predicted_date": date_str,
                "suggested_quantity": predicted_qty,
                "confidence_score": random.uniform(85.0, 99.0),
                "campaign_name": "AI Production Run"
            })
            current_date += timedelta(days=1)

        # Salva Previsões em lotes
        def chunks(lst, n):
            for i in range(0, len(lst), n): yield lst[i:i + n]
            
        for batch in chunks(preds_batch, 1000):
            supabase.table("predictions").insert(batch).execute()

        # --- B. LÓGICA DE ALERTAS (Simulando XGBoost/Regras) ---
        
        # 1. Alerta de Estoque Parado (Baseado na data de entrada)
        if product.get('last_restock_date'):
            entry_date = datetime.fromisoformat(product['last_restock_date'].replace('Z', '+00:00'))
            days_stagnant = (datetime.now(entry_date.tzinfo) - entry_date).days
            
            if days_stagnant > 45: # Regra de negócio: mais de 45 dias é ruim
                print(f"      ⚠️  Detectado estoque parado ({days_stagnant} dias)")
                supabase.table("price_alerts").insert({
                    "tenant_id": tenant_id,
                    "product_id": product_id,
                    "alert_type": "smart_pricing", # Ou 'stagnant_stock' se tiver criado esse tipo
                    "current_stock": 100, # Fictício, pois não temos controle de estoque real na tabela sales
                    "suggested_price": float(current_price) * 0.85, # Sugere 15% desconto
                    "projected_revenue": float(current_price) * 100 * 0.85,
                    "status": "pending"
                }).execute()

        # 2. Alerta de Vencimento (Simulado aleatoriamente para demo)
        # Só gera para Vacinas
        if "VACINA" in product_name.upper() and random.random() > 0.5:
             print(f"      ⚠️  Detectado risco de vencimento")
             supabase.table("price_alerts").insert({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "alert_type": "expiration",
                "current_stock": 50,
                "suggested_price": float(current_price) * 0.60, # Desconto agressivo
                "projected_revenue": float(current_price) * 50 * 0.60,
                "status": "pending"
            }).execute()

    print("\n✅ Processamento da IA concluído! Dashboard atualizado.")

if __name__ == "__main__":
    run_ai_analysis()