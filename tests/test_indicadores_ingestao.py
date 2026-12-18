import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulacao"))

import pandas as pd  # noqa: E402

from gerar_dados_sinteticos import (  # noqa: E402
    cobertura_sintetica,
    ruptura_sintetica,
)
from suprimentos.indicadores import (  # noqa: E402
    classificar_saneamento,
    resumo_cobertura,
    resumo_ruptura,
    sugerir_transferencias,
)
from suprimentos.ingestao import (  # noqa: E402
    ler_csv_saldo,
    normalizar_saldo,
    periodo_do_nome_arquivo,
    salvar_foto_periodo,
)


class TestIndicadores(unittest.TestCase):
    def test_ruptura_separa_causa_interna(self):
        total = resumo_ruptura(ruptura_sintetica(), "causa_interna")
        self.assertEqual(total.iloc[0]["ruptura_total"], 1550.0)
        self.assertEqual(total.iloc[0]["ruptura_interna"], 900.0)
        self.assertEqual(total.iloc[0]["ruptura_externa"], 650.0)
        por_loja = resumo_ruptura(ruptura_sintetica(), "causa_interna", "loja")
        self.assertEqual(por_loja.iloc[0]["loja"], "L01")  # maior % da receita

    def test_cobertura_ignora_sem_demanda_na_base(self):
        total = resumo_cobertura(cobertura_sintetica())
        # Base válida: (600+300+450) / (10+5+9) = 56,2 dias (físico)
        self.assertAlmostEqual(total.iloc[0]["cobertura_dias_fisico"], 56.2, places=1)
        # Capital soma também o item sem demanda.
        self.assertEqual(total.iloc[0]["capital_estoque"], 27100.0)

    def test_saneamento_e_transferencia_sao_interface(self):
        posicao = pd.DataFrame([{
            "loja": "L01", "sku": "900201", "estoque": 60,
            "estoque_alvo": 10, "dias_sem_venda": 400,
            "capital_retido": 3000.0,
        }])
        with self.assertRaises(NotImplementedError):
            classificar_saneamento(posicao)
        with self.assertRaises(NotImplementedError):
            sugerir_transferencias(posicao, posicao)
        with self.assertRaises(ValueError):
            classificar_saneamento(posicao.drop(columns=["estoque"]))


class TestIngestao(unittest.TestCase):
    CSV = (
        "Relatório fictício de saldo\n"
        "Gerado para teste\n"
        "Quebra 1;Codigo;Descricao;Estoque;Custo;Venda;Total Custo;Total Venda\n"
        "Loja: 101 - LOJA FICTICIA A;001.234;Produto sintético;10;2,50;5,00;25,00;50,00\n"
        ";900102;Outro produto;1.000;1,00;2,00;1.000,00;2.000,00\n"
        "Loja: 102 - LOJA FICTICIA B;900103;Terceiro;3;4,00;8,00;12,00;24,00\n"
    )

    def test_ler_e_normalizar_csv_br(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "saldo_202615.csv"
            caminho.write_text(self.CSV, encoding="utf-8")
            df = normalizar_saldo(ler_csv_saldo(caminho), ("101", "102"))
            self.assertEqual(len(df), 3)
            linha = df[df["sku"] == "1234"].iloc[0]
            self.assertEqual(linha["loja"], "101")
            self.assertEqual(linha["custo"], 2.5)
            self.assertEqual(df[df["sku"] == "900102"].iloc[0]["estoque"], 1000.0)
            filtrado = normalizar_saldo(ler_csv_saldo(caminho), ("101",))
            self.assertEqual(set(filtrado["loja"]), {"101"})

    def test_foto_idempotente_e_vazio_nao_apaga(self):
        df = pd.DataFrame([{
            "loja": "101", "sku": "1234", "descricao": "Produto sintético",
            "estoque": 10.0, "custo": 2.5, "venda": 5.0,
            "total_custo": 25.0, "total_venda": 50.0,
        }])
        conn = sqlite3.connect(":memory:")
        self.assertEqual(salvar_foto_periodo(conn, "202615", df), 1)
        self.assertEqual(salvar_foto_periodo(conn, "2026-15", df), 1)
        total = conn.execute("SELECT COUNT(*) FROM saldo_estoque_hist").fetchone()[0]
        self.assertEqual(total, 1)  # substituiu, não duplicou
        self.assertEqual(salvar_foto_periodo(conn, "2026-15", df.iloc[0:0]), 0)
        total = conn.execute("SELECT COUNT(*) FROM saldo_estoque_hist").fetchone()[0]
        self.assertEqual(total, 1)  # vazio não apaga
        conn.close()

    def test_periodo_do_nome(self):
        self.assertEqual(periodo_do_nome_arquivo("saldo_202615.csv"), "2026-15")
        self.assertEqual(periodo_do_nome_arquivo("saldo.csv"), "")


if __name__ == "__main__":
    unittest.main()
