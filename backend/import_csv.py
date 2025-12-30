import os
import pandas as pd
from dotenv import load_dotenv
from supabase import create_client, Client

# Configuração
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def import_csv_data(file_path, tenant_id_target):
    print(f"📥 Lendo arquivo: {file_path}...")
    
    # Lê o CSV usando Pandas
    df = pd.read_csv(file_path)
    
    print(f"📊 Encontradas {len(df)} vendas. Iniciando importação...")

    # Cache de produtos para não buscar no banco toda hora
    product_map = {} # {'Nome do Produto': 'UUID'}

    for index, row in df.iterrows():
        product_name = row['produto']
        
        # 1. Descobre o ID do produto (ou cria se não existir)
        if product_name not in product_map:
            res = supabase.table("products").select("id").eq("name", product_name).eq("tenant_id", tenant_id_target).execute()
            
            if res.data:
                product_map[product_name] = res.data[0]['id']
            else:
                # Cria produto novo automaticamente
                print(f"   🆕 Criando produto novo: {product_name}")
                new_prod = supabase.table("products").insert({
                    "tenant_id": tenant_id_target,
                    "name": product_name,
                    "sku": f"IMP-{index}", # SKU temporário
                    "current_price": row['preco'],
                    "min_stock_level": 10
                }).execute()
                product_map[product_name] = new_prod.data[0]['id']
        
        product_id = product_map[product_name]

        # 2. Insere a venda no Histórico
        sale_data = {
            "tenant_id": tenant_id_target,
            "product_id": product_id,
            "sale_date": pd.to_datetime(row['data']).strftime('%Y-%m-%d'),
            "quantity": int(row['qtd']),
            "price_unit": float(row['preco']),
            "source": "csv_import"
        }
        
        supabase.table("sales_history").insert(sale_data).execute()
        
        if index % 10 == 0:
            print(f"   ✅ Processado {index}/{len(df)}")

    print("🏁 Importação Concluída com Sucesso!")

# --- EXECUÇÃO ---
if __name__ == "__main__":
    # Pega o primeiro tenant só para teste (na vida real você escolheria o ID do cliente)
    res_tenant = supabase.table("tenants").select("id").limit(1).execute()
    my_tenant = res_tenant.data[0]['id']
    
    # Rode isso quando tiver o arquivo CSV pronto
    import_csv_data("vendas_antigas.csv", my_tenant)
    print("Script pronto para uso. Descomente a última linha para rodar.")