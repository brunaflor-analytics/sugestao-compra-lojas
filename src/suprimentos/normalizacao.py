"""Normalização de códigos, números e períodos vindos de arquivos externos.

As fontes reais exportam CSV/planilha com número no formato brasileiro,
SKU com ponto de milhar e zeros à esquerda, e período em formatos variados.
Aqui essas sujeiras são tratadas uma única vez, na borda do sistema.
"""

from __future__ import annotations

import math
import re
import unicodedata


def limpar_sku(valor: object) -> str:
    """``'001.234'`` -> ``'1234'``; ``'0123.0'`` -> ``'123'``."""
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return ""
    texto = str(valor).strip()
    if texto.endswith(".0"):
        texto = texto[:-2]
    texto = texto.replace(".", "").replace(" ", "")
    texto = texto.lstrip("0")
    return texto or "0"


def numero_br(valor: object) -> float:
    """Converte número brasileiro (``'1.234,56'``) ou comum para ``float``.

    Valores vazios ou ilegíveis viram ``0.0`` — a decisão de tratar ausência
    como zero fica explícita aqui, não espalhada pelo cálculo.
    """
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip().replace("R$", "").strip()
    if not texto or texto in {"-", "--"}:
        return 0.0
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", texto):
        # Milhar brasileiro sem casas decimais: "1.000" é mil, não um.
        texto = texto.replace(".", "")
    try:
        return float(texto)
    except ValueError:
        return 0.0


def normalizar_periodo(valor: object) -> str:
    """``'202615'``, ``'15/2026'`` e ``'2026-15'`` viram ``'2026-15'``."""
    if valor is None:
        return ""
    texto = str(valor).strip()
    m = re.match(r"^(\d{4})[-/]?(\d{2})$", texto)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    m = re.match(r"^(\d{1,2})[-/](\d{4})$", texto)
    if m:
        return f"{m.group(2)}-{int(m.group(1)):02d}"
    digitos = re.sub(r"\D", "", texto)
    if len(digitos) == 6:
        return f"{digitos[:4]}-{digitos[4:]}"
    return texto


def normalizar_classe(valor: object) -> str:
    """Curva ABC: só A/B/C/E são válidas; qualquer outra coisa vira ``'E'``."""
    texto = str(valor or "").strip().upper()
    return texto if texto in {"A", "B", "C", "E"} else "E"


def normalizar_coluna(nome: object) -> str:
    """``'Estoque em Trânsito'`` -> ``'estoque_em_transito'``."""
    texto = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", texto.lower()).strip("_")
