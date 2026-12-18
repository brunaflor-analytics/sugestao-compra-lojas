"""Contrato do motor de sugestão de compra por loja x SKU.

Esta é a versão pública parcial do sistema. A estrutura de dados de
entrada, a consolidação de posição por SKU vigente e a assinatura das
funções de cálculo estão aqui; a regra de negócio completa que transforma
estoque, trânsito, pendente e demanda projetada em quantidade sugerida
de compra fica fora do repositório por confidencialidade operacional.

Quem for implementar a regra a partir deste contrato recebe, por item:
posição atual (estoque, trânsito, pendente), demanda projetada por
período separando a parcela regular da promocional e o índice do
período corrente — e devolve a sugestão com status, nos campos
documentados em :func:`calcular_item`.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pandas as pd

from .normalizacao import limpar_sku, normalizar_classe

log = logging.getLogger(__name__)

# Vocabulário de status que a tela e as exportações consomem.
STATUS_ORDEM = ["Ruptura", "Comprar", "Excesso", "OK", "Sem demanda"]

_MSG_CONFIDENCIAL = (
    "regra de cálculo de compra fora da versão pública "
    "por confidencialidade operacional"
)


@dataclass
class ItemPlanejamento:
    """Entrada do cálculo de compra de um item numa loja."""

    loja: str
    sku: str
    descricao: str = ""
    marca: str = ""
    categoria: str = ""
    classe: str = "E"
    perfil: str = ""
    estoque: float = 0.0
    transito: float = 0.0
    pendente: float = 0.0
    demanda_regular: list[float] = field(default_factory=list)
    demanda_promo: list[float] = field(default_factory=list)  # incremental


def calcular_item(
    item: ItemPlanejamento,
    periodos: list[str],
    indice_atual: int,
    params: object = None,
    dias_periodos: list[float] | None = None,
    promo_selecionada: set[int] | None = None,
) -> dict:
    """Interface da sugestão de compra de um item.

    Na implementação completa, devolve um dicionário com a identificação
    do item (loja, sku, descrição, marca, categoria, classe, perfil), a
    posição (estoque, trânsito, pendente), a quantidade sugerida de
    compra separando a parcela regular da promocional e o ``status``
    entre os valores de :data:`STATUS_ORDEM`.

    A fórmula em si não faz parte desta versão pública.
    """
    if not periodos:
        raise ValueError("é preciso ao menos um período de projeção")
    if not 0 <= indice_atual < len(periodos):
        raise ValueError("indice_atual fora dos períodos")
    if dias_periodos is not None and len(dias_periodos) != len(periodos):
        raise ValueError("dias_periodos deve ter o mesmo tamanho de periodos")
    raise NotImplementedError(_MSG_CONFIDENCIAL)


def calcular_lote(
    itens: list[ItemPlanejamento],
    periodos: list[str],
    indice_atual: int,
    params: object = None,
    dias_periodos: list[float] | None = None,
    promo_selecionada: set[int] | None = None,
) -> pd.DataFrame:
    """Interface do cálculo em lote: um DataFrame ordenado por status.

    A ordenação segue :data:`STATUS_ORDEM` (ruptura primeiro). A regra
    que gera as linhas é a mesma de :func:`calcular_item` e também fica
    fora desta versão pública.
    """
    raise NotImplementedError(_MSG_CONFIDENCIAL)


def consolidar_posicao(posicao: pd.DataFrame, de_para_sku: dict[str, str]) -> pd.DataFrame:
    """Agrupa estoque/trânsito/pendente pelo SKU vigente (de-para de códigos).

    Um mesmo produto pode trocar de código ao longo do tempo; sem consolidar
    pelo código vigente, o estoque antigo some do cálculo e a compra sai
    duplicada.
    """
    if posicao.empty:
        return posicao.copy()
    df = posicao.copy()
    df["loja"] = df["loja"].astype(str)
    df["sku"] = df["sku"].map(limpar_sku)
    mapa = {limpar_sku(k): limpar_sku(v) for k, v in de_para_sku.items()}
    df["sku_vigente"] = df["sku"].map(mapa).fillna(df["sku"])
    for col in ("estoque", "transito", "pendente"):
        df[col] = pd.to_numeric(df.get(col, 0), errors="coerce").fillna(0.0)
    df["classe"] = df.get("classe", "E")
    if not isinstance(df["classe"], pd.Series):
        df["classe"] = "E"
    df["classe"] = df["classe"].map(normalizar_classe)
    return (
        df.groupby(["loja", "sku_vigente"], as_index=False)
        .agg(
            estoque=("estoque", "sum"),
            transito=("transito", "sum"),
            pendente=("pendente", "sum"),
            classe=("classe", "first"),
        )
        .rename(columns={"sku_vigente": "sku"})
    )
