import os
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from src.agent import ask_agent
from src.metrics import (
    load_data,
    receita_media_por_cliente,
    receita_total,
    taxa_cancelamento,
    ticket_medio,
    top_cidades,
    total_pedidos,
)
from src.prepare_data import CLEAN_PATH, prepare_data

load_dotenv()

st.set_page_config(page_title="Data Pilot", layout="wide")


def format_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def get_default_secret(name: str, fallback: str = "") -> str:
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.getenv(name, fallback)


if not CLEAN_PATH.exists():
    prepare_data()

df = load_data()

st.sidebar.title("Data Pilot")
menu = st.sidebar.radio("Navegação", ["Painel de Vendas", "Conversar com os Dados"])

with st.sidebar.expander("Configuração da IA", expanded=False):
    default_key = get_default_secret("OPENROUTER_API_KEY", "")
    if default_key.strip().lower() in {"sua_chave_aqui", "your_api_key_here"}:
        default_key = ""
    api_key_input = st.text_input(
        "OpenRouter API Key",
        value=default_key,
        type="password",
        placeholder="sk-or-v1-...",
    )
    model_input = st.text_input(
        "Modelo",
        value=get_default_secret("OPENROUTER_MODEL", "openrouter/free"),
    )

if menu == "Painel de Vendas":
    st.title("Painel de Vendas")
    categorias = ["Todas"] + sorted(df["categoria"].dropna().unique().tolist())
    cat = st.sidebar.selectbox("Filtrar por categoria", categorias)
    filtro = None if cat == "Todas" else cat

    rec = receita_total(filtro)["receita_total"]
    ped = total_pedidos(filtro)["total_pedidos"]
    tkt = ticket_medio(filtro)["ticket_medio"]
    rec_cli = receita_media_por_cliente(filtro)["receita_media_por_cliente"]
    canc = taxa_cancelamento(filtro)["taxa_cancelamento_percentual"]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Receita Total", format_brl(rec))
    c2.metric("Pedidos Concluídos", f"{ped}")
    c3.metric("Ticket Médio", format_brl(tkt))
    c4.metric("Receita / Cliente", format_brl(rec_cli))
    c5.metric("Taxa de Cancelamento", f"{canc:.1f}%")

    df_conc = df[df["status"] == "concluido"].copy()
    if filtro:
        df_conc = df_conc[df_conc["categoria"] == filtro]
    df_conc["mes"] = df_conc["data"].dt.to_period("M").astype(str)

    col_g1, col_g2 = st.columns(2)
    with col_g1:
        receita_mensal = df_conc.groupby("mes", as_index=False)["receita"].sum()
        fig_mes = px.bar(
            receita_mensal,
            x="mes",
            y="receita",
            title=f"Receita Mensal ({cat})",
            labels={"mes": "Mês", "receita": "Receita (R$)"},
            text_auto=".2s",
        )
        st.plotly_chart(fig_mes, use_container_width=True)

    with col_g2:
        cidades = top_cidades(5, filtro)["top_cidades"]
        fig_cid = px.bar(
            cidades,
            x="cidade",
            y="receita",
            title=f"Top 5 Cidades por Receita ({cat})",
            labels={"cidade": "Cidade", "receita": "Receita (R$)"},
            text_auto=".2s",
        )
        st.plotly_chart(fig_cid, use_container_width=True)
else:
    col_title, col_btn = st.columns([5, 1])
    with col_title:
        st.title("Conversar com os Dados")
    with col_btn:
        st.write("")
        if st.button("Limpar chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    if not api_key_input.strip():
        st.warning("Configure sua **OpenRouter API Key** em *Configuração da IA* na barra lateral para usar o chat.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    if pergunta := st.chat_input("Ex.: Qual foi a receita total de 2026-01-01 a 2026-02-28?"):
        history_snapshot = list(st.session_state.messages)
        st.session_state.messages.append({"role": "user", "content": pergunta})
        with st.chat_message("user"):
            st.markdown(pergunta)
        with st.chat_message("assistant"):
            with st.spinner("Consultando métricas..."):
                resp = ask_agent(
                    pergunta,
                    api_key=api_key_input,
                    model=model_input,
                    history=history_snapshot,
                )
                st.markdown(resp)
        st.session_state.messages.append({"role": "assistant", "content": resp})
