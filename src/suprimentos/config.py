"""Configuração externa do núcleo de suprimentos.

Nenhum caminho, loja, fornecedor ou credencial fica embutido no código:
a configuração operacional vem de um JSON local (ver
``config.example.json``, com valores fictícios de demonstração) e
segredos vêm apenas de variáveis de ambiente.

Nesta versão pública parcial, os parâmetros da regra de compra e do
saneamento não aparecem: eles fazem parte da metodologia que fica fora
do repositório por confidencialidade operacional.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Config:
    # Lojas válidas na ingestão; vazio = aceita qualquer loja do arquivo.
    lojas_validas: tuple[str, ...] = ()
    # Rótulo da causa considerada interna no indicador de ruptura.
    causa_interna: str = "causa_interna"


def carregar_config(caminho: str | Path | None = None) -> Config:
    """Carrega a configuração de um JSON externo; sem arquivo, usa padrões.

    O caminho também pode vir da variável de ambiente ``SUPRIMENTOS_CONFIG``.
    """
    caminho = caminho or os.environ.get("SUPRIMENTOS_CONFIG")
    if not caminho:
        return Config()
    path = Path(caminho)
    if not path.is_file():
        raise FileNotFoundError(f"arquivo de configuração não encontrado: {path}")
    try:
        bruto = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"configuração inválida em {path}: {exc}") from exc
    if not isinstance(bruto, dict):
        raise ValueError("configuração deve ser um objeto JSON")
    desconhecidos = set(bruto) - {"lojas_validas", "causa_interna", "_aviso"}
    if desconhecidos:
        raise ValueError(f"chaves desconhecidas na configuração: {sorted(desconhecidos)}")
    cfg = Config(
        lojas_validas=tuple(str(x) for x in bruto.get("lojas_validas", [])),
        causa_interna=str(bruto.get("causa_interna", "causa_interna")),
    )
    log.info("configuração carregada de %s", path)
    return cfg


def segredo_ambiente(nome: str) -> str | None:
    """Lê um segredo somente de variável de ambiente (nunca de arquivo)."""
    valor = os.environ.get(nome)
    return valor if valor else None
