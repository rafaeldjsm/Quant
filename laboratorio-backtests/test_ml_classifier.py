"""Testes do classificador: rodar com `python -m unittest -v` (requer scikit-learn)."""
import unittest

import pandas as pd

from backtest_lab import synthetic_series
from ml_classifier import build_features, hysteresis_signal, walk_forward_ml


class TestMLClassifier(unittest.TestCase):
    def setUp(self):
        self.close = synthetic_series(n=252 * 7)["close"]

    def test_features_sem_futuro(self):
        # Alterar preços futuros não pode mudar features passadas.
        feats_a = build_features(self.close)
        shocked = self.close.copy()
        shocked.iloc[-50:] *= 3.0
        feats_b = build_features(shocked)
        pd.testing.assert_frame_equal(feats_a.iloc[:-50], feats_b.iloc[:-50])

    def test_hysteresis(self):
        prob = pd.Series([0.50, 0.56, 0.50, 0.44, 0.54, 0.60])
        self.assertEqual(list(hysteresis_signal(prob)), [0.0, 1.0, 1.0, 0.0, 0.0, 1.0])

    def test_walk_forward_gera_oos(self):
        wf = walk_forward_ml(self.close)
        self.assertGreater(len(wf["oos"]), 500)
        self.assertGreaterEqual(len(wf["folds"]), 3)
        self.assertTrue(wf["probs"]["logistica_C0.1"].loc[wf["oos"].index].between(0, 1).all())


if __name__ == "__main__":
    unittest.main()
