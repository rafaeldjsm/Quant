"""Ajustes à estratégia mês a mês, propostos e aprovados em 18/12/2026.

1. Âncora no fim do mês civil, em vez de blocos de 21 pregões a
   partir de um dia arbitrário.
2. Blocos sobrepostos: aceleração calculada todo dia (retorno de
   21 pregões vs. os 21 anteriores), com posição fracionária igual
   à fração dos últimos 21 dias em que o sinal estava ligado.
   Isso elimina a dependência da fase dos blocos.
3. Aceleração como filtro sobre o cruzamento EMA 9/21, em vez de
   liga/desliga sozinha.

Mesma régua: 10 ações equiponderadas, 2019-hoje, custo de 10 bps
por mudança de posição, caixa a 10%/ano, excesso e alfa/beta
contra B&H do universo e BOVA11.
"""

import numpy as np
import pandas as pd
import yfinance as yf

from comparacao_mesma_regua import alfa_beta
from ema_alinhamento import CAIXA_DIA
from ema_crossover import TICKERS, portfolio_metrics
from estrategia_mes_a_mes import retorno_com_sinal

BLOCO = 21


def sinal_mes_civil(close: pd.Series) -> pd.Series:
    """Decisão no fechamento do mês: retorno do mês acelerou?"""
    mensal = close.resample("ME").last()
    retorno_mes = mensal.pct_change()
    decisao = (retorno_mes > retorno_mes.shift(1)).astype(float)
    # Decisão do fim do mês vale para o mês seguinte.
    posicao = decisao.shift(1).reindex(close.index, method="ffill")
    return posicao.fillna(1.0)


def sinal_sobreposto(close: pd.Series, fracionario: bool = True) -> pd.Series:
    """Aceleração diária de 21 pregões, com suavização opcional."""
    retorno_21 = close.pct_change(BLOCO)
    ligado = (retorno_21 > retorno_21.shift(BLOCO)).astype(float)
    if fracionario:
        posicao = ligado.rolling(BLOCO).mean()
    else:
        posicao = ligado
    # Sinal de hoje rende amanhã.
    return posicao.shift(1).fillna(1.0)


def sinal_ema(close: pd.Series) -> pd.Series:
    """Cruzamento EMA 9/21, posição rende no dia seguinte."""
    rapida = close.ewm(span=9, adjust=False).mean()
    lenta = close.ewm(span=21, adjust=False).mean()
    return (rapida > lenta).astype(float).shift(1).fillna(0.0)


if __name__ == "__main__":
    bruto = yf.download(TICKERS + ["BOVA11.SA"], start="2015-01-01",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    universo = [t.replace(".SA", "") for t in TICKERS
                if fechamento[t.replace(".SA", "")].first_valid_index()
                is not None
                and fechamento[t.replace(".SA", "")].first_valid_index()
                <= pd.Timestamp("2015-06-01")]

    def carteira(funcao_sinal) -> pd.Series:
        por_ativo = []
        for ativo in universo:
            close = fechamento[ativo].dropna()
            por_ativo.append(retorno_com_sinal(close, funcao_sinal(close)))
        return pd.concat(por_ativo, axis=1).mean(axis=1)

    series = {
        "mes_civil": carteira(sinal_mes_civil),
        "sobreposto_binario": carteira(
            lambda c: sinal_sobreposto(c, fracionario=False)),
        "sobreposto_fracionario": carteira(
            lambda c: sinal_sobreposto(c, fracionario=True)),
        "ema_9_21": carteira(sinal_ema),
        "ema_filtro_aceleracao_civil": carteira(
            lambda c: sinal_ema(c) * sinal_mes_civil(c)),
        "ema_filtro_aceleracao_sobreposto": carteira(
            lambda c: sinal_ema(c) * sinal_sobreposto(c, fracionario=True)),
    }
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
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("estrategia_mes_a_mes_v2_resultado.csv", index=False)
    print(resultado.round(2).to_string(index=False))
