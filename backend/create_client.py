import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

# ATENÇÃO: Use a SERVICE_ROLE KEY aqui, não a ANON KEY
# A Service Role permite criar usuários administrativos
url = os.environ.get("SUPABASE_URL")
service_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") 

if not service_key:
    print("❌ Erro: Adicione SUPABASE_SERVICE_ROLE_KEY no seu .env")
    exit()

supabase: Client = create_client(url, service_key)

def create_new_tenant():
    print("🏭 --- CRIADOR DE EMPRESAS (AGROPREDICT) ---")
    
    # 1. Dados da Empresa
    company_name = input("Nome da Empresa (ex: Agroboi): ")
    vertical = input("Vertical (agro, pharma, retail): ") or "agro"
    
    # 2. Dados do Dono
    email = input("Email do Admin: ")
    password = input("Senha Temporária: ")
    
    print("\n⏳ Criando estrutura...")

    try:
        # Passo A: Criar o Tenant (Empresa) na tabela
        tenant_res = supabase.table("tenants").insert({
            "name": company_name,
            "vertical": vertical,
            "subscription_status": "active"
        }).execute()
        
        tenant_id = tenant_res.data[0]['id']
        print(f"✅ Empresa '{company_name}' criada! ID: {tenant_id}")

        # Passo B: Criar o Usuário de Auth (Login)
        # Usamos auth.admin para criar sem precisar confirmar email
        user_res = supabase.auth.admin.create_user({
            "email": email,
            "password": password,
            "email_confirm": True
        })
        
        user_id = user_res.user.id
        print(f"✅ Usuário de Login criado! ID: {user_id}")

        # Passo C: Vincular Usuário à Empresa (Profile)
        profile_res = supabase.table("profiles").insert({
            "id": user_id,
            "tenant_id": tenant_id,
            "full_name": f"Admin {company_name}",
            "role": "owner"
        }).execute()
        
        print("✅ Perfil vinculado com sucesso!")
        print("\n🎉 TUDO PRONTO!")
        print(f"Entregue para o cliente: {email} / {password}")

    except Exception as e:
        print(f"❌ Erro ao criar cliente: {e}")

if __name__ == "__main__":
    create_new_tenant()