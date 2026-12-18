import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from suprimentos.normalizacao import (  # noqa: E402
    limpar_sku,
    normalizar_classe,
    normalizar_periodo,
    numero_br,
)
from suprimentos.planejamento import (  # noqa: E402
    STATUS_ORDEM,
    ItemPlanejamento,
    calcular_item,
    calcular_lote,
    consolidar_posicao,
)

PERIODOS = ["2026-01", "2026-02", "2026-03"]


def item(**kw):
    base = dict(loja="L01", sku="900101", demanda_regular=[30] * 3,
                demanda_promo=[0] * 3)
    base.update(kw)
    return ItemPlanejamento(**base)


class TestNormalizacao(unittest.TestCase):
    def test_sku(self):
        self.assertEqual(limpar_sku("001.234"), "1234")
        self.assertEqual(limpar_sku("0123.0"), "123")
        self.assertEqual(limpar_sku(None), "")

    def test_numero_br(self):
        self.assertEqual(numero_br("1.234,56"), 1234.56)
        self.assertEqual(numero_br("39,00"), 39.0)
        self.assertEqual(numero_br("39.5"), 39.5)
        self.assertEqual(numero_br(""), 0.0)
        self.assertEqual(numero_br("ilegível"), 0.0)

    def test_periodo_e_classe(self):
        self.assertEqual(normalizar_periodo("202615"), "2026-15")
        self.assertEqual(normalizar_periodo("15/2026"), "2026-15")
        self.assertEqual(normalizar_classe("a"), "A")
        self.assertEqual(normalizar_classe("Z"), "E")
        self.assertEqual(normalizar_classe(None), "E")


class TestContratoCompra(unittest.TestCase):
    """A regra de compra é interface nesta versão pública parcial."""

    def test_item_padrao(self):
        it = item()
        self.assertEqual(it.estoque, 0.0)
        self.assertEqual(it.classe, "E")
        self.assertIn("Ruptura", STATUS_ORDEM)

    def test_calculo_fora_da_versao_publica(self):
        with self.assertRaises(NotImplementedError):
            calcular_item(item(estoque=10), PERIODOS, 0)
        with self.assertRaises(NotImplementedError):
            calcular_lote([item()], PERIODOS, 0)

    def test_validacao_do_contrato(self):
        with self.assertRaises(ValueError):
            calcular_item(item(), [], 0)
        with self.assertRaises(ValueError):
            calcular_item(item(), PERIODOS, 9)
        with self.assertRaises(ValueError):
            calcular_item(item(), PERIODOS, 0, dias_periodos=[20])

    def test_consolidar_sku_vigente(self):
        posicao = pd.DataFrame([
            {"loja": "L01", "sku": "00111", "estoque": 5, "transito": 1,
             "pendente": 0, "classe": "A"},
            {"loja": "L01", "sku": "222", "estoque": 7, "transito": 2,
             "pendente": 3, "classe": "B"},
        ])
        out = consolidar_posicao(posicao, {"111": "222"})
        self.assertEqual(len(out), 1)
        self.assertEqual(out.iloc[0]["estoque"], 12)
        self.assertEqual(out.iloc[0]["transito"], 3)


if __name__ == "__main__":
    unittest.main()
