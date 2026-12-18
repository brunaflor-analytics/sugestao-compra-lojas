"""Interface de linha de comando do núcleo de suprimentos.

Uso típico (demonstração com dados sintéticos):
    python simulacao/executar_simulacao.py

Uso com arquivo de saldo local:
    PYTHONPATH=src python -m suprimentos.cli saldo \\
        --db dados/saldo.db --csv saldo.csv --periodo 2026-15 \\
        --config config.json
"""

from __future__ import annotations

import argparse
import logging
import sys

from .config import carregar_config
from .ingestao import periodo_do_nome_arquivo, registrar_saldo_csv


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="suprimentos")
    parser.add_argument("--config", help="arquivo JSON de configuração")
    sub = parser.add_subparsers(dest="comando", required=True)
    saldo = sub.add_parser("saldo", help="registra a foto de saldo de um período")
    saldo.add_argument("--db", required=True, help="caminho do SQLite local")
    saldo.add_argument("--csv", required=True, help="CSV de saldo exportado")
    saldo.add_argument("--periodo", help="período AAAA-NN (ou deduz do nome do arquivo)")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        cfg = carregar_config(args.config)
        if args.comando == "saldo":
            periodo = args.periodo or periodo_do_nome_arquivo(args.csv)
            if not periodo:
                parser.error("informe --periodo ou use um nome de arquivo com AAAA-NN")
            linhas = registrar_saldo_csv(args.db, args.csv, periodo, cfg.lojas_validas)
            print(f"período {periodo}: {linhas} linhas gravadas")
    except (FileNotFoundError, ValueError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
