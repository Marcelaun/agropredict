import os
import random
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv
from supabase import create_client, Client

# --- CONFIGURAÇÃO ---
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def fix_history_full():
    print("🚜 Iniciando Correção Total de Histórico (365 Dias)...")

    # 1. Buscar os produtos problemáticos
    # Pegamos ID e Tenant para poder apagar e recriar corretamente
    res = supabase.table("products").select("id, tenant_id, name, current_price").ilike("name", "%Adubo%").execute()
    adubos = res.data
    
    res2 = supabase.table("products").select("id, tenant_id, name, current_price").ilike("name", "%Milho%").execute()
    milhos = res2.data

    target_products = adubos + milhos

    if not target_products:
        print("❌ Nenhum produto encontrado.")
        return

    print(f"📦 Ajustando {len(target_products)} produtos: {[p['name'] for p in target_products]}")

    # 2. LIMPEZA: Apagar histórico antigo desses produtos para não duplicar
    print("🧹 Limpando histórico antigo (pode demorar um pouco)...")
    for product in target_products:
        # Apaga vendas manuais antigas desse produto
        supabase.table("sales_history").delete().eq("product_id", product['id']).eq("source", "manual").execute()

    # 3. GERAÇÃO: Criar 365 dias de dados
    print("🌱 Gerando 1 ano de vendas...")
    today = datetime.now()
    start_date = today - timedelta(days=365) # 1 Ano atrás!
    
    sales_buffer = []

    for product in target_products:
        print(f"   🔄 Processando: {product['name']}...")
        
        current_date = start_date
        while current_date < today:
            month = current_date.month
            
            # --- Lógica de Venda Realista ---
            qty = 0
            price = product['current_price'] or 50.0

            if "Milho" in product['name']:
                # Milho vende o ano todo, mas vende mais na seca
                chance = 0.7
                base_qty = random.randint(5, 20)
            else:
                # Adubo (Sazonal): Vende MUITO no plantio (Out/Nov/Dez) e pouco no resto
                is_plantio = month in [10, 11, 12, 1]
                chance = 0.8 if is_plantio else 0.3
                base_qty = random.randint(10, 30) if is_plantio else random.randint(1, 5)

            if random.random() < chance:
                sales_buffer.append({
                    "tenant_id": product['tenant_id'],
                    "product_id": product['id'],
                    "sale_date": current_date.strftime('%Y-%m-%d'),
                    "quantity": base_qty,
                    "price_unit": price,
                    "source": "manual"
                })
            
            current_date += timedelta(days=1)

    # 4. INSERÇÃO EM MASSA
    print(f"💾 Salvando {len(sales_buffer)} registros no banco...")
    
    def chunks(lst, n):
        for i in range(0, len(lst), n): yield lst[i:i + n]

    for batch in chunks(sales_buffer, 1000):
        try:
            supabase.table("sales_history").insert(batch).execute()
            print("   ...lote inserido.")
        except Exception as e:
            print(f"   ⚠️ Erro lote: {e}")

    print("✅ Histórico Completo Gerado! Agora rode o ai_service.py")

if __name__ == "__main__":
    fix_history_full()