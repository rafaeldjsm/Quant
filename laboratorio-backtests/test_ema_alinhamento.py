"""Testes da inclinação por regressão: confere contra numpy.polyfit."""
import numpy as np
import pandas as pd

from ema_alinhamento import inclinacao_e_t


def test_inclinacao_confere_com_polyfit():
    rng = np.random.default_rng(0)
    serie = pd.Series(np.cumsum(rng.normal(scale=0.01, size=100)))
    inclinacao, _ = inclinacao_e_t(serie, janela=20)
    esperado = np.polyfit(np.arange(20), serie.iloc[80:100], 1)[0]
    assert abs(inclinacao.iloc[99] - esperado) < 1e-12


def test_serie_crescente_tem_t_positivo():
    serie = pd.Series(np.linspace(0, 1, 60))
    inclinacao, t_stat = inclinacao_e_t(serie, janela=20)
    assert inclinacao.iloc[-1] > 0 and t_stat.iloc[-1] > 5
