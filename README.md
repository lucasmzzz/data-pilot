# Data Pilot — Análise Inteligente de Vendas com Agentes de IA

Aplicação em Python que combina um painel interativo de vendas (**Streamlit** + **Plotly**) com um agente conversacional via **Groq** (`llama-3.3-70b-versatile`) utilizando **Function Calling**.

## Funcionalidades
- **Tratamento de dados (`src/prepare_data.py`):** conversão de datas, padronização de status, remoção de duplicados e cálculo de receita.
- **Métricas (`src/metrics.py`):** receita total, receita por categoria, total de pedidos, ticket médio, clientes únicos, receita média por cliente, taxa de cancelamento, top cidades e métricas por período.
- **Chat inteligente (`src/agent.py`):** consulta as métricas reais via Function Calling com histórico de conversa e tratamento de erros.

## Como Executar (Windows PowerShell)

```powershell
git clone [https://github.com/lucasmzzz/data-pilot.git](https://github.com/lucasmzzz/data-pilot.git)
cd data-pilot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python -m src.prepare_data
streamlit run app.py