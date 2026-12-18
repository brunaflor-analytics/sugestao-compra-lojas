"""Núcleo de planejamento de compras e indicadores de estoque.

Versão de portfólio, sem dados reais: as regras de negócio ficam em módulos
puros e testáveis, e toda configuração específica de ambiente entra por
arquivo externo ou variável de ambiente.
"""

__all__ = ["config", "normalizacao", "planejamento", "indicadores", "ingestao"]
__version__ = "0.1.0"
