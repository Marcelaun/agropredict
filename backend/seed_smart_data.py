import os
import random
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
# Conecta ao Supabase
supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def seed_smart_history():
    print("🧠 Gerando histórico inteligente para XGBoost...")

    # 1. Pegar produtos existentes
    products = supabase.table("products").select("*").execute().data
    if not products: 
        return print("❌ Erro: Crie produtos primeiro!")
    
    # Preços base (referência) para a simulação
    base_prices = {
        'Vacina': 6.00,
        'Ivermectina': 18.00,
        'Sal': 45.00
    }

    sales_data = []
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365) # 1 ano de histórico
    current_date = start_date

    print("📅 Calculando vendas dia a dia...")

    while current_date <= end_date:
        for product in products:
            # Identificar preço base pelo nome (ou usa 10.00 se não achar)
            base_price = 10.00
            for key, val in base_prices.items():
                if key in product['name']: base_price = val

            # --- SIMULAÇÃO DE PREÇO DINÂMICO ---
            # Gera uma variação aleatória de +/- 20% no preço
            price_variation = random.uniform(0.8, 1.2) 
            simulated_price = round(base_price * price_variation, 2)

            # --- ELASTICIDADE DE PREÇO (A Mágica da IA) ---
            # Lógica: Preço baixo (variation < 1) -> Demanda SOBE.
            elasticity_factor = 1 / (price_variation ** 2) 
            
            # Sazonalidade (Ex: Vacina explode em Maio/Nov)
            seasonality = 1.0
            if "Vacina" in product['name'] and current_date.month in [5, 11]:
                seasonality = 5.0 # Vende 5x mais

            # Calcular Quantidade Final
            base_demand = random.randint(5, 15)
            final_quantity = int(base_demand * elasticity_factor * seasonality)

            # Só adiciona se teve venda
            if final_quantity > 0:
                sales_data.append({
                    "tenant_id": product['tenant_id'],
                    "product_id": product['id'],
                    "sale_date": current_date.strftime("%Y-%m-%d"),
                    "quantity": final_quantity,
                    "unit_price": simulated_price, # Fundamental para o XGBoost
                    "source": "manual"
                })
        
        current_date += timedelta(days=1)

    # --- CORREÇÃO DO ERRO AQUI EMBAIXO ---
    print("🧹 Limpando histórico antigo...")
    # Usamos um UUID padrão 'vazio' para a comparação funcionar
    supabase.table("sales_history").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()
    
    print(f"📦 Inserindo {len(sales_data)} registros inteligentes...")
    
    # Inserção em lotes (Batch) para não travar a conexão
    batch_size = 500
    for i in range(0, len(sales_data), batch_size):
        batch = sales_data[i:i+batch_size]
        supabase.table("sales_history").insert(batch).execute()

    print("✅ Dados Prontos para o XGBoost!")

if __name__ == "__main__":
    seed_smart_history()