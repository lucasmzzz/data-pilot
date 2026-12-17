import json
import os
from dotenv import load_dotenv
from openai import APIError, AuthenticationError, OpenAI, RateLimitError
from src import metrics

load_dotenv()

SYSTEM_PROMPT = (
    "Você é o Data Pilot, um assistente de análise de vendas em português. "
    "SEMPRE use as ferramentas disponíveis para obter números antes de responder. "
    "Nunca invente ou estime valores. Formate valores monetários em reais (R$)."
)

TOOLS = [
    {"type": "function", "function": {"name": "receita_total", "description": "Receita total de pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "receita_por_categoria", "description": "Ranking de todas as categorias ordenadas por receita total de pedidos concluídos.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "total_pedidos", "description": "Quantidade total de pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "ticket_medio", "description": "Ticket médio dos pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "clientes_unicos", "description": "Quantidade de clientes únicos com pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "taxa_cancelamento", "description": "Taxa percentual de pedidos cancelados.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "receita_media_por_cliente", "description": "Receita média por cliente único nos pedidos concluídos.", "parameters": {"type": "object", "properties": {"categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "top_cidades", "description": "Ranking das cidades que mais vendem por receita.", "parameters": {"type": "object", "properties": {"limite": {"type": "integer"}, "categoria": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "metricas_por_periodo", "description": "Métricas de vendas em um período (YYYY-MM-DD).", "parameters": {"type": "object", "properties": {"data_inicio": {"type": "string"}, "data_fim": {"type": "string"}}, "required": ["data_inicio", "data_fim"]}}},
]

TOOL_MAP = {
    "receita_total": metrics.receita_total,
    "receita_por_categoria": metrics.receita_por_categoria,
    "total_pedidos": metrics.total_pedidos,
    "ticket_medio": metrics.ticket_medio,
    "clientes_unicos": metrics.clientes_unicos,
    "taxa_cancelamento": metrics.taxa_cancelamento,
    "receita_media_por_cliente": metrics.receita_media_por_cliente,
    "top_cidades": metrics.top_cidades,
    "metricas_por_periodo": metrics.metricas_por_periodo,
}

PLACEHOLDER_KEYS = {"", "sua_chave_aqui", "your_api_key_here"}


def _resolve_api_key(api_key: str | None = None) -> str | None:
    key = (api_key or os.getenv("OPENROUTER_API_KEY") or "").strip()
    if key.lower() in PLACEHOLDER_KEYS:
        return None
    return key


def ask_agent(
    pergunta: str,
    api_key: str | None = None,
    model: str | None = None,
    history: list[dict] | None = None,
) -> str:
    resolved_key = _resolve_api_key(api_key)
    resolved_model = (model or os.getenv("OPENROUTER_MODEL") or "openrouter/free").strip()

    if not resolved_key:
        return "Informe uma chave válida da OpenRouter na barra lateral ou no arquivo `.env` (`OPENROUTER_API_KEY`)."

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=resolved_key,
        default_headers={"X-Title": "Data Pilot"},
    )

    messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history:
        for item in history[-6:]:
            if item.get("role") in {"user", "assistant"} and item.get("content"):
                messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": pergunta})

    try:
        response = client.chat.completions.create(
            model=resolved_model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        if not msg.tool_calls:
            return msg.content or "Não consegui gerar uma resposta."

        messages.append(msg)
        for call in msg.tool_calls:
            fn_name = call.function.name
            try:
                fn_args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                fn_args = {}

            func = TOOL_MAP.get(fn_name)
            try:
                result = func(**fn_args) if func else {"erro": f"Ferramenta desconhecida: {fn_name}"}
            except Exception as exc:
                result = {"erro": f"Falha ao executar {fn_name}: {exc}"}

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result, ensure_ascii=False),
            })

        final = client.chat.completions.create(model=resolved_model, messages=messages)
        return final.choices[0].message.content or "Resposta vazia do modelo."

    except AuthenticationError:
        return "Chave da API inválida ou não autorizada. Verifique sua `OPENROUTER_API_KEY`."
    except RateLimitError:
        return "Limite de requisições atingido no momento. Aguarde alguns segundos e tente novamente."
    except APIError as exc:
        return f"Erro na comunicação com a API: {exc.message}"
    except Exception as exc:
        return f"Ocorreu um erro inesperado ao consultar o agente: {exc}"
