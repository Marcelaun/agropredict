import os
from dotenv import load_dotenv
from supabase import create_client, Client
import pandas as pd
from prophet import Prophet
import matplotlib.pyplot as plt

load_dotenv()
supabase = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))

def run_prediction():
    print("🔮 Lendo dados do Supabase...")
    
    # 1. Buscar dados (Idealmente filtrar pelo Tenant e Produto Vacina)
    response = supabase.table("sales_history").select("*").execute()
    df = pd.DataFrame(response.data)
    
    # 2. Filtrar só Vacina (Aftosa)
    # Obs: Na vida real, você buscaria o ID certo. Aqui vamos pegar o que tem mais vendas.
    top_product = df['product_id'].value_counts().idxmax()
    df_product = df[df['product_id'] == top_product]
    
    print(f"Analisando produto ID: {top_product} (Provável Vacina)")

    # 3. Preparar para o Prophet (Colunas obrigatórias: ds, y)
    df_prophet = df_product[['sale_date', 'quantity']].rename(columns={'sale_date': 'ds', 'quantity': 'y'})
    
    # 4. Treinar Modelo
    m = Prophet()
    m.add_country_holidays(country_name='BR') # Adiciona feriados BR
    m.fit(df_prophet)
    
    # 5. Prever o futuro (Próximos 60 dias)
    future = m.make_future_dataframe(periods=60)
    forecast = m.predict(future)
    
    # 6. Mostrar resultado (Simples print dos próximos picos)
    print("\n--- PREVISÃO PARA OS PRÓXIMOS DIAS ---")
    print(forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(10))
    
    # Opcional: Plotar gráfico
    m.plot(forecast)
    plt.show()

if __name__ == "__main__":
    run_prediction()