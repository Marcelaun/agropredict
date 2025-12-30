import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()
supabase: Client = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def force_clean():
    print("🧹 LIMPEZA FORÇADA DE PREVISÕES ANTIGAS...")
    
    # Buscar a Sela de Couro
    prod_res = supabase.table("products").select("id, name").eq("name", "Sela de Couro (Demo Excesso)").execute()
    
    if not prod_res.data:
        print("❌ Produto não encontrado!")
        return
    
    product_id = prod_res.data[0]['id']
    product_name = prod_res.data[0]['name']
    
    print(f"📦 Produto: {product_name}")
    print(f"🔑 ID: {product_id}")
    
    # Contar quantas previsões existem
    count_res = supabase.table("predictions").select("id", count="exact").eq("product_id", product_id).execute()
    total = count_res.count if count_res.count else 0
    
    print(f"📊 Previsões encontradas: {total}")
    
    if total > 0:
        # DELETAR TUDO
        delete_res = supabase.table("predictions").delete().eq("product_id", product_id).execute()
        print(f"🗑️  DELETADAS {len(delete_res.data) if delete_res.data else total} previsões!")
        
        # Verificar se limpou
        verify_res = supabase.table("predictions").select("id", count="exact").eq("product_id", product_id).execute()
        remaining = verify_res.count if verify_res.count else 0
        
        if remaining == 0:
            print("✅ LIMPEZA CONCLUÍDA! Agora rode o ai_service.py novamente.")
        else:
            print(f"⚠️  ATENÇÃO: Ainda restam {remaining} registros. Pode haver problema de permissão no Supabase.")
    else:
        print("✅ Já está limpo! Rode o ai_service.py para gerar novas previsões.")

if __name__ == "__main__":
    force_clean()