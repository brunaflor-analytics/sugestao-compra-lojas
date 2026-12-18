"""Executa a demonstração com dados 100% sintéticos.

Gera em ``exemplos_saida/``: indicadores de ruptura e cobertura,
posição consolidada pelo SKU vigente e um resumo JSON. Todos os
arquivos são fictícios e marcados como tal.

A sugestão de compra e o saneamento/transferência não rodam aqui:
nesta versão pública parcial eles são só interface, porque a regra de
negócio completa fica fora do repositório por confidencialidade.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from gerar_dados_sinteticos import (  # noqa: E402
    cobertura_sintetica,
    posicao_sintetica,
    ruptura_sintetica,
)
from suprimentos.config import carregar_config  # noqa: E402
from suprimentos.indicadores import resumo_cobertura, resumo_ruptura  # noqa: E402
from suprimentos.planejamento import consolidar_posicao  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "exemplos_saida"
MARCA = "sintetico_ficticio"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    cfg = carregar_config(RAIZ / "config.example.json")
    SAIDA.mkdir(exist_ok=True)

    ruptura = resumo_ruptura(ruptura_sintetica(), cfg.causa_interna, "loja")
    ruptura.insert(0, "origem_dados", MARCA)
    ruptura.to_csv(SAIDA / "ruptura_por_loja_exemplo.csv", index=False, sep=";")

    cobertura = resumo_cobertura(cobertura_sintetica(), "classe")
    cobertura.insert(0, "origem_dados", MARCA)
    cobertura.to_csv(SAIDA / "cobertura_por_classe_exemplo.csv", index=False, sep=";")

    posicao, de_para = posicao_sintetica()
    consolidada = consolidar_posicao(posicao, de_para)
    consolidada.insert(0, "origem_dados", MARCA)
    consolidada.to_csv(SAIDA / "posicao_consolidada_exemplo.csv", index=False, sep=";")

    with pd.ExcelWriter(SAIDA / "relatorio_exemplo.xlsx", engine="openpyxl") as writer:
        ruptura.to_excel(writer, sheet_name="ruptura", index=False)
        cobertura.to_excel(writer, sheet_name="cobertura", index=False)
        consolidada.to_excel(writer, sheet_name="posicao_consolidada", index=False)

    resumo = {
        "aviso": "DADOS 100% SINTÉTICOS E FICTÍCIOS — demonstração, sem dado real",
        "ruptura_total": float(ruptura["ruptura_total"].sum()),
        "ruptura_interna": float(ruptura["ruptura_interna"].sum()),
        "capital_estoque": float(cobertura["capital_estoque"].sum()),
        "linhas_posicao_antes": int(len(posicao)),
        "linhas_posicao_consolidada": int(len(consolidada)),
        "estoque_consolidado": float(consolidada["estoque"].sum()),
        "regra_compra_e_saneamento": "fora da versão pública (interface apenas)",
    }
    (SAIDA / "resumo_simulacao.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    print(f"\nArquivos de exemplo (fictícios) em {SAIDA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
