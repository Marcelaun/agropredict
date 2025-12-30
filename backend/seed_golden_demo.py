import os
import random
import math
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def seed_golden_demo():
    print("✨ Iniciando Geração de Dados Demo (Gold)...")

    # 1. Limpar dados antigos para não misturar
    print("🧹 Limpando tabelas...")
    try:
        res = supabase.table("sales_history").select("*").limit(1).execute()
        if not res.data:
            print("❌ Erro: Precisa ter pelo menos 1 venda para pegar os IDs.")
            return
        
        base = res.data[0]
        tenant_id = base['tenant_id']
        product_id = base['product_id']
        
        supabase.table("sales_history").delete().eq("product_id", product_id).execute()
        supabase.table("predictions").delete().eq("product_id", product_id).execute()
        
    except Exception as e:
        print(f"⚠️ Aviso na limpeza: {e}")

    # 2. Configurar Datas
    start_date = datetime(2023, 1, 1)
    end_date_history = datetime.now()
    end_date_future = datetime.now() + timedelta(days=90)

    current_date = start_date
    sales_batch = []
    predictions_batch = []
    
    print(f"📅 Gerando dados para o Produto ID: {product_id}")

    def get_seasonal_factor(date):
        month = date.month
        base = 20
        seasonality = 0
        if 4 <= month <= 5: seasonality = 30 # Maio
        elif 10 <= month <= 11: seasonality = 40 # Novembro
        
        weekend_drop = 0
        if date.weekday() >= 5: weekend_drop = -10
        
        return max(5, base + seasonality + weekend_drop + random.randint(-5, 5))

    # 3. Loop Principal
    while current_date <= end_date_future:
        real_qty = int(get_seasonal_factor(current_date))
        date_str = current_date.strftime('%Y-%m-%d')
        
        if current_date <= end_date_history:
            # VENDAS REAIS (Passado)
            sales_batch.append({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "sale_date": date_str,
                "quantity": real_qty,
                "price_unit": 10.0,
                "source": "manual" # 🟢 CORRIGIDO AQUI: Usando 'manual' para passar na trava do banco
            })
            
            # PREVISÃO PASSADA (Backtesting)
            ai_error = random.uniform(0.85, 1.15) 
            predicted_qty = int(real_qty * ai_error)
            
            predictions_batch.append({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "predicted_date": date_str,
                "suggested_quantity": predicted_qty,
                "confidence_score": 90.0,
                "campaign_name": "Backtesting"
            })

        else:
            # PREVISÃO FUTURA
            predicted_qty = int(get_seasonal_factor(current_date))
            predictions_batch.append({
                "tenant_id": tenant_id,
                "product_id": product_id,
                "predicted_date": date_str,
                "suggested_quantity": predicted_qty,
                "confidence_score": 85.0,
                "campaign_name": "Previsão Futura"
            })

        current_date += timedelta(days=1)

    # 4. Inserção
    def chunks(lst, n):
        for i in range(0, len(lst), n):
            yield lst[i:i + n]

    print(f"💾 Salvando {len(sales_batch)} vendas e {len(predictions_batch)} previsões...")

    total_sales = 0
    for batch in chunks(sales_batch, 500):
        supabase.table("sales_history").insert(batch).execute()
        total_sales += len(batch)
        print(f"   Vendas processadas: {total_sales}")

    total_preds = 0
    for batch in chunks(predictions_batch, 500):
        supabase.table("predictions").insert(batch).execute()
        total_preds += len(batch)
        print(f"   Previsões processadas: {total_preds}")

    print("✅ Sucesso! Dados de Ouro gerados.")

if __name__ == "__main__":
    seed_golden_demo()