import os
import random
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client
import pandas as pd
import numpy as np

load_dotenv()

url: str = os.environ.get("SUPABASE_URL")
key: str = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def seed_database():
    print("🌱 Iniciando o plantio de dados...")

    # 1. Criar um Tenant (Revenda)
    tenant_data = {"name": "AgroJequitinhonha Ltda", "cnpj": "12345678000199", "plan_type": "pro"}
    res = supabase.table("tenants").insert(tenant_data).execute()
    tenant_id = res.data[0]['id']
    print(f"✅ Revenda criada: {tenant_id}")

    # 2. Criar Produtos
    products = [
        {"name": "Vacina Aftosa 50ml", "sku": "VAC-AFT-50", "category": "vacina"},
        {"name": "Ivermectina 500ml", "sku": "IVER-500", "category": "medicamento"},
        {"name": "Sal Mineral 30kg", "sku": "SAL-30", "category": "nutricao"}
    ]
    
    products_ids = []
    for prod in products:
        prod['tenant_id'] = tenant_id
        res = supabase.table("products").insert(prod).execute()
        products_ids.append(res.data[0]['id'])
    
    print("✅ Produtos criados.")

    # 3. Gerar Histórico de Vendas (1 ano para trás)
    # Vamos simular SAZONALIDADE: Picos em Maio (5) e Novembro (11) para a Vacina
    
    sales_data = []
    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    
    vacina_id = products_ids[0] # Assumindo que vacina é o primeiro
    
    current_date = start_date
    while current_date <= end_date:
        # Lógica de Sazonalidade da Aftosa
        month = current_date.month
        is_campaign = month in [5, 11] # Maio e Novembro
        
        # Vendas da Vacina
        base_sales = random.randint(10, 20)
        if is_campaign:
            base_sales = random.randint(150, 300) # Explode venda na campanha
            
        if base_sales > 0:
            sales_data.append({
                "tenant_id": tenant_id,
                "product_id": vacina_id,
                "sale_date": current_date.strftime("%Y-%m-%d"),
                "quantity": base_sales,
                "source": "manual"
            })
            
        # Vendas de outros produtos (Aleatório constante)
        for pid in products_ids[1:]:
            if random.random() > 0.7: # 30% de chance de vender
                sales_data.append({
                    "tenant_id": tenant_id,
                    "product_id": pid,
                    "sale_date": current_date.strftime("%Y-%m-%d"),
                    "quantity": random.randint(1, 10),
                    "source": "manual"
                })
        
        current_date += timedelta(days=1)

    # Inserir em lotes (Batch insert) para não travar
    batch_size = 100
    for i in range(0, len(sales_data), batch_size):
        batch = sales_data[i:i+batch_size]
        supabase.table("sales_history").insert(batch).execute()
        print(f"📦 Inserindo lote {i} a {i+batch_size}...")

    print("🌳 Plantio concluído! Banco populado com sucesso.")

if __name__ == "__main__":
    seed_database()