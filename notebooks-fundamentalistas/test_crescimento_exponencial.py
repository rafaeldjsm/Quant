"""Testes do crescimento exponencial penalizado por quedas."""

import numpy as np

from crescimento_exponencial import taxa_exponencial


def test_crescimento_estavel_nao_e_penalizado():
    serie = 100 * 1.10 ** np.arange(5)
    taxa, penalizada = taxa_exponencial(serie)
    assert abs(taxa - 0.10) < 1e-9
    assert abs(penalizada - taxa) < 1e-9


def test_queda_intermediaria_e_penalizada():
    estavel = np.array([100, 110, 121, 133.1, 146.41])
    com_queda = np.array([100, 55, 121, 133.1, 146.41])
    _, pen_estavel = taxa_exponencial(estavel)
    taxa_queda, pen_queda = taxa_exponencial(com_queda)
    # Mesmos extremos, mas o caminho com queda vale menos.
    assert pen_queda < pen_estavel
    assert pen_queda < taxa_queda


def test_lucro_negativo_nao_explode():
    taxa, penalizada = taxa_exponencial(
        np.array([-50, -20, 10, 40, 80], dtype=float))
    assert np.isfinite(taxa)
    assert np.isfinite(penalizada)
    assert penalizada <= taxa
