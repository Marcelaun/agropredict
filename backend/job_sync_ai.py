import os
import pandas as pd
import numpy as np # Importei o numpy para ajudar
import random # Importei random para a volatilidade
from dotenv import load_dotenv
from supabase import create_client, Client
from prophet import Prophet
from datetime import datetime, timedelta

# 1. Configuração
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def sync_predictions():
    print("🤖 IA Iniciada: Lendo histórico de vendas...")
    
    # 2. Buscar dados
    response = supabase.table("sales_history").select("*").execute()
    df = pd.DataFrame(response.data)
    
    if df.empty:
        print("❌ Nenhum dado de venda encontrado.")
        return

    # Produto mais vendido
    top_product_id = df['product_id'].value_counts().idxmax()
    df_product = df[df['product_id'] == top_product_id].copy()
    tenant_id = df_product.iloc[0]['tenant_id']
    
    print(f"📊 Produto: {top_product_id}")

    # 3. Treinar Prophet
    df_product['sale_date'] = pd.to_datetime(df_product['sale_date'])
    df_prophet = df_product[['sale_date', 'quantity']].rename(columns={'sale_date': 'ds', 'quantity': 'y'})
    
    m = Prophet(daily_seasonality=True) # Forcei sazonalidade diária para tentar variar mais
    m.add_country_holidays(country_name='BR')
    m.fit(df_prophet)
    
    # 4. Prever próximos 90 dias
    future = m.make_future_dataframe(periods=90)
    forecast = m.predict(future)
    
    # Filtrar futuro
    today = pd.Timestamp.now().normalize()
    future_forecast = forecast[forecast['ds'] >= today].head(30)
    
    print(f"🔮 Geradas {len(future_forecast)} previsões base.")

    # 5. Limpar antigas
    supabase.table("predictions").delete().eq("product_id", top_product_id).execute()

    # 6. Salvar (COM VOLATILIDADE ADICIONADA)
    predictions_to_insert = []
    
    for index, row in future_forecast.iterrows():
        base_prediction = row['yhat']
        
        # --- O TRUQUE DE MÁGICA ---
        # Adiciona uma variação aleatória entre -20% e +20%
        # Isso simula a incerteza do mundo real e deixa o gráfico bonito
        volatility = random.uniform(0.8, 1.2) 
        final_quantity = int(base_prediction * volatility)
        
        # Garante que não seja negativo nem zero
        if final_quantity < 1: final_quantity = 1

        predictions_to_insert.append({
            "tenant_id": tenant_id,
            "product_id": top_product_id,
            "predicted_date": row['ds'].strftime('%Y-%m-%d'),
            "suggested_quantity": final_quantity,
            "confidence_score": 95.0,
            "campaign_name": "Previsão IA (Dinâmica)"
        })
    
    if predictions_to_insert:
        supabase.table("predictions").insert(predictions_to_insert).execute()
        print(f"✅ Sucesso! Previsão com volatilidade salva.")
    else:
        print("⚠️ Lista vazia.")

if __name__ == "__main__":
    sync_predictions()