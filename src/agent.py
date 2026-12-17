import json
import os
from dotenv import load_dotenv
from openai import OpenAI
from src import metrics

load_dotenv()

SYSTEM_PROMPT = (
    "Você é o Data Pilot, um assistente de análise de vendas em português. "
    "SEMPRE use as ferramentas disponíveis para obter números antes de responder. "
    "Nunca invente ou estime valores. Formate valores monetários em reais (R$)."
)

TOOLS = [
    {"type": "function", "function": {"name": "receita_total", "description": "Receita total de pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "total_pedidos", "description": "Quantidade total de pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "ticket_medio", "description": "Ticket médio dos pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "clientes_unicos", "description": "Quantidade de clientes únicos com pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "taxa_cancelamento", "description": "Taxa percentual de pedidos cancelados.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "receita_media_por_cliente", "description": "Receita média por cliente único nos pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "top_cidades", "description": "Ranking das cidades que mais vendem por receita.", "parameters": {"type": "object", "properties": {"limite": {"type": "integer"}}}}},
    {"type": "function", "function": {"name": "metricas_por_periodo", "description": "Métricas de vendas em um período (YYYY-MM-DD).", "parameters": {"type": "object", "properties": {"data_inicio": {"type": "string"}, "data_fim": {"type": "string"}}, "required": ["data_inicio", "data_fim"]}}},
]

TOOL_MAP = {
    "receita_total": metrics.receita_total,
    "total_pedidos": metrics.total_pedidos,
    "ticket_medio": metrics.ticket_medio,
    "clientes_unicos": metrics.clientes_unicos,
    "taxa_cancelamento": metrics.taxa_cancelamento,
    "receita_media_por_cliente": metrics.receita_media_por_cliente,
    "top_cidades": metrics.top_cidades,
    "metricas_por_periodo": metrics.metricas_por_periodo,
}


def ask_agent(pergunta: str) -> str:
    api_key = os.getenv("OPENROUTER_API_KEY")
    model = os.getenv("OPENROUTER_MODEL", "openrouter/free")
    if not api_key:
        return "Configure a variável OPENROUTER_API_KEY no arquivo .env para usar o chat."

    client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": pergunta}]

    response = client.chat.completions.create(model=model, messages=messages, tools=TOOLS, tool_choice="auto")
    msg = response.choices[0].message
    if not msg.tool_calls:
        return msg.content or "Não consegui gerar uma resposta."

    messages.append(msg)
    for call in msg.tool_calls:
        fn_name = call.function.name
        fn_args = json.loads(call.function.arguments or "{}")
        func = TOOL_MAP.get(fn_name)
        result = func(**fn_args) if func else {"erro": f"Ferramenta desconhecida: {fn_name}"}
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})

    final = client.chat.completions.create(model=model, messages=messages)
    return final.choices[0].message.content or "Resposta vazia do modelo."
