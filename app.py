import plotly.express as px
import streamlit as st
from src.agent import ask_agent
from src.metrics import (
    load_data, receita_media_por_cliente, receita_total,
    taxa_cancelamento, ticket_medio, top_cidades, total_pedidos,
)
from src.prepare_data import CLEAN_PATH, prepare_data

st.set_page_config(page_title="Data Pilot", layout="wide")
if not CLEAN_PATH.exists():
    prepare_data()

df = load_data()
st.sidebar.title("Data Pilot")
menu = st.sidebar.radio("Navegação", ["Painel de Vendas", "Conversar com os Dados"])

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
    c1.metric("Receita Total", f"R$ {rec:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    c2.metric("Pedidos Concluídos", f"{ped}")
    c3.metric("Ticket Médio", f"R$ {tkt:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    c4.metric("Receita / Cliente", f"R$ {rec_cli:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
    c5.metric("Taxa de Cancelamento", f"{canc:.1f}%")

    df_conc = df[df["status"] == "concluido"].copy()
    if filtro:
        df_conc = df_conc[df_conc["categoria"] == filtro]
    df_conc["mes"] = df_conc["data"].dt.to_period("M").astype(str)
    st.plotly_chart(px.bar(df_conc.groupby("mes", as_index=False)["receita"].sum(), x="mes", y="receita", title=f"Receita Mensal ({cat})", text_auto=".2s"), use_container_width=True)
    st.plotly_chart(px.bar(top_cidades(5)["top_cidades"], x="cidade", y="receita", title="Top 5 Cidades por Receita", text_auto=".2s"), use_container_width=True)
else:
    st.title("Conversar com os Dados")
    if "messages" not in st.session_state:
        st.session_state.messages = []
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if pergunta := st.chat_input("Ex.: Qual foi a receita total de 2026-01-01 a 2026-02-28?"):
        st.session_state.messages.append({"role": "user", "content": pergunta})
        with st.chat_message("user"):
            st.markdown(pergunta)
        with st.chat_message("assistant"):
            with st.spinner("Consultando métricas..."):
                resp = ask_agent(pergunta)
                st.markdown(resp)
        st.session_state.messages.append({"role": "assistant", "content": resp})
