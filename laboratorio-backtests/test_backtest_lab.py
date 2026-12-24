"""Testes do laboratório: rodar com `python -m unittest -v`."""
import unittest

import numpy as np
import pandas as pd

from backtest_lab import (
    Params,
    combined_signal,
    mean_reversion_signal,
    metrics,
    run_backtest,
    synthetic_series,
    walk_forward,
)


class TestBacktestLab(unittest.TestCase):
    def setUp(self):
        self.close = synthetic_series(n=252 * 6)["close"]

    def test_sem_lookahead(self):
        # Sinal só pode afetar o retorno do dia seguinte.
        close = pd.Series([100.0, 110.0, 110.0],
                          index=pd.bdate_range("2024-01-02", periods=3))
        signal = pd.Series([1.0, 0.0, 0.0], index=close.index)
        result = run_backtest(close, signal, cost_bps=0)
        self.assertAlmostEqual(result["ret"].iloc[0], 0.0)   # dia do sinal: nada
        self.assertAlmostEqual(result["ret"].iloc[1], 0.10)  # dia seguinte: rende
        self.assertAlmostEqual(result["ret"].iloc[2], 0.0)

    def test_custos_reduzem_retorno(self):
        signal = combined_signal(self.close, Params())
        sem_custo = metrics(run_backtest(self.close, signal, 0))
        com_custo = metrics(run_backtest(self.close, signal, 50))
        self.assertLess(com_custo["retorno_total_%"], sem_custo["retorno_total_%"])

    def test_posicoes_validas(self):
        for signal in (combined_signal(self.close, Params()),
                       mean_reversion_signal(self.close, Params())):
            self.assertTrue(set(signal.unique()) <= {0.0, 1.0})

    def test_drawdown_conhecido(self):
        close = pd.Series([100.0, 120.0, 60.0, 90.0],
                          index=pd.bdate_range("2024-01-02", periods=4))
        result = run_backtest(close, pd.Series(1.0, index=close.index), cost_bps=0)
        # pico 1,20 -> fundo 0,60 = -50%
        self.assertAlmostEqual(metrics(result)["max_drawdown_%"], -50.0, places=1)

    def test_walk_forward_roda(self):
        wf = walk_forward(self.close, cost_bps=10)
        self.assertGreaterEqual(len(wf), 2)
        self.assertTrue(np.isfinite(wf["sharpe_teste"]).all())


if __name__ == "__main__":
    unittest.main()
