"""Ingestão e histórico de saldo de estoque em SQLite.

A fonte exporta um CSV de saldo com linhas de cabeçalho antes da tabela,
números no formato brasileiro e a loja embutida numa coluna de quebra.
Este módulo lê esse arquivo do jeito que ele vem, normaliza para
``loja, sku, descricao, estoque, custo, venda, total_custo, total_venda``
e grava uma foto por período no SQLite:

- rodar de novo no mesmo período substitui a foto daquele período
  (atualização diária, idempotente);
- período novo só acrescenta; períodos antigos não são tocados;
- arquivo vazio nunca apaga o histórico existente.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from pathlib import Path

import pandas as pd

from .normalizacao import limpar_sku, normalizar_coluna, normalizar_periodo, numero_br

log = logging.getLogger(__name__)

DDL = """
CREATE TABLE IF NOT EXISTS saldo_estoque_hist (
    periodo TEXT NOT NULL,
    loja TEXT NOT NULL,
    sku TEXT NOT NULL,
    descricao TEXT,
    estoque REAL,
    custo REAL,
    venda REAL,
    total_custo REAL,
    total_venda REAL,
    origem TEXT,
    PRIMARY KEY (periodo, loja, sku)
);
CREATE INDEX IF NOT EXISTS idx_saldo_periodo ON saldo_estoque_hist (periodo);
"""


def ler_csv_saldo(caminho: str | Path) -> pd.DataFrame:
    """Lê o CSV cru (tudo como texto), tolerando encoding e preâmbulo.

    A linha de cabeçalho é localizada primeiro (a que contém as colunas de
    código e estoque); só a partir dela o arquivo é parseado, então linhas
    de título antes da tabela não quebram a leitura.
    """
    caminho = Path(caminho)
    if not caminho.is_file():
        raise FileNotFoundError(f"arquivo de saldo não encontrado: {caminho}")
    bruto_bytes = caminho.read_bytes()
    texto = None
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            texto = bruto_bytes.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise ValueError(f"não consegui decodificar {caminho}")
    linhas = texto.splitlines()
    indice = next(
        (
            i
            for i, linha in enumerate(linhas[:30])
            if "codigo" in normalizar_coluna(linha)
            and "estoque" in normalizar_coluna(linha)
        ),
        None,
    )
    if indice is None:
        raise ValueError("cabeçalho do CSV de saldo não encontrado (codigo/estoque)")
    separador = ";" if ";" in linhas[indice] else ","
    import io

    return pd.read_csv(
        io.StringIO("\n".join(linhas[indice:])),
        sep=separador,
        dtype=str,
        index_col=False,
        keep_default_na=False,
    )


def normalizar_saldo(
    df_raw: pd.DataFrame, lojas_validas: tuple[str, ...] = ()
) -> pd.DataFrame:
    """Normaliza o saldo cru; mantém só lojas válidas, se informadas.

    A loja vem numa coluna de quebra no formato ``"Loja: 123 - NOME"``
    (preenchida só na primeira linha de cada bloco) ou numa coluna ``loja``.
    """
    df = df_raw.copy()
    df.columns = [normalizar_coluna(c) for c in df.columns]
    if "codigo" not in df.columns:
        raise ValueError("coluna 'codigo' ausente no saldo")

    if "loja" in df.columns and df["loja"].astype(str).str.strip().any():
        loja = df["loja"].astype(str).str.extract(r"(\d+)")[0]
    else:
        quebra = next(
            (c for c in df.columns if c.startswith("quebra")), None
        )
        if quebra is None:
            raise ValueError("coluna de loja/quebra ausente no saldo")
        loja = df[quebra].astype(str).str.extract(r"[Ll]oja[:\s]*(\d+)")[0]
        loja = loja.ffill()
    df["loja"] = loja

    limpo = pd.DataFrame(
        {
            "loja": df["loja"].astype("string"),
            "sku": df["codigo"].map(limpar_sku),
            "descricao": df.get("descricao", ""),
            "estoque": df.get("estoque", 0).map(numero_br) if "estoque" in df else 0.0,
            "custo": df["custo"].map(numero_br) if "custo" in df else 0.0,
            "venda": df["venda"].map(numero_br) if "venda" in df else 0.0,
            "total_custo": (
                df["total_custo"].map(numero_br) if "total_custo" in df else 0.0
            ),
            "total_venda": (
                df["total_venda"].map(numero_br) if "total_venda" in df else 0.0
            ),
        }
    )
    limpo = limpo[limpo["loja"].notna() & (limpo["sku"] != "")]
    if lojas_validas:
        validas = {str(x) for x in lojas_validas}
        limpo = limpo[limpo["loja"].isin(validas)]
    # Mesmo loja+SKU repetido no arquivo: vale a soma do estoque/valores.
    limpo = (
        limpo.groupby(["loja", "sku"], as_index=False)
        .agg(
            descricao=("descricao", "first"),
            estoque=("estoque", "sum"),
            custo=("custo", "first"),
            venda=("venda", "first"),
            total_custo=("total_custo", "sum"),
            total_venda=("total_venda", "sum"),
        )
        .reset_index(drop=True)
    )
    log.info("saldo normalizado: %d linhas", len(limpo))
    return limpo


def salvar_foto_periodo(
    conn: sqlite3.Connection, periodo: str, df: pd.DataFrame, origem: str = ""
) -> int:
    """Substitui a foto do período em transação única. Vazio não apaga nada."""
    periodo = normalizar_periodo(periodo)
    if df.empty:
        log.warning("foto vazia para %s: histórico preservado", periodo)
        return 0
    conn.executescript(DDL)
    registros = [
        (
            periodo,
            str(r.loja),
            str(r.sku),
            str(r.descricao),
            float(r.estoque),
            float(r.custo),
            float(r.venda),
            float(r.total_custo),
            float(r.total_venda),
            origem,
        )
        for r in df.itertuples()
    ]
    with conn:
        conn.execute("DELETE FROM saldo_estoque_hist WHERE periodo = ?", (periodo,))
        conn.executemany(
            "INSERT INTO saldo_estoque_hist VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            registros,
        )
    log.info("foto %s gravada: %d linhas", periodo, len(registros))
    return len(registros)


def registrar_saldo_csv(
    db_path: str | Path,
    csv_path: str | Path,
    periodo: str,
    lojas_validas: tuple[str, ...] = (),
) -> int:
    """Atalho: lê o CSV, normaliza e grava a foto do período no SQLite."""
    df = normalizar_saldo(ler_csv_saldo(csv_path), lojas_validas)
    conn = sqlite3.connect(db_path)
    try:
        return salvar_foto_periodo(conn, periodo, df, origem=Path(csv_path).name)
    finally:
        conn.close()


def periodo_do_nome_arquivo(nome: str) -> str:
    """``'saldo_202615.csv'`` -> ``'2026-15'``; sem padrão, devolve ``''``."""
    m = re.search(r"(\d{4})[-_]?(\d{2})(?!\d)", Path(nome).stem)
    return f"{m.group(1)}-{m.group(2)}" if m else ""
