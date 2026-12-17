from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_PATH = DATA_DIR / "sales.csv"
CLEAN_PATH = DATA_DIR / "sales_clean.csv"


def generate_sample_data() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rows = [
        ("2026-01-05", "P001", "C001", "Eletrônicos", "São Paulo", 2, 1200.00, "concluido"),
        ("2026-01-12", "P002", "C002", "Moda", "Santo André", 3, 150.00, "Concluído"),
        ("2026-01-20", "P003", "C003", "Casa", "Rio de Janeiro", 1, 450.00, "cancelado"),
        ("2026-02-04", "P004", "C001", "Eletrônicos", "São Paulo", 1, 2500.00, "CONCLUIDO"),
        ("2026-02-14", "P005", "C004", "Beleza", "Belo Horizonte", 4, 90.00, "concluido"),
        ("2026-02-22", "P006", "C005", "Moda", "Curitiba", 2, 220.00, "concluido"),
        ("2026-03-03", "P007", "C006", "Eletrônicos", "Campinas", 1, 1800.00, "concluido"),
        ("2026-03-11", "P008", "C002", "Casa", "Santo André", 2, 320.00, "concluido"),
        ("2026-03-18", "P009", "C007", "Beleza", "São Paulo", 3, 110.00, "cancelado"),
        ("2026-03-25", "P010", "C008", "Moda", "Rio de Janeiro", 1, 390.00, "concluido"),
        ("2026-04-02", "P011", "C009", "Eletrônicos", "São Paulo", 1, 3100.00, "concluido"),
        ("2026-04-15", "P012", "C004", "Casa", "Belo Horizonte", 2, 280.00, "concluido"),
        ("2026-04-15", "P012", "C004", "Casa", "Belo Horizonte", 2, 280.00, "concluido"),
    ]
    df_sample = pd.DataFrame(
        rows,
        columns=[
            "data", "id_pedido", "id_cliente", "categoria",
            "cidade", "quantidade", "preco_unitario", "status",
        ],
    )
    df_sample.to_csv(RAW_PATH, index=False, encoding="utf-8")


def normalize_status(valor: str) -> str:
    s = str(valor).strip().lower()
    if s in {"concluido", "concluído", "concluida", "concluída", "finalizado", "pago"}:
        return "concluido"
    if s in {"cancelado", "cancelada"}:
        return "cancelado"
    return s


def prepare_data() -> pd.DataFrame:
    if not RAW_PATH.exists():
        generate_sample_data()

    df = pd.read_csv(RAW_PATH)
    df.columns = [c.strip().lower() for c in df.columns]

    for col in ["id_pedido", "id_cliente", "categoria", "cidade"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    df["data"] = pd.to_datetime(df["data"], errors="coerce")
    df["status"] = df["status"].apply(normalize_status)
    df["quantidade"] = pd.to_numeric(df["quantidade"], errors="coerce").fillna(0)
    df["preco_unitario"] = pd.to_numeric(df["preco_unitario"], errors="coerce").fillna(0.0)
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)

    df = df.dropna(subset=["data"]).drop_duplicates(subset=["id_pedido"])

    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, sep=";", decimal=",", index=False, encoding="utf-8")
    return df


if __name__ == "__main__":
    df_limpo = prepare_data()
    print(f"Base limpa salva em {CLEAN_PATH} ({len(df_limpo)} registros).")
