"""Fibonacci sistematizado nas escolhas do Gradient Boosting.

Ideia de Rafael (18/12/2026): tirar a arbitrariedade do desenho
manual. Topo e fundo são máxima/mínima de 60 pregões; a linha de
retração é topo - nível*(topo-fundo). Compra quando o preço cruza
a linha para cima em tendência (acima da EMA 50), sai se perder
97% da linha ou em 20 pregões. Vaga de 10%, caixa a 10%/ano.
Níveis placebo fora da sequência testam se 38,2/50/61,8 têm algo
de especial.
"""

import numpy as np
import pandas as pd
import yfinance as yf

from ema_crossover import portfolio_metrics

CAIXA_DIA = 1.10 ** (1 / 252) - 1


def sinal_fibonacci(close: pd.Series, nivel: float = 0.618,
                    janela: int = 60) -> pd.Series:
    topo = close.rolling(janela).max()
    fundo = close.rolling(janela).min()
    linha = topo - nivel * (topo - fundo)
    tendencia = close > close.ewm(span=50, adjust=False).mean()
    cruzou = (close > linha) & (close.shift(1) <= linha.shift(1))
    posicao = np.zeros(len(close))
    holding, dias = False, 0
    for i in range(len(close)):
        if not holding and cruzou.iloc[i] and tendencia.iloc[i]:
            holding, dias = True, 0
        elif holding:
            dias += 1
            if close.iloc[i] < linha.iloc[i] * 0.97 or dias >= 20:
                holding = False
        posicao[i] = 1.0 if holding else 0.0
    return pd.Series(posicao, index=close.index).shift(1).fillna(0.0)


if __name__ == "__main__":
    previsoes = pd.read_csv(
        "/home/hatch/workspace/your_files/notebooks-check/"
        "valor_intrinseco_previsoes.csv")
    escolhas = {ano: grupo.nlargest(10, "desconto_ev_gradient_boosting")
                ["stock"].tolist()
                for ano, grupo in previsoes.groupby("ano")
                if 2020 <= ano <= 2025}
    tickers = sorted({t for lista in escolhas.values() for t in lista})
    bruto = yf.download([f"{t}.SA" for t in tickers],
                        start="2019-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    linhas = []
    for nivel in [0.30, 0.382, 0.45, 0.50, 0.55, 0.618, 0.70, 0.786]:
        for janela in [40, 60, 120]:
            series = []
            for ano, lista in escolhas.items():
                por_papel = []
                for ticker in lista:
                    close = fechamento[ticker].dropna()
                    posicao = sinal_fibonacci(close, nivel, janela)
                    serie = (posicao * close.pct_change()
                             + (1 - posicao) * CAIXA_DIA
                             - posicao.diff().abs().fillna(0) * 0.001)
                    por_papel.append(serie.loc[f"{ano}-04-15":
                                               f"{ano + 1}-04-15"])
                series.append(pd.concat(por_papel, axis=1).mean(axis=1))
            total = pd.concat(series).sort_index().dropna()
            m = portfolio_metrics(total)
            sem = total.loc["2021-04-15":]
            linhas.append({
                "nivel": nivel, "janela": janela, "cagr_%": m["cagr_%"],
                "cagr_sem2020_%": 100 * ((1 + sem).prod()
                                         ** (252 / len(sem)) - 1),
                "sharpe": m["sharpe_sobre_caixa"],
                "drawdown_%": m["max_drawdown_%"]})
            print(linhas[-1])
    pd.DataFrame(linhas).to_csv("fibonacci_sistematico.csv", index=False)
