import os
import pandas as pd
import numpy as np
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client

# --- CONFIGURAÇÃO ---
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

FILE_PATH = "vendas_legado.csv"

# --- FUNÇÕES DE LIMPEZA (A Mágica) ---

def clean_currency_brazil(value):
    """
    Transforma '1.200,50' (texto BR) em 1200.50 (float Python)
    """
    if pd.isna(value): return 0.0
    # Remove ponto de milhar e troca vírgula por ponto
    clean_val = str(value).replace('.', '').replace(',', '.')
    try:
        return float(clean_val)
    except:
        return 0.0

def find_header_row(file_path, encoding='utf-8'):
    """
    Lê o arquivo linha a linha até achar onde começam os dados reais.
    Procura pela coluna chave 'DESCRICAO_PRODUTO' ou similar.
    """
    with open(file_path, 'r', encoding=encoding) as f:
        lines = f.readlines()
        
    for i, line in enumerate(lines):
        # Critério: A linha que tiver essas palavras é o cabeçalho
        if 'DATA' in line.upper() and 'PRODUTO' in line.upper():
            print(f"🔎 Cabeçalho encontrado na linha {i+1}")
            return i
    return 0 # Se não achar, assume que é a primeira

def import_legacy_data():
    print("🚀 Iniciando Importação Robusta...")

    # 1. Pega o Tenant (Empresa)
    res_tenant = supabase.table("tenants").select("id").limit(1).execute()
    if not res_tenant.data:
        print("❌ Erro: Crie uma empresa (tenant) no banco antes.")
        return
    tenant_id = res_tenant.data[0]['id']

    # 2. Detecta onde começa a tabela (pula o lixo do topo)
    # Tenta ler com encoding 'latin1' (comum no Brasil) se utf-8 falhar
    try:
        header_row = find_header_row(FILE_PATH, encoding='utf-8')
        encoding = 'utf-8'
    except UnicodeDecodeError:
        header_row = find_header_row(FILE_PATH, encoding='latin1')
        encoding = 'latin1'

    # 3. Lê o CSV usando Pandas
    # sep=';' -> Importante para arquivos brasileiros
    df = pd.read_csv(FILE_PATH, sep=';', skiprows=header_row, encoding=encoding)

    # 4. Limpeza de Dados (Sanitização)
    # Remove linhas que não tenham produto (ex: rodapé)
    df = df.dropna(subset=['DESCRICAO_PRODUTO'])
    
    # Converte Data BR (DD/MM/AAAA) para SQL (AAAA-MM-DD)
    df['DATA_SQL'] = pd.to_datetime(df['DATA_MOV'], format='%d/%m/%Y', errors='coerce').dt.strftime('%Y-%m-%d')
    
    # Converte Dinheiro BR
    df['PRECO_FLOAT'] = df['VALOR_UNITARIO_R$'].apply(clean_currency_brazil)
    
    print(f"📊 Processando {len(df)} registros válidos...")

    # Cache para não buscar produtos repetidos no banco toda hora
    product_map = {} 

    count_new = 0
    count_sales = 0

    for index, row in df.iterrows():
        # Ignora linhas com data inválida (lixo)
        if pd.isna(row['DATA_SQL']): continue

        prod_name = row['DESCRICAO_PRODUTO'].strip()
        sku_legacy = row['COD_ITEM']
        
        # A. Resolve o Produto (Busca ou Cria)
        if prod_name not in product_map:
            # Tenta buscar no banco
            res = supabase.table("products").select("id").eq("name", prod_name).eq("tenant_id", tenant_id).execute()
            
            if res.data:
                product_map[prod_name] = res.data[0]['id']
            else:
                # Cria novo
                print(f"   🆕 Cadastrando: {prod_name}")
                new_prod = supabase.table("products").insert({
                    "tenant_id": tenant_id,
                    "name": prod_name,
                    "sku": sku_legacy, 
                    "current_price": row['PRECO_FLOAT'],
                    "min_stock_level": 10,
                    # Simulamos que chegou 90 dias atrás para ter histórico
                    "last_restock_date": (datetime.now() - pd.Timedelta(days=90)).isoformat()
                }).execute()
                product_map[prod_name] = new_prod.data[0]['id']
                count_new += 1
        
        product_id = product_map[prod_name]

        # B. Insere a Venda
        sale_data = {
            "tenant_id": tenant_id,
            "product_id": product_id,
            "sale_date": row['DATA_SQL'],
            "quantity": int(row['QTD_VENDA']),
            "price_unit": row['PRECO_FLOAT'],
            "source": "manual"
        }
        
        supabase.table("sales_history").insert(sale_data).execute()
        count_sales += 1

    print("-" * 30)
    print(f"✅ IMPORTAÇÃO CONCLUÍDA!")
    print(f"📦 Produtos Novos Criados: {count_new}")
    print(f"💰 Vendas Importadas: {count_sales}")

if __name__ == "__main__":
    import_legacy_data()