"""Testes do meta-labeling: `python -m unittest -v` (requer scikit-learn)."""
import unittest

import pandas as pd

from backtest_lab import Params, combined_signal, synthetic_series
from meta_labeling import extract_trades, signal_from_trades, walk_forward_meta


class TestMetaLabeling(unittest.TestCase):
    def setUp(self):
        self.close = synthetic_series(n=252 * 9)["close"]
        self.primary = combined_signal(self.close, Params())
        self.trades = extract_trades(self.close, self.primary)
        self.cols = [c for c in self.trades.columns
                     if c not in ("entrada", "saida", "inicio_sinal", "fim_sinal",
                                  "dias", "retorno_liquido_%", "regime", "y")]

    def test_trades_nao_sobrepostos_e_rotulo_binario(self):
        self.assertGreater(len(self.trades), 20)
        self.assertTrue(set(self.trades["y"].unique()) <= {0, 1})
        starts = self.trades["inicio_sinal"].to_numpy()
        ends = self.trades["fim_sinal"].to_numpy()
        self.assertTrue(all(starts[i] > ends[i - 1] for i in range(1, len(starts))))

    def test_walk_forward_sem_vazamento_de_rotulo(self):
        wf = walk_forward_meta(self.close, self.trades, self.cols)
        self.assertGreater(len(wf["oos_trades"]), 0)
        # todo trade OOS entrou depois do início do período de teste
        self.assertTrue((wf["oos_trades"]["entrada"] >= wf["oos_start"]).all())
        self.assertTrue(wf["oos_trades"]["prob_meta_logistica"].between(0, 1).all())

    def test_sinal_dimensionado_entre_0_e_1(self):
        wf = walk_forward_meta(self.close, self.trades, self.cols)
        signal = signal_from_trades(self.close, wf["oos_trades"],
                                     "prob_meta_logistica", "dimensionado")
        self.assertTrue(signal.between(0, 1).all())


if __name__ == "__main__":
    unittest.main()
