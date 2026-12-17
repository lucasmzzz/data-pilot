from pathlib import Path
import unicodedata
import pandas as pd

CLEAN_PATH = Path(__file__).resolve().parent.parent / "data" / "sales_clean.csv"


def _normalizar_texto(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", str(texto).strip().lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def load_data() -> pd.DataFrame:
    return pd.read_csv(CLEAN_PATH, sep=";", decimal=",", parse_dates=["data"])


def _concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"].copy()


def _filtrar_categoria(df: pd.DataFrame, categoria: str | None = None) -> pd.DataFrame:
    if not categoria or _normalizar_texto(categoria) == "todas":
        return df
    alvo = _normalizar_texto(categoria)
    return df[df["categoria"].apply(_normalizar_texto) == alvo]


def receita_total(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    return {
        "categoria": categoria or "Todas",
        "receita_total": round(float(df["receita"].sum()), 2),
    }


def receita_por_categoria() -> dict:
    df = _concluidos(load_data())
    ranking = (
        df.groupby("categoria", as_index=False)["receita"]
        .sum()
        .sort_values("receita", ascending=False)
    )
    return {
        "receita_por_categoria": [
            {"categoria": row["categoria"], "receita": round(float(row["receita"]), 2)}
            for _, row in ranking.iterrows()
        ]
    }


def total_pedidos(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    return {
        "categoria": categoria or "Todas",
        "total_pedidos": int(df["id_pedido"].nunique()),
    }


def ticket_medio(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    qtd = df["id_pedido"].nunique()
    valor = float(df["receita"].sum() / qtd) if qtd > 0 else 0.0
    return {
        "categoria": categoria or "Todas",
        "ticket_medio": round(valor, 2),
    }


def clientes_unicos(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    return {
        "categoria": categoria or "Todas",
        "clientes_unicos": int(df["id_cliente"].nunique()),
    }


def taxa_cancelamento(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(load_data(), categoria)
    total = df["id_pedido"].nunique()
    cancelados = df[df["status"] == "cancelado"]["id_pedido"].nunique()
    taxa = (cancelados / total * 100) if total > 0 else 0.0
    return {
        "categoria": categoria or "Todas",
        "pedidos_cancelados": int(cancelados),
        "total_pedidos_registrados": int(total),
        "taxa_cancelamento_percentual": round(float(taxa), 2),
    }


def receita_media_por_cliente(categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    clientes = df["id_cliente"].nunique()
    valor = float(df["receita"].sum() / clientes) if clientes > 0 else 0.0
    return {
        "categoria": categoria or "Todas",
        "clientes_unicos": int(clientes),
        "receita_media_por_cliente": round(valor, 2),
    }


def top_cidades(limite: int = 5, categoria: str | None = None) -> dict:
    df = _filtrar_categoria(_concluidos(load_data()), categoria)
    ranking = (
        df.groupby("cidade", as_index=False)["receita"]
        .sum()
        .sort_values("receita", ascending=False)
        .head(max(1, int(limite)))
    )
    return {
        "categoria": categoria or "Todas",
        "top_cidades": [
            {"cidade": row["cidade"], "receita": round(float(row["receita"]), 2)}
            for _, row in ranking.iterrows()
        ],
    }


def metricas_por_periodo(data_inicio: str, data_fim: str) -> dict:
    inicio = pd.to_datetime(data_inicio, errors="coerce")
    fim = pd.to_datetime(data_fim, errors="coerce")
    if pd.isna(inicio) or pd.isna(fim):
        return {"erro": "Datas inválidas. Use o formato YYYY-MM-DD."}

    df = load_data()
    conc = _concluidos(df[(df["data"] >= inicio) & (df["data"] <= fim)])
    qtd = int(conc["id_pedido"].nunique())
    receita = float(conc["receita"].sum())
    return {
        "data_inicio": data_inicio,
        "data_fim": data_fim,
        "receita_total": round(receita, 2),
        "total_pedidos_concluidos": qtd,
        "ticket_medio": round(receita / qtd if qtd > 0 else 0.0, 2),
    }
