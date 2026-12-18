"""Indicadores descritivos de ruptura e cobertura de estoque.

- Ruptura: quanto da receita foi perdida por falta de produto, separando a
  causa considerada interna (configurável) das demais, por loja/classe/etc.
- Cobertura: quantos dias o estoque atual (com e sem trânsito) sustenta a
  demanda diária prevista, e quanto capital está parado em cada curva.

O saneamento de estoque parado e a sugestão de transferência entre lojas
existem no sistema completo, mas nesta versão pública parcial ficam só
como interface: a classificação e a distribuição são regra operacional
e não fazem parte do repositório.
"""

from __future__ import annotations

import logging

import pandas as pd

from .normalizacao import normalizar_classe

log = logging.getLogger(__name__)


def resumo_ruptura(
    df: pd.DataFrame, causa_interna: str, agrupar_por: str | None = None
) -> pd.DataFrame:
    """Receita, valor de ruptura e % sobre a receita, total ou por grupo.

    Colunas esperadas: ``receita``, ``valor_ruptura``, ``causa`` e, se
    ``agrupar_por`` for informado, a coluna de agrupamento (loja, classe...).
    """
    _exigir(df, ["receita", "valor_ruptura", "causa"])
    trabalho = df.copy()
    trabalho["ruptura_interna"] = trabalho["valor_ruptura"].where(
        trabalho["causa"] == causa_interna, 0.0
    )
    trabalho["ruptura_externa"] = trabalho["valor_ruptura"].where(
        trabalho["causa"] != causa_interna, 0.0
    )
    if agrupar_por:
        _exigir(trabalho, [agrupar_por])
        if agrupar_por == "classe":
            trabalho["classe"] = trabalho["classe"].map(normalizar_classe)
        grupo = trabalho.groupby(agrupar_por, as_index=False)
    else:
        trabalho["_total"] = "total"
        grupo = trabalho.groupby("_total", as_index=False)
    resumo = grupo.agg(
        receita=("receita", "sum"),
        ruptura_total=("valor_ruptura", "sum"),
        ruptura_interna=("ruptura_interna", "sum"),
        ruptura_externa=("ruptura_externa", "sum"),
    )
    resumo["ruptura_pct_receita"] = (
        resumo["ruptura_total"] / resumo["receita"].replace(0, float("nan")) * 100
    ).astype(float).fillna(0.0).round(2)
    if not agrupar_por:
        resumo = resumo.drop(columns="_total")
    return resumo.sort_values("ruptura_pct_receita", ascending=False).reset_index(
        drop=True
    )


def resumo_cobertura(df: pd.DataFrame, agrupar_por: str | None = None) -> pd.DataFrame:
    """Dias de cobertura e capital em estoque, total ou por grupo.

    Colunas esperadas: ``estoque``, ``transito``, ``demanda_diaria`` e
    ``custo_total``. Só itens com demanda diária prevista entram na base de
    cobertura — sem demanda, "dias de cobertura" não significa nada e só
    distorce a média. O capital, porém, soma todo o estoque.
    """
    _exigir(df, ["estoque", "transito", "demanda_diaria", "custo_total"])
    trabalho = df.copy()
    if agrupar_por == "classe":
        _exigir(trabalho, ["classe"])
        trabalho["classe"] = trabalho["classe"].map(normalizar_classe)
    valido = trabalho["demanda_diaria"] > 0
    trabalho["base_fisico"] = trabalho["estoque"].where(valido, 0.0)
    trabalho["base_transito"] = (trabalho["estoque"] + trabalho["transito"]).where(
        valido, 0.0
    )
    trabalho["demanda_diaria_valida"] = trabalho["demanda_diaria"].where(valido, 0.0)
    if agrupar_por:
        _exigir(trabalho, [agrupar_por])
        grupo = trabalho.groupby(agrupar_por, as_index=False)
    else:
        trabalho["_total"] = "total"
        grupo = trabalho.groupby("_total", as_index=False)
    trabalho["bruto_com_transito"] = trabalho["estoque"] + trabalho["transito"]
    resumo = grupo.agg(
        estoque_fisico=("estoque", "sum"),
        estoque_com_transito=("bruto_com_transito", "sum"),
        capital_estoque=("custo_total", "sum"),
        _base_fisico=("base_fisico", "sum"),
        _base_transito=("base_transito", "sum"),
        _demanda=("demanda_diaria_valida", "sum"),
    )
    # Dias de cobertura usam só a base com demanda prevista (ver docstring);
    # os totais de estoque acima são brutos, para leitura de capital/volume.
    resumo["cobertura_dias_fisico"] = (
        resumo["_base_fisico"] / resumo["_demanda"].replace(0, float("nan"))
    ).astype(float).fillna(0.0).round(1)
    resumo["cobertura_dias_com_transito"] = (
        resumo["_base_transito"] / resumo["_demanda"].replace(0, float("nan"))
    ).astype(float).fillna(0.0).round(1)
    resumo = resumo.drop(columns=["_base_fisico", "_base_transito", "_demanda"])
    if not agrupar_por:
        resumo = resumo.drop(columns="_total")
    return resumo.reset_index(drop=True)


_MSG_CONFIDENCIAL = (
    "regra de saneamento/transferência fora da versão pública "
    "por confidencialidade operacional"
)


def classificar_saneamento(df: pd.DataFrame, params: object = None) -> pd.DataFrame:
    """Interface da classificação de itens parados por criticidade.

    Entrada esperada: ``loja``, ``sku``, ``estoque``, ``dias_sem_venda``
    e ``capital_retido``. Na implementação completa, devolve os itens
    parados classificados e ordenados pelo capital retido. Os critérios
    de classificação ficam fora desta versão pública.
    """
    _exigir(df, ["loja", "sku", "estoque", "dias_sem_venda", "capital_retido"])
    raise NotImplementedError(_MSG_CONFIDENCIAL)


def sugerir_transferencias(
    doadores: pd.DataFrame,
    posicao: pd.DataFrame,
    params: object = None,
) -> pd.DataFrame:
    """Interface da sugestão de transferência DE -> PARA entre lojas.

    Recebe os itens parados classificados e a posição das demais lojas
    e, na implementação completa, distribui o estoque parado para onde
    o item gira. É sugestão, não ordem de transferência. A regra de
    distribuição fica fora desta versão pública.
    """
    _exigir(posicao, ["loja", "sku", "estoque", "estoque_alvo", "dias_sem_venda"])
    raise NotImplementedError(_MSG_CONFIDENCIAL)


def _exigir(df: pd.DataFrame, colunas: list[str]) -> None:
    faltando = [c for c in colunas if c not in df.columns]
    if faltando:
        raise ValueError(f"colunas obrigatórias ausentes: {faltando}")
