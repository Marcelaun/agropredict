import os
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from supabase import create_client
import xgboost as xgb
from datetime import datetime

load_dotenv()
supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def optimize_prices():
    print("🤖 XGBoost: Iniciando Otimização de Preços...")

    # 1. Carregar Dados Históricos
    res = supabase.table("sales_history").select("*").execute()
    df = pd.DataFrame(res.data)
    
    if 'unit_price' not in df.columns:
        print("❌ Erro: Coluna unit_price não encontrada no histórico.")
        return

    # Converter datas
    df['sale_date'] = pd.to_datetime(df['sale_date'])
    df['month'] = df['sale_date'].dt.month
    df['day_of_week'] = df['sale_date'].dt.dayofweek

    # 2. Loop por Produto
    unique_products = df['product_id'].unique()
    
    alerts_to_create = []
    
    for pid in unique_products:
        # Filtrar dados do produto
        df_prod = df[df['product_id'] == pid].copy()
        if len(df_prod) < 50: continue # Ignora se tiver poucos dados

        # 3. Preparar Features (X) e Target (y)
        # X = [Preço, Mês, Dia da Semana]
        # y = Quantidade Vendida
        X = df_prod[['unit_price', 'month', 'day_of_week']]
        y = df_prod['quantity']

        # 4. Treinar Modelo XGBoost
        model = xgb.XGBRegressor(objective='reg:squarederror', n_estimators=100)
        model.fit(X, y)

        # 5. SIMULAÇÃO DE CENÁRIOS (Achar o Preço Ótimo)
        # Vamos testar preços de R$ 3.00 a R$ 25.00 (ajuste conforme o produto real)
        current_price = df_prod['unit_price'].mean() # Preço médio atual
        
        best_price = current_price
        best_revenue = 0
        current_revenue_estimated = 0

        # Cria cenários de teste (ex: -30% a +30% do preço atual)
        test_prices = np.linspace(current_price * 0.7, current_price * 1.3, 20)
        
        # Mês atual para prever agora
        current_month = datetime.now().month
        current_dow = datetime.now().weekday()

        for price in test_prices:
            # Prever demanda com esse preço
            input_data = pd.DataFrame([[price, current_month, current_dow]], columns=['unit_price', 'month', 'day_of_week'])
            predicted_qty = model.predict(input_data)[0]
            
            # Calcular Receita Esperada
            revenue = price * predicted_qty
            
            if revenue > best_revenue:
                best_revenue = revenue
                best_price = price

            if abs(price - current_price) < 0.1:
                current_revenue_estimated = revenue

       # 6. Gerar Alerta se valer a pena mudar
        # Só sugere se aumentar a receita (ou se a receita atual for zero e a nova for positiva)
        should_alert = False
        growth_percent = 0
        
        if current_revenue_estimated > 0:
            if best_revenue > current_revenue_estimated * 1.10: # +10%
                should_alert = True
                growth_percent = (best_revenue / current_revenue_estimated - 1) * 100
        elif best_revenue > 0:
            should_alert = True
            growth_percent = 100 # Se era 0 e virou algo, cresceu 100% (simbólico)

        if should_alert:
            print(f"💡 Produto {pid}: Preço Atual {current_price:.2f} -> Sugerido {best_price:.2f} (Receita +{growth_percent:.1f}%)")
            
            # Buscar info do produto
            prod_info = supabase.table("products").select("tenant_id").eq("id", pid).single().execute().data
            
            alerts_to_create.append({
                "tenant_id": prod_info['tenant_id'],
                "product_id": pid,
                "alert_type": "smart_pricing", 
                "days_to_expire": 30, 
                "current_stock": 100, 
                "suggested_price": float(round(best_price, 2)),
                "projected_revenue": float(round(best_revenue, 2)),
                "status": "pending"
            })

    # 7. Salvar Alertas
    if alerts_to_create:
        # Limpar alertas antigos de IA
        supabase.table("price_alerts").delete().eq("alert_type", "smart_pricing").execute()
        supabase.table("price_alerts").insert(alerts_to_create).execute()
        print(f"✅ {len(alerts_to_create)} sugestões de preço XGBoost salvas!")

if __name__ == "__main__":
    optimize_prices()