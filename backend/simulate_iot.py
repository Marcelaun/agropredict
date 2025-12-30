import time
import random
import os
from dotenv import load_dotenv
from supabase import create_client, Client

# 1. Configuração
load_dotenv()
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(url, key)

DEVICE_ID = "GELADEIRA-VACINA-01"

def get_simulated_temperature():
    """
    Simula o comportamento de uma geladeira de vacinas.
    - Normal: flutua entre 2.5°C e 7.5°C (com ruído natural)
    - Surto de Erro: 10% de chance de simular porta aberta (> 10°C)
    """
    # Chance de falha (porta aberta)
    if random.random() < 0.1: 
        print("⚠️ SIMULANDO PORTA ABERTA/FALHA!")
        return round(random.uniform(9.0, 15.0), 2)
    
    # Funcionamento normal
    return round(random.uniform(2.5, 7.5), 2)

def run_iot_simulator():
    print(f"📡 Iniciando Simulador IoT ({DEVICE_ID})...")
    print("Pressione CTRL+C para parar.")
    
    try:
        while True:
            temp = get_simulated_temperature()
            
            data = {
                "device_id": DEVICE_ID,
                "temperature": temp
            }
            
            # Envia para o Supabase
            try:
                supabase.table("fridge_telemetry").insert(data).execute()
                
                # Feedback visual no terminal
                status_icon = "🟢" if 2 <= temp <= 8 else "🔴"
                print(f"{status_icon} Enviado: {temp}°C | Device: {DEVICE_ID}")
                
            except Exception as e:
                print(f"❌ Erro de conexão: {e}")

            # Espera 5 segundos antes da próxima leitura
            time.sleep(5)
            
    except KeyboardInterrupt:
        print("\n🛑 Simulador desligado.")

if __name__ == "__main__":
    run_iot_simulator()