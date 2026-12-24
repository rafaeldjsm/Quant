"""Testes da correção de escala de ações na base CVM."""

import pandas as pd

from magic_backtest_cvm import montar_universo


def test_acoes_em_milhares_sao_corrigidas():
    """Valor de mercado < 20 dias de liquidez indica ações em milhares."""
    datas = pd.bdate_range("2026-02-02", periods=50)
    fechamento = pd.DataFrame({"AAAA3": 10.0, "BBBB3": 10.0}, index=datas)
    volume = pd.DataFrame({"AAAA3": 200_000, "BBBB3": 200_000}, index=datas)
    mapa = pd.DataFrame({
        "stock": ["AAAA3", "BBBB3"],
        "sector": ["Industry", "Industry"],
        "CD_CVM": ["000001", "000002"],
    })
    comum = {
        "DT_RECEB": "2026-03-01", "receita": 1_000_000_000,
        "ebit": 100_000_000, "lucro": 50_000_000,
        "ativo_circ": 500_000_000, "caixa": 50_000_000,
        "aplicacoes": 0, "imobilizado": 300_000_000,
        "passivo_circ": 200_000_000, "divida_cp": 20_000_000,
        "divida_lp": 80_000_000, "patrimonio": 600_000_000,
    }
    dfp = pd.DataFrame([
        {"CD_CVM": "000001", "acoes": 100_000, **comum},       # milhares
        {"CD_CVM": "000002", "acoes": 100_000_000, **comum},   # unidades
    ])

    universo = montar_universo(
        pd.Timestamp("2026-04-15"), dfp, mapa, fechamento, volume)

    assert universo.set_index("stock")["valor_mercado"].to_dict() == {
        "AAAA3": 1_000_000_000,
        "BBBB3": 1_000_000_000,
    }
