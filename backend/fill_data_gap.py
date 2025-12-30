import os
import random
import pandas as pd
from dotenv import load_dotenv
from supabase import create_client, Client
from datetime import datetime, timedelta

# 1. Configuração
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def fill_gap():
    print("🚧 Iniciando Operação Tapa-Buraco (2025)...")

    # 2. Descobrir qual produto e tenant estamos usando
    # Pegamos uma venda qualquer existente para copiar os IDs
    response = supabase.table("sales_history").select("*").limit(10).execute()
    
    if not response.data:
        print("❌ Erro: Não há nenhuma venda no banco para usar de modelo.")
        return

    # Pega os dados do primeiro produto encontrado para manter consistência
    sample = response.data[0]
    tenant_id = sample['tenant_id']
    product_id = sample['product_id']
    price_unit = sample.get('price_unit', 10.0) # Preço padrão se não tiver

    print(f"📦 Preenchendo dados para o Produto ID: {product_id}")
    print(f"🏢 Tenant ID: {tenant_id}")

    # 3. Definir o período do "Buraco"
    # Vamos preencher de 01/02/2025 até 30/11/2025
    start_date = datetime(2025, 2, 1)
    end_date = datetime(2025, 11, 30)
    
    current_date = start_date
    new_sales = []

    print(f"📅 Gerando vendas de {start_date.strftime('%d/%m/%Y')} até {end_date.strftime('%d/%m/%Y')}...")

    while current_date <= end_date:
        # Lógica de Venda Aleatória (Simulando vida real)
        # Varia entre 5 e 25 unidades (baseado no seu gráfico verde atual)
        qty = random.randint(5, 25)

        # Adiciona um pico aleatório a cada ~30 dias (Simulando um dia bom de vendas)
        if random.random() < 0.05: 
            qty += random.randint(10, 20)

        sale_record = {
            "tenant_id": tenant_id,
            "product_id": product_id,
            "sale_date": current_date.strftime('%Y-%m-%d'),
            "quantity": qty,
            "price_unit": price_unit,
            "source": "manual", # Marcando como manual/simulado
            "created_at": datetime.now().isoformat()
        }
        
        new_sales.append(sale_record)
        current_date += timedelta(days=1)

    # 4. Inserir no Banco (Em lotes para não travar)
    batch_size = 100
    total_inserted = 0

    print(f"💾 Salvando {len(new_sales)} registros no Supabase...")

    for i in range(0, len(new_sales), batch_size):
        batch = new_sales[i : i + batch_size]
        try:
            supabase.table("sales_history").insert(batch).execute()
            total_inserted += len(batch)
            print(f"   Processado: {total_inserted}/{len(new_sales)}")
        except Exception as e:
            print(f"❌ Erro no lote {i}: {e}")

    print("✅ Sucesso! O buraco no gráfico foi preenchido.")
    print("👉 Agora rode o 'python job_sync_ai.py' novamente para a IA aprender com esses novos dados!")

if __name__ == "__main__":
    fill_gap()