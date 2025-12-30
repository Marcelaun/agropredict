import os
import time
import pandas as pd
from prophet import Prophet
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import datetime, timedelta
import numpy as np

load_dotenv()
supabase: Client = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def run_ai_forecast():
    print(f"🤖 [IA] Ciclo Híbrido Anti-Overfitting - {datetime.now()}")

    try:
        response = supabase.table("products").select("*, price_alerts(alert_type)").execute()
        products = response.data
    except Exception as e:
        print(f"❌ Erro: {e}")
        return

    print(f"📦 Processando {len(products)} produtos...")

    for product in products:
        p_name = product['name']
        p_id = product['id']
        p_tenant = product['tenant_id']
        p_stock = product.get('current_stock', 0) or 0
        p_price = product.get('current_price', 0) or 10.0

        # 1. Histórico
        sales_res = supabase.table("sales_history").select("sale_date, quantity").eq("product_id", p_id).order("sale_date", desc=False).execute()
        sales_data = sales_res.data
        if len(sales_data) < 10: 
            print(f"⚠️  {p_name}: Dados insuficientes ({len(sales_data)} registros)")
            continue 

        # 2. Preparar DataFrame
        df = pd.DataFrame(sales_data)
        df['ds'] = pd.to_datetime(df['sale_date'])
        df['y'] = df['quantity']
        df = df.groupby('ds')['y'].sum().reset_index()

        # --- DIAGNÓSTICO APRIMORADO ---
        # Calcular MÚLTIPLAS métricas para identificar comportamento real
        
        # A) Média GERAL (Todo o histórico)
        overall_avg = df['y'].mean()
        
        # B) Média dos últimos 30 dias (Pode estar inflada por sazonalidade)
        last_30 = df.tail(30)
        recent_avg = last_30['y'].mean()
        if pd.isna(recent_avg): recent_avg = 0
        
        # C) Média dos últimos 90 dias (Mais estável, ignora picos pontuais)
        last_90 = df.tail(90)
        mid_term_avg = last_90['y'].mean()
        if pd.isna(mid_term_avg): mid_term_avg = 0
        
        # D) Desvio padrão (Mede volatilidade)
        volatility = df['y'].std()
        
        # === NOVA LÓGICA DE CLASSIFICAÇÃO ===
        # Produto de BAIXO GIRO: Até 1 venda/dia NA MÉDIA DE 90 DIAS
        # (Isso evita que um pico recente engane o sistema)
        # Usa <= para incluir produtos que vendem exatamente 1/dia
        is_low_volume = mid_term_avg <= 1.0
        
        # Log de diagnóstico (útil para debug)
        print(f"📊 {p_name}:")
        print(f"   - Média Geral: {overall_avg:.2f}/dia")
        print(f"   - Média 90d: {mid_term_avg:.2f}/dia")
        print(f"   - Média 30d: {recent_avg:.2f}/dia")
        print(f"   - Volatilidade: {volatility:.2f}")
        print(f"   - Classificação: {'🐢 BAIXO GIRO' if is_low_volume else '🚀 ALTO GIRO'}")

        try:
            # Prophet com configuração mais conservadora
            m = Prophet(
                daily_seasonality=False, 
                weekly_seasonality=True, 
                yearly_seasonality=True, 
                changepoint_prior_scale=0.01,  # REDUZIDO de 0.05 para 0.01 (mais conservador)
                seasonality_mode='multiplicative'  # Melhor para dados esparsos
            )
            m.fit(df)
            future = m.make_future_dataframe(periods=120) 
            forecast = m.predict(future)

            # 3. LIMPEZA TOTAL ANTES DE INSERIR (Crítico!)
            # Deleta TODAS as previsões deste produto (não importa a data)
            try:
                # Primeiro: Contar quantas existem
                count_res = supabase.table("predictions").select("id", count="exact").eq("product_id", p_id).execute()
                old_count = count_res.count if count_res.count else 0
                
                # Segundo: Deletar TODAS (sem filtro de data)
                if old_count > 0:
                    delete_res = supabase.table("predictions").delete().eq("product_id", p_id).execute()
                    print(f"   🗑️  Deletadas {old_count} previsões antigas")
                
                # Terceiro: Verificar se realmente limpou
                verify_res = supabase.table("predictions").select("id", count="exact").eq("product_id", p_id).execute()
                remaining = verify_res.count if verify_res.count else 0
                if remaining > 0:
                    print(f"   ⚠️  ATENÇÃO: Ainda restam {remaining} previsões! Pode haver problema de RLS.")
                
            except Exception as del_err:
                print(f"   ❌ ERRO CRÍTICO ao deletar: {del_err}")
            
            predictions_to_save = []
            today = datetime.now()
            total_demand_30d = 0

            for _, row in forecast.iterrows():
                date_obj = row['ds'].to_pydatetime()
                date_str = row['ds'].strftime('%Y-%m-%d')
                raw_qty = row['yhat']
                if raw_qty < 0: raw_qty = 0

                final_qty = 0

                # === LÓGICA HÍBRIDA APRIMORADA ===
                
                # CASO A: PASSADO (Linha Roxa)
                if date_obj < today:
                    final_qty = raw_qty
                
                # CASO B: FUTURO (Linha Cinza) - AQUI ESTÁ A MÁGICA
                else:
                    if is_low_volume:
                        # 🐢 PRODUTOS DE BAIXO GIRO (Sela de Couro)
                        # Estratégia: Ignorar Prophet, usar média histórica estável
                        final_qty = mid_term_avg  # Usa média de 90 dias (mais confiável)
                        
                    else:
                        # 🚀 PRODUTOS DE ALTO GIRO (Ração, Vacina)
                        # Estratégia: Mix conservador com TETO DE SEGURANÇA
                        
                        # Mix 70% média recente + 30% Prophet (mais peso na realidade)
                        mixed_forecast = (recent_avg * 0.7) + (raw_qty * 0.3)
                        
                        # TETO DE SEGURANÇA (Anti-Explosão)
                        # A previsão NÃO PODE ser maior que:
                        # - 2x a média recente, OU
                        # - Média + 3 desvios padrão (limite estatístico de 99.7%)
                        safety_ceiling = max(
                            recent_avg * 2.0,
                            recent_avg + (3 * volatility)
                        )
                        
                        # Aplica o teto
                        final_qty = min(mixed_forecast, safety_ceiling)
                    
                    # Soma demanda dos próximos 30 dias para os Cards
                    if date_obj <= (today + timedelta(days=30)):
                        total_demand_30d += final_qty

                # Arredonda e garante mínimo de 0
                final_qty = max(0, round(final_qty))
                
                predictions_to_save.append({
                    "tenant_id": p_tenant, 
                    "product_id": p_id, 
                    "predicted_date": date_str,
                    "suggested_quantity": final_qty, 
                    "confidence_score": 0.95
                })

            # Batch Insert
            def chunks(l, n):
                for i in range(0, len(l), n): yield l[i:i + n]
            for batch in chunks(predictions_to_save, 500):
                supabase.table("predictions").insert(batch).execute()

            # 4. Geração de Alertas (Mantida a lógica original)
            if "Vacina Vencida" not in p_name:
                 supabase.table("price_alerts").delete().eq("product_id", p_id).eq("status", "pending").neq("alert_type", "expiration").execute()
                 
                 # Alerta de Excesso
                 if total_demand_30d > 0 and p_stock > (total_demand_30d * 2.5): 
                    sugg = round(p_price * 0.85, 2)
                    rev = round(sugg * (p_stock - total_demand_30d), 2)
                    if rev > 50:
                        supabase.table("price_alerts").insert({
                            "tenant_id": p_tenant, "product_id": p_id, "alert_type": "smart_pricing",
                            "current_stock": p_stock, "suggested_price": sugg, "projected_revenue": rev, 
                            "status": "pending", "created_at": datetime.now().isoformat()
                        }).execute()

                 # Alerta de Ruptura
                 daily_est = total_demand_30d / 30
                 if daily_est > 0 and p_stock < (daily_est * 5): 
                    risk = round(p_price * (total_demand_30d - p_stock), 2)
                    if risk > 0:
                        supabase.table("price_alerts").insert({
                            "tenant_id": p_tenant, "product_id": p_id, "alert_type": "restock",
                            "current_stock": p_stock, "suggested_price": p_price, "projected_revenue": risk, 
                            "status": "pending", "created_at": datetime.now().isoformat()
                        }).execute()

            print(f"   ✅ Previsão gerada: Demanda 30d = {total_demand_30d:.1f} unidades")

        except Exception as ex:
            print(f"   ❌ Erro em {p_name}: {ex}")

    print("🏁 Ciclo concluído.\n")

if __name__ == "__main__":
    while True:
        run_ai_forecast()
        time.sleep(300)  # 5 minutos