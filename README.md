# Data Pilot — Análise Inteligente de Vendas com Agentes de IA

Aplicação em Python que combina um painel interativo de vendas (**Streamlit** + **Plotly**) com um agente conversacional via **OpenRouter** (`openrouter/free`) utilizando **Function Calling**.

## Funcionalidades e Melhorias
- **Tratamento de dados (`src/prepare_data.py`):** conversão de datas, padronização de status, remoção de duplicados e cálculo da coluna `receita`.
- **Métricas (`src/metrics.py`):** receita total, total de pedidos, ticket médio, clientes únicos e taxa de cancelamento.
- **Melhorias adicionadas:**
  1. Receita média por cliente (`receita_media_por_cliente`).
  2. Gráfico de Top 5 cidades por receita (`top_cidades`).
  3. Ferramenta com parâmetros de período (`metricas_por_periodo`).

## Como Executar
```bash
git clone [https://github.com/lucasmzzz/data-pilot.git](https://github.com/lucasmzzz/data-pilot.git)
cd data-pilot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m src.prepare_data
streamlit run app.py