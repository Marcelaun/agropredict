# 🚜 AgroPredict (MVP)

> **Inteligência de Varejo para o Setor Agropecuário**

![Project Status](https://img.shields.io/badge/Status-MVP%20Complete-success)
![Python](https://img.shields.io/badge/Backend-Python%203.10+-blue)
![AI](https://img.shields.io/badge/AI-Prophet%20%2B%20Gemini-purple)
![Database](https://img.shields.io/badge/Database-Supabase-green)

O **AgroPredict** é uma plataforma SaaS projetada para digitalizar e otimizar a gestão de estoque de revendas agropecuárias. Através de visão computacional e algoritmos preditivos, o sistema transforma notas fiscais em dados estratégicos, prevenindo rupturas de estoque e reduzindo perdas por validade.

---

## 📸 Screenshots

| Dashboard de Inteligência | Alertas de Negócio | Análise Preditiva |
|:---:|:---:|:---:|
| *(Coloque aqui o print do Dashboard Geral)* | *(Coloque aqui o print dos Cards de Alerta)* | *(Coloque aqui o print do Gráfico de Previsão)* |

---

## 🧠 Arquitetura e Inteligência

O diferencial do AgroPredict é sua abordagem **Híbrida de IA ("Safety Mode")**, projetada para operar com dados escassos de varejo real sem "alucinar".

### 1. Fluxo de Dados
1.  **Entrada:** App Mobile captura nota fiscal -> OCR/LLM (Gemini) extrai dados.
2.  **Processamento:** Trigger SQL atualiza estoque em tempo real (`Realtime`).
3.  **Análise:** Worker Python roda periodicamente analisando o histórico.

### 2. Motor de Previsão (Hybrid Forecasting)
O sistema não confia cegamente em modelos estatísticos. Utilizamos uma lógica ponderada:
* **Passado:** Utiliza **Facebook Prophet** para mapear sazonalidade histórica.
* **Futuro:** Aplica um mix de **70% Tendência Recente (Média Móvel)** + **30% Sazonalidade (IA)**.
* **Guardrails:** Produtos de baixo giro (ex: Selas) têm a previsão "achatada" automaticamente para evitar falsos positivos de tendência de alta.

### 3. Sistema de Alertas
O sistema classifica riscos financeiros em três níveis:
* 🔴 **Perda Real (Validade):** Prioridade máxima. Calcula quanto dinheiro é recuperável via promoção.
* 🟠 **Risco de Ruptura:** Detecta se o estoque atual dura menos de 5 dias baseado na demanda futura.
* 🟣 **Oportunidade (Excesso):** Identifica capital parado (estoque > 3 meses de demanda) e sugere liquidação.

---

## 🛠️ Tech Stack

* **Mobile:** React Native (Expo)
* **Backend:** Python (FastAPI)
* **AI/Data:** Pandas, Numpy, Facebook Prophet, Google Generative AI
* **Database:** Supabase (PostgreSQL)

---

## 🚀 Como Rodar Localmente

### Pré-requisitos
* Python 3.10+
* Conta no Supabase
* Chave de API do Google Gemini

### 1. Configuração do Backend

```bash
cd backend
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt