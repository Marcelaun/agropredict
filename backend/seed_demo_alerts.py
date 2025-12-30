import os
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
supabase: Client = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def seed_demo_data():
    print("🚜 GERANDO DADOS DE PRODUÇÃO (REALISTAS)...")

    try:
        tenant_res = supabase.table("tenants").select("id").limit(1).execute()
        if not tenant_res.data: return
        tenant_id = tenant_res.data[0]['id']
    except: return

    scenarios = [
        {
            "name": "Ração Premium (Demo Ruptura)", "price": 120.00, "stock": 5, 
            "base_sales": 5, "volatility": 2, # Vende média de 5, variando +/- 2
            "desc": "Ruptura Real"
        },
        {
            "name": "Sela de Couro (Demo Excesso)", "price": 450.00, "stock": 200, 
            "base_sales": 0.2, "volatility": 0, # Vende muito pouco
            "desc": "Excesso Real"
        },
        {
            "name": "Vacina Vencida (Demo Validade)", "price": 15.00, "stock": 50,
            "base_sales": 3, "volatility": 1,
            "desc": "Validade Real"
        }
    ]

    for item in scenarios:
        print(f"📦 Processando: {item['name']}...")

        # Limpeza (Cascata)
        existing = supabase.table("products").select("id").eq("name", item['name']).execute()
        if existing.data:
            p_id = existing.data[0]['id']
            supabase.table("sales_history").delete().eq("product_id", p_id).execute()
            supabase.table("price_alerts").delete().eq("product_id", p_id).execute()
            supabase.table("predictions").delete().eq("product_id", p_id).execute()
            supabase.table("products").delete().eq("id", p_id).execute()

        # Criar Produto
        prod_data = {
            "tenant_id": tenant_id, "name": item['name'], "sku": f"PROD-{random.randint(1000,9999)}",
            "current_price": item['price'], "min_stock_level": 10, "current_stock": item['stock'],
            "last_restock_date": "2023-01-01"
        }
        prod_res = supabase.table("products").insert(prod_data).execute()
        prod_id = prod_res.data[0]['id']

        # Gerar 2 Anos de Histórico (Realista)
        today = datetime.now()
        start_date = today - timedelta(days=730)
        sales_buffer = []
        curr = start_date
        
        while curr < today:
            qty = 0
            
            # Lógica de Vendas Agro Real
            is_weekend = curr.weekday() >= 5 # Sábado/Domingo
            day_of_month = curr.day
            is_payday_week = day_of_month <= 10 # Início do mês

            if item['base_sales'] < 1:
                # Produto de baixo giro (Sela): Venda ocasional, maior chance no pagamento
                chance = item['base_sales']
                if is_payday_week: chance *= 1.5
                if random.random() < chance: qty = 1
            else:
                # Produto de alto giro (Ração/Vacina)
                daily_base = item['base_sales']
                
                # Fatores reais
                if is_payday_week: daily_base *= 1.3 # Vende 30% a mais no pagamento
                if is_weekend: daily_base *= 0.6 # Cai 40% no fds
                
                # Ruído natural
                noise = random.randint(-item['volatility'], item['volatility'])
                qty = int(daily_base + noise)
                if qty < 0: qty = 0

            if qty > 0:
                sales_buffer.append({
                    "tenant_id": tenant_id, "product_id": prod_id, "sale_date": curr.strftime('%Y-%m-%d'),
                    "quantity": qty, "price_unit": item['price'], "source": "manual"
                })
            curr += timedelta(days=1)

        # Forçar venda ontem (para UI não ficar vazia)
        yesterday = today - timedelta(days=1)
        sales_buffer.append({
            "tenant_id": tenant_id, "product_id": prod_id, "sale_date": yesterday.strftime('%Y-%m-%d'),
            "quantity": int(item['base_sales']) if item['base_sales'] >= 1 else 1,
            "price_unit": item['price'], "source": "manual"
        })

        if sales_buffer:
            def chunks(l, n): 
                for i in range(0, len(l), n): yield l[i:i + n]
            for batch in chunks(sales_buffer, 1000):
                supabase.table("sales_history").insert(batch).execute()

        # Alerta Manual Vacina (Esse precisa ser forçado pois depende da data de validade física, não de IA)
        if "Vacina" in item['name']:
            supabase.table("price_alerts").insert({
                "tenant_id": tenant_id, "product_id": prod_id, "alert_type": "expiration",
                "current_stock": item['stock'], "suggested_price": item['price'] * 0.5,
                "projected_revenue": (item['price'] * 0.5) * item['stock'], "status": "pending"
            }).execute()

    print("✅ Dados Realistas Gerados!")

if __name__ == "__main__":
    seed_demo_data()