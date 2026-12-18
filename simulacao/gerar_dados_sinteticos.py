"""Dados 100% sintéticos para a demonstração. Nenhum dado real aqui.

Lojas, SKUs, valores e demandas são inventados só para exercitar o que
esta versão pública contém: indicadores descritivos de ruptura e
cobertura e a consolidação de posição pelo SKU vigente.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


def ruptura_sintetica() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"loja": "L01", "classe": "A", "receita": 10000.0,
             "valor_ruptura": 800.0, "causa": "causa_interna"},
            {"loja": "L01", "classe": "B", "receita": 6000.0,
             "valor_ruptura": 200.0, "causa": "causa_externa"},
            {"loja": "L02", "classe": "A", "receita": 9000.0,
             "valor_ruptura": 450.0, "causa": "causa_externa"},
            {"loja": "L03", "classe": "C", "receita": 4000.0,
             "valor_ruptura": 100.0, "causa": "causa_interna"},
        ]
    )


def cobertura_sintetica() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {"loja": "L01", "classe": "A", "estoque": 600, "transito": 120,
             "demanda_diaria": 10.0, "custo_total": 12000.0},
            {"loja": "L01", "classe": "B", "estoque": 300, "transito": 0,
             "demanda_diaria": 5.0, "custo_total": 4500.0},
            {"loja": "L02", "classe": "A", "estoque": 450, "transito": 90,
             "demanda_diaria": 9.0, "custo_total": 9000.0},
            # Sem demanda prevista: fora da base de dias, dentro do capital.
            {"loja": "L03", "classe": "E", "estoque": 80, "transito": 0,
             "demanda_diaria": 0.0, "custo_total": 1600.0},
        ]
    )


def posicao_sintetica() -> tuple[pd.DataFrame, dict[str, str]]:
    """Posição com um SKU que trocou de código, para a consolidação."""
    posicao = pd.DataFrame(
        [
            {"loja": "L01", "sku": "900101", "estoque": 40, "transito": 10,
             "pendente": 5, "classe": "A"},
            # Mesmo produto, código antigo: consolida no SKU vigente.
            {"loja": "L01", "sku": "800101", "estoque": 15, "transito": 0,
             "pendente": 0, "classe": "A"},
            {"loja": "L02", "sku": "900102", "estoque": 90, "transito": 20,
             "pendente": 0, "classe": "B"},
            {"loja": "L03", "sku": "900103", "estoque": 0, "transito": 30,
             "pendente": 12, "classe": "C"},
        ]
    )
    de_para = {"800101": "900101"}
    return posicao, de_para
