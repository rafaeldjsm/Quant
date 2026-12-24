"""Cesta de varejo em épocas festivas: excesso e estratégia completa.

Pergunta registrada em 20/12/2026: comprar varejo nas épocas festivas
gera bom excesso? Cesta equiponderada diária (média dos retornos
diários) de MGLU3, LREN3, CEAB3, VIVA3, LJQQ3, SBFG3, ALPA4 e
AMER3, jan/2015 a abr/2026, preços ajustados via yfinance.

Duas leituras, que não devem ser confundidas:
1. Excesso mensal geométrico da cesta contra o BOVA11 no mês.
2. Estratégia completa: dentro da cesta só nos meses indicados,
   caixa a 10%/ano no resto do ano, sem custos de giro.

Resultado reportado em 20/12/2026: Natal quase nada (nov-dez
+0,16%/mês de excesso); maio +3,78%/mês, mas em boa parte porque
o BOVA11 vai mal em maio. Nenhuma janela festiva bate o BOVA11
(13,4% de CAGR no recorte) de forma convincente como estratégia.
"""
import numpy as np
import pandas as pd
import yfinance as yf

from ema_crossover import portfolio_metrics

TICKERS: list[str] = ["MGLU3", "LREN3", "CEAB3", "VIVA3",
                      "LJQQ3", "SBFG3", "ALPA4", "AMER3"]
CAIXA_DIARIO: float = 1.10 ** (1 / 252) - 1


def carregar_retornos() -> pd.DataFrame:
    """Retornos diários da cesta (média simples) e do BOVA11."""
    precos = yf.download(
        [f"{t}.SA" for t in TICKERS] + ["BOVA11.SA"],
        start="2015-01-01", end="2026-04-16",
        auto_adjust=True, progress=False,
    )["Close"]
    precos.columns = [c.replace(".SA", "") for c in precos.columns]
    retornos = precos.pct_change()
    return pd.DataFrame({
        "cesta": retornos[TICKERS].mean(axis=1, skipna=True),
        "bova": retornos["BOVA11"],
    }).dropna()


def retorno_mensal_medio(serie: pd.Series) -> float:
    """Retorno mensal geométrico médio de uma série de meses, em %."""
    return 100 * ((1 + serie).prod() ** (1 / len(serie)) - 1)


def tabela_festiva(df: pd.DataFrame, meses: list[int]) -> dict:
    """Retorno absoluto da cesta, do BOVA11 e excesso no intervalo.

    Os três números saem da mesma seleção de meses, para a tabela do
    post não misturar excesso de uma rodada com retorno de outra.
    """
    mensal = df.groupby([df.index.year, df.index.month]).apply(
        lambda s: (1 + s).prod() - 1)
    sel = mensal[mensal.index.get_level_values(1).isin(meses)]
    razao = (1 + sel["cesta"]) / (1 + sel["bova"])
    return {
        "cesta_%_mes": retorno_mensal_medio(sel["cesta"]),
        "bova_%_mes": retorno_mensal_medio(sel["bova"]),
        "excesso_%_mes": retorno_mensal_medio(razao - 1),
        "meses": len(sel),
    }


def excesso_mensal(df: pd.DataFrame, meses: list[int]) -> float:
    """Excesso geométrico mensal da cesta contra o BOVA11, em %."""
    return tabela_festiva(df, meses)["excesso_%_mes"]


def estrategia(df: pd.DataFrame, meses: list[int]) -> dict:
    """Dentro da cesta nos meses indicados; caixa no resto do ano."""
    dentro = df.index.month.isin(meses)
    serie = pd.Series(np.where(dentro, df["cesta"], CAIXA_DIARIO),
                      index=df.index)
    return portfolio_metrics(serie)


if __name__ == "__main__":
    dados = carregar_retornos()
    for nome, meses in [("nov-dez", [11, 12]), ("dezembro", [12]),
                        ("janeiro", [1]), ("maio", [5]),
                        ("junho", [6]),
                        ("resto", [2, 3, 4, 7, 8, 9, 10])]:
        t = tabela_festiva(dados, meses)
        print(f"{nome}: cesta {t['cesta_%_mes']:+.2f}%/mes | "
              f"BOVA11 {t['bova_%_mes']:+.2f}%/mes | "
              f"excesso {t['excesso_%_mes']:+.2f}%/mes | "
              f"n={t['meses']} meses")
    for nome, meses in [("so maio", [5]), ("nov-dez", [11, 12]),
                        ("so dezembro", [12]),
                        ("maio+dezembro", [5, 12])]:
        m = estrategia(dados, meses)
        print(f"{nome}: CAGR {m['cagr_%']:.1f}% "
              f"Sharpe {m['sharpe_sobre_caixa']:.2f} "
              f"DD {m['max_drawdown_%']:.1f}%")
    m = portfolio_metrics(dados["bova"])
    print(f"BOVA11 ano todo: CAGR {m['cagr_%']:.1f}%")
