"""Testes do DCF: Gordon, crescimento e WACC."""

import numpy as np

from dcf_valor_intrinseco import valor_dcf, wacc


def test_sem_crescimento_aproxima_gordon():
    # g inicial = g terminal: FCFF constante em termos de Gordon.
    ev = valor_dcf(ebit=100, crescimento=0.04, roc=0.20, taxa_desconto=0.12)
    nopat = 100 * 0.66
    esperado = nopat * 1.04 * (1 - 0.04 / 0.20) / (0.12 - 0.04)
    assert abs(ev - esperado) / esperado < 0.02


def test_maior_crescimento_maior_valor():
    baixo = valor_dcf(100, 0.02, 0.20, 0.12)
    alto = valor_dcf(100, 0.15, 0.20, 0.12)
    assert alto > baixo


def test_wacc_sem_divida_e_ke():
    assert wacc(100, 0) == 0.15
    assert wacc(50, 50) < 0.15
