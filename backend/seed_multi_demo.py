import os
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def seed_multi_product():
    print("✨ Iniciando Geração (Com Data de Estoque Real)...")

    # 1. Obter Tenant
    res_tenant = supabase.table("tenants").select("id").limit(1).execute()
    if not res_tenant.data:
        print("❌ Erro: Nenhum Tenant encontrado.")
        return
    tenant_id = res_tenant.data[0]['id']

    # 2. Produtos
    demo_products = [
        {"name": "Vacina Aftosa 50ml", "behavior": "seasonal_vaccine", "base_qty": 20},
        {"name": "Sal Mineral 30kg", "behavior": "linear", "base_qty": 35},
        {"name": "Ivermectina 500ml", "behavior": "rainy_season", "base_qty": 15}
    ]

    start_date = datetime.now() - timedelta(days=730) 
    end_date_total = datetime.now() + timedelta(days=180)
    today = datetime.now()

    for prod_info in demo_products:
        print(f"\n📦 Processando: {prod_info['name']}...")
        
        # 🟢 GERA UMA DATA DE ENTRADA ALEATÓRIA (Entre 30 e 90 dias atrás)
        days_ago = random.randint(30, 90)
        restock_date = (datetime.now() - timedelta(days=days_ago)).isoformat()

        # Criar/Pegar Produto (Agora com last_restock_date)
        res_prod = supabase.table("products").select("id").eq("name", prod_info['name']).execute()
        
        if res_prod.data:
            product_id = res_prod.data[0]['id']
            # Atualiza a data de entrada do produto existente
            supabase.table("products").update({"last_restock_date": restock_date}).eq("id", product_id).execute()
        else:
            # Cria novo com data de entrada
            new_prod = supabase.table("products").insert({
                "tenant_id": tenant_id,
                "name": prod_info['name'],
                "sku": f"DEMO-{random.randint(1000,9999)}",
                "current_price": 10.0,
                "min_stock_level": 50,
                "last_restock_date": restock_date # <--- AQUI
            }).execute()
            product_id = new_prod.data[0]['id']

        # (O resto do script de vendas/previsões continua igual...)
        # Limpar dados antigos
        supabase.table("sales_history").delete().eq("product_id", product_id).execute()
        supabase.table("predictions").delete().eq("product_id", product_id).execute()

        current_date = start_date
        sales_batch = []
        preds_batch = []

        while current_date <= end_date_total:
            date_str = current_date.strftime('%Y-%m-%d')
            month = current_date.month
            qty = prod_info['base_qty']
            
            if prod_info['behavior'] == 'seasonal_vaccine':
                if 4 <= month <= 5: qty += 40
                elif 10 <= month <= 11: qty += 50
                qty += random.randint(-5, 5) 
            elif prod_info['behavior'] == 'linear':
                qty += random.randint(-2, 8) 
            elif prod_info['behavior'] == 'rainy_season':
                if month in [10, 11, 12, 1, 2]: qty += 25
                qty += random.randint(-3, 3)
            qty = max(1, qty)

            if current_date <= today:
                sales_batch.append({
                    "tenant_id": tenant_id, "product_id": product_id, "sale_date": date_str,
                    "quantity": qty, "price_unit": 10.0, "source": "manual"
                })
                predicted_qty = int(qty * random.uniform(0.95, 1.05))
            else:
                predicted_qty = int(qty * random.uniform(0.90, 1.10))

            preds_batch.append({
                "tenant_id": tenant_id, "product_id": product_id, "predicted_date": date_str,
                "suggested_quantity": predicted_qty, "confidence_score": 95.0, "campaign_name": "Forecast"
            })
            current_date += timedelta(days=1)

        def chunks(lst, n):
            for i in range(0, len(lst), n): yield lst[i:i + n]

        for batch in chunks(sales_batch, 1000): supabase.table("sales_history").insert(batch).execute()
        for batch in chunks(preds_batch, 1000): supabase.table("predictions").insert(batch).execute()

    print("\n✅ SUCESSO! Dados de estoque atualizados.")

if __name__ == "__main__":
    seed_multi_product()