"""Testes do PSBe: multiplicador e fórmula."""

import numpy as np

from psbe_valor_intrinseco import multiplicador, valor_psbe


def test_multiplicador_pico_em_um_sobre_e():
    pico = multiplicador(1 / np.e, k=7.65)
    assert pico > multiplicador(0.10, k=7.65)
    assert pico > multiplicador(0.80, k=7.65)
    assert abs(pico - np.exp(7.65 / np.e)) < 1e-9


def test_multiplicador_simetrico_e_limites():
    assert multiplicador(-0.2) == multiplicador(0.2)
    assert multiplicador(0) == 1.0
    assert abs(multiplicador(1.0) - 1.0) < 1e-9


def test_valor_psbe_manual():
    # PL=100, RL=200, LL=40 (margem 20%), RNO=0, k=7,65.
    esperado = 100 + 200 + 40 * multiplicador(0.2, 7.65)
    assert abs(valor_psbe(100, 200, 40, 0, 7.65) - esperado) < 1e-9
