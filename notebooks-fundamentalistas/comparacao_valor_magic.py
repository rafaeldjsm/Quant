"""Comparação na mesma régua: valor intrínseco x Fórmula Mágica.

Mesmo universo elegível, mesmos cortes anuais de abril de 2020 a 2025,
mesmo retorno de 12 meses, mesmo custo de 25 bps sobre o giro e mesmos
benchmarks (universo equiponderado e BOVA11). Estratégias:

- desconto estimado por Random Forest de log(EV), top 10 e top 20;
- earnings yield simples, top 10 e top 20;
- Greenblatt (earnings yield + ROC), top 10 e top 20;
- composto de 5 indicadores, top 10 e top 20.

A base já incorpora a correção de escala de ações da CVM feita em
16/12/2026 em `magic_backtest_cvm.montar_universo`.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from valor_intrinseco_backtest import metricas, retorno_carteira

AQUI = Path(__file__).parent


def ranking_magic(painel: pd.DataFrame, indicadores: dict[str, bool]) -> pd.Series:
    """Soma de ranks dentro de cada ano; menor é melhor."""
    saida = pd.Series(index=painel.index, dtype=float)
    for _, grupo in painel.groupby("ano"):
        ranks = []
        for nome, ascendente in indicadores.items():
            valores = grupo[nome].copy()
            if nome == "pl":
                valores = valores.where(valores > 0)
            ranks.append(valores.rank(ascending=ascendente, method="min"))
        saida.loc[grupo.index] = pd.concat(ranks, axis=1).sum(axis=1)
    return saida


if __name__ == "__main__":
    previsoes = pd.read_csv(AQUI / "valor_intrinseco_previsoes.csv")
    previsoes["score_greenblatt"] = -ranking_magic(
        previsoes, {"earnings_yield": False, "roc": False})
    previsoes["score_composto5"] = -ranking_magic(
        previsoes, {"earnings_yield": False, "roc": False, "pl": True,
                    "roe": False, "mrg_ebit": False})

    universo = previsoes.groupby("ano")["retorno_12m"].mean()
    bova = previsoes.groupby("ano")["retorno_bova11"].first()
    cagr_universo = (1 + universo).prod() ** (1 / len(universo)) - 1
    cagr_bova = (1 + bova).prod() ** (1 / len(bova)) - 1

    estrategias = {
        "valor_intrinseco_rf": "desconto_ev_random_forest",
        "earnings_yield": "desconto_earnings_yield",
        "greenblatt": "score_greenblatt",
        "composto5": "score_composto5",
    }
    linhas = []
    for nome, coluna in estrategias.items():
        for n in [10, 20]:
            retornos, carteiras = retorno_carteira(previsoes, coluna, n)
            m_universo = metricas(retornos, universo)
            m_bova = metricas(retornos, bova)
            sem_2020 = retornos.loc[retornos.index > 2020]
            linhas.append({
                "estrategia": nome, "top_n": n,
                "cagr": m_universo["cagr"],
                "cagr_sem_2020": (1 + sem_2020).prod()
                ** (1 / len(sem_2020)) - 1,
                "vol_anual": m_universo["vol_anual"],
                "drawdown_anual": m_universo["drawdown_anual"],
                "excesso_universo": m_universo["cagr"] - cagr_universo,
                "alfa_universo": m_universo["alfa"],
                "beta_universo": m_universo["beta"],
                "excesso_bova11": m_bova["cagr"] - cagr_bova,
                "alfa_bova11": m_bova["alfa"],
                "beta_bova11": m_bova["beta"],
                "retornos_anuais": ";".join(
                    f"{ano}:{ret:.3f}" for ano, ret in retornos.items()),
                "carteiras": ";".join(
                    f"{ano}:{'/'.join(tickers)}"
                    for ano, tickers in carteiras.items()),
            })
    resultado = pd.DataFrame(linhas).sort_values(
        ["top_n", "cagr"], ascending=[True, False])
    resultado.to_csv(AQUI / "comparacao_valor_magic.csv", index=False)
    print(f"Universo CAGR {cagr_universo:.3f} | BOVA11 CAGR {cagr_bova:.3f}")
    print(resultado.drop(columns=["retornos_anuais", "carteiras"])
          .round(3).to_string(index=False))
