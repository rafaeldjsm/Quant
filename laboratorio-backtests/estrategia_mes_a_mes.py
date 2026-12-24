"""Estratégia mês a mês do notebook EstrategioMes_aMes.ipynb.

Regra original (AGRO3, 3 anos, sem custos): a cada bloco de 21
pregões, comparar o retorno do bloco com o do bloco anterior; se o
retorno acelerou, ficar comprado no bloco seguinte; senão, caixa.
É um sinal de aceleração (segunda derivada), não de momentum
simples: um mês positivo mas mais fraco que o anterior manda sair,
e um mês negativo mas menos ruim que o anterior manda ficar.

Teste honesto, mesma régua do laboratório:
- Universo: 10 ações sobreviventes do Trade RAF com histórico
  desde 2015, equiponderadas; também BOVA11 sozinho e AGRO3.
- Período 2019-hoje, custo de 10 bps por mudança de posição,
  caixa a 10%/ano, sinal do bloco rende no bloco seguinte.
- Variantes: aceleração (original), retorno do bloco positivo
  (momentum clássico de 1 mês) e aceleração com âncora deslocada
  em 10 pregões (sensibilidade ao dia de início dos blocos).
- Excesso e alfa/beta contra B&H do universo e BOVA11.
"""

import numpy as np
import pandas as pd
import yfinance as yf

from comparacao_mesma_regua import alfa_beta
from ema_alinhamento import CAIXA_DIA
from ema_crossover import TICKERS, portfolio_metrics

BLOCO = 21
CUSTO = 0.0010


def sinal_blocos(close: pd.Series, regra: str = "aceleracao",
                 deslocamento: int = 0) -> pd.Series:
    """Posição diária (0/1) decidida no fim de cada bloco de 21 dias."""
    precos = close.iloc[deslocamento:]
    marcos = precos.iloc[::BLOCO]
    retorno_bloco = marcos.pct_change()
    if regra == "aceleracao":
        decisao = (retorno_bloco > retorno_bloco.shift(1)).astype(float)
    elif regra == "momentum":
        decisao = (retorno_bloco > 0).astype(float)
    else:
        raise ValueError(regra)
    # Decisão tomada no marco vale para o bloco seguinte.
    posicao = decisao.shift(1).reindex(precos.index, method="ffill")
    return posicao.fillna(1.0).reindex(close.index).fillna(1.0)


def retorno_com_sinal(close: pd.Series, posicao: pd.Series) -> pd.Series:
    """Retorno diário com custo por mudança e caixa rendendo fora."""
    retorno = close.pct_change()
    mudanca = posicao.diff().abs().fillna(0)
    return (posicao * retorno + (1 - posicao) * CAIXA_DIA
            - mudanca * CUSTO)


if __name__ == "__main__":
    bruto = yf.download(TICKERS + ["BOVA11.SA", "AGRO3.SA"],
                        start="2015-01-01", auto_adjust=True,
                        progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    universo = [t.replace(".SA", "") for t in TICKERS
                if fechamento[t.replace(".SA", "")].first_valid_index()
                is not None
                and fechamento[t.replace(".SA", "")].first_valid_index()
                <= pd.Timestamp("2015-06-01")]
    print("Universo:", universo)

    series = {}
    for regra, desloc in [("aceleracao", 0), ("momentum", 0),
                          ("aceleracao", 10)]:
        nome = f"{regra}" + (f"_desloc{desloc}" if desloc else "")
        por_ativo = []
        for ativo in universo:
            close = fechamento[ativo].dropna()
            por_ativo.append(retorno_com_sinal(
                close, sinal_blocos(close, regra, desloc)))
        series[nome] = pd.concat(por_ativo, axis=1).mean(axis=1)
    for ativo in ("BOVA11", "AGRO3"):
        close = fechamento[ativo].dropna()
        series[f"aceleracao_{ativo}"] = retorno_com_sinal(
            close, sinal_blocos(close, "aceleracao"))

    bh = fechamento[universo].pct_change().mean(axis=1)
    ibov = fechamento["BOVA11"].pct_change()
    inicio = "2019-01-01"
    bh, ibov = bh.loc[inicio:], ibov.loc[inicio:]
    linhas = []
    for nome, serie in series.items():
        serie = serie.loc[inicio:].dropna()
        m = portfolio_metrics(serie)
        alfa_bh, beta_bh = alfa_beta(serie, bh)
        alfa_ib, beta_ib = alfa_beta(serie, ibov)
        linhas.append({
            "estrategia": nome, "cagr_%": m["cagr_%"],
            "vol_%": m["vol_anual_%"], "sharpe_caixa": m["sharpe_sobre_caixa"],
            "drawdown_%": m["max_drawdown_%"],
            "excesso_bh_pp": round(m["cagr_%"]
                                   - portfolio_metrics(bh)["cagr_%"], 2),
            "alfa_bh": alfa_bh, "beta_bh": beta_bh,
            "excesso_ibov_pp": round(m["cagr_%"]
                                     - portfolio_metrics(ibov)["cagr_%"], 2),
            "alfa_ibov": alfa_ib, "beta_ibov": beta_ib,
        })
    for nome, serie in [("BENCH_bh_universo", bh), ("BENCH_bova11", ibov)]:
        m = portfolio_metrics(serie)
        linhas.append({"estrategia": nome, "cagr_%": m["cagr_%"],
                       "vol_%": m["vol_anual_%"], "sharpe_caixa": m["sharpe_sobre_caixa"],
                       "drawdown_%": m["max_drawdown_%"]})
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("estrategia_mes_a_mes_resultado.csv", index=False)
    print(resultado.round(2).to_string(index=False))
