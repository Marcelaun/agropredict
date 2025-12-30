# backend/evaluate_model.py
import os
import pandas as pd
from supabase import create_client, Client
from prophet import Prophet
from prophet.diagnostics import cross_validation, performance_metrics
from prophet.plot import plot_cross_validation_metric
import matplotlib.pyplot as plt
from dotenv import load_dotenv

# Configuração (Mesma do seed)
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

def evaluate():
    print("📊 Baixando dados reais para avaliação...")
    response = supabase.table("sales_history").select("*").execute()
    df = pd.DataFrame(response.data)

    # Filtrar produto mais vendido (Vacina)
    top_product = df['product_id'].value_counts().idxmax()
    df = df[df['product_id'] == top_product]
    
    # Preparar DataFrame
    df_prophet = df[['sale_date', 'quantity']].rename(columns={'sale_date': 'ds', 'quantity': 'y'})
    df_prophet['ds'] = pd.to_datetime(df_prophet['ds'])

    print("🧠 Treinando modelo...")
    m = Prophet()
    m.add_country_holidays(country_name='BR')
    m.fit(df_prophet)

    print("⏳ Realizando Cross-Validation (Isso pode demorar um pouco)...")
    # initial: Tamanho do treino inicial (ex: 180 dias)
    # period: A cada quanto tempo fazer um novo teste (ex: a cada 30 dias)
    # horizon: Quantos dias tentar prever no futuro (ex: 30 dias)
    df_cv = cross_validation(m, initial='180 days', period='30 days', horizon='30 days')

    print("📈 Calculando métricas de performance...")
    df_p = performance_metrics(df_cv)
    
    # Exibir as métricas médias
    print("\n--- RELATÓRIO DE PERFORMANCE ---")
    print(df_p[['horizon', 'mae', 'mape', 'rmse']].head())
    
    mean_mae = df_p['mae'].mean()
    mean_mape = df_p['mape'].mean() * 100
    
    print(f"\nRESUMO FINAL:")
    print(f"Erro Médio Absoluto (MAE): {mean_mae:.2f} unidades")
    print(f"Erro Percentual (MAPE): {mean_mape:.2f}%")
    
    if mean_mape < 20:
        print("✅ O modelo está EXCELENTE (Erro < 20%)")
    elif mean_mape < 40:
        print("⚠️ O modelo está RAZOÁVEL (Erro < 40%)")
    else:
        print("❌ O modelo precisa de ajustes.")

    # Gerar gráfico de erro
    print("💾 Salvando gráfico de erro (mape.png)...")
    fig = plot_cross_validation_metric(df_cv, metric='mape')
    plt.savefig('mape_analysis.png')

if __name__ == "__main__":
    evaluate()