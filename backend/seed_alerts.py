# backend/seed_alerts.py
import os
import random
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY") # Use a service_role key
supabase: Client = create_client(url, key)

def generate_alerts():
    print("🚨 Iniciando varredura de estoque (Simulação)...")

    # 1. Pegar produtos e tenant
    products = supabase.table("products").select("*").execute().data
    if not products:
        print("❌ Nenhum produto encontrado.")
        return
    
    tenant_id = products[0]['tenant_id']

    # 2. Limpar alertas antigos
    supabase.table("price_alerts").delete().neq("id", "00000000-0000-0000-0000-000000000000").execute()

    alerts_to_insert = []

    # 3. Simular Cenário 1: Vacina Vencendo (Urgente)
    alerts_to_insert.append({
        "tenant_id": tenant_id,
        "product_id": products[0]['id'], # Vacina
        "alert_type": "expiration",
        "days_to_expire": 5,
        "current_stock": 50,
        "suggested_price": 4.90, # IA sugere baixar preço
        "projected_revenue": 245.00,
        "status": "pending"
    })

    # 4. Simular Cenário 2: Excesso de Estoque (Medicamento)
    if len(products) > 1:
        alerts_to_insert.append({
            "tenant_id": tenant_id,
            "product_id": products[1]['id'], # Ivermectina
            "alert_type": "high_stock",
            "days_to_expire": 120,
            "current_stock": 500, # Muito estoque parado
            "suggested_price": 12.50,
            "projected_revenue": 6250.00,
            "status": "pending"
        })

    # 5. Salvar
    supabase.table("price_alerts").insert(alerts_to_insert).execute()
    print(f"✅ Gerados {len(alerts_to_insert)} alertas críticos de estoque.")

if __name__ == "__main__":
    generate_alerts()