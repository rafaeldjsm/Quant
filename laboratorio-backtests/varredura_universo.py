"""Varredura diária da cauda de canguru em todo o universo.

Ideia de Rafael (19/12/2026): sinal raro no top 10 pode virar
carteira se varrermos todas as empresas disponíveis. Vaga de 10%
por sinal até acabar o saldo, prazo de 3 pregões, stop no meio
do pavio, caixa a 10%/ano, custo de 10 bps.
"""
import numpy as np, pandas as pd, yfinance as yf
from cauda_canguru import caudas
from ema_crossover import portfolio_metrics

import sys
PESO = float(sys.argv[1]) if len(sys.argv) > 1 else 0.10
corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = sorted(corte.stock.unique())
print('universo:', len(universo), 'empresas')
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2019-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
sinais, precos = {}, {}
for t in universo:
    try:
        ohlc = pd.DataFrame({c: bruto[c][f'{t}.SA'] for c in
                             ['Open','High','Low','Close']}).dropna()
    except KeyError:
        continue
    if len(ohlc) < 100:
        continue
    sinais[t] = caudas(ohlc)
    precos[t] = ohlc
datas = bruto['Close'].loc['2020-04-15':'2026-04-15'].index
caixa, posicoes, anterior = 1.0, {}, 1.0
valores, expos, ntrades = [], [], 0
CAIXA = 1.10 ** (1/252) - 1
for i, data in enumerate(datas):
    # saídas: prazo de 3 pregões ou stop
    for t in list(posicoes):
        entrada, stop, qtd = posicoes[t]
        ohlc = precos[t]
        if data not in ohlc.index:
            continue
        if ohlc.loc[data, 'Low'] <= stop:
            preco_saida = min(stop, ohlc.loc[data, 'Open'])
            caixa += qtd * preco_saida * 0.999; posicoes.pop(t)
        elif (datas.get_loc(data) - entrada) >= 3:
            caixa += qtd * ohlc.loc[data, 'Close'] * 0.999; posicoes.pop(t)
    patrimonio = caixa + sum(q * precos[t].loc[data, 'Close']
                             for t, (_, _, q) in posicoes.items()
                             if data in precos[t].index)
    # entradas: sinal ontem, entra no fechamento de hoje
    if i > 0:
        ontem = datas[i-1]
        for t in universo:
            if t in posicoes or t not in sinais:
                continue
            if ontem in sinais[t].index and sinais[t].loc[ontem] \
                    and data in precos[t].index:
                alvo = PESO * patrimonio
                if caixa >= alvo:
                    ohlc = precos[t]
                    pavio_meio = (ohlc.loc[ontem, 'Low'] +
                                  min(ohlc.loc[ontem,'Open'], ohlc.loc[ontem,'Close'])) / 2
                    caixa -= alvo
                    posicoes[t] = (i, pavio_meio,
                                   alvo * 0.999 / ohlc.loc[data, 'Close'])
                    ntrades += 1
    caixa *= (1 + CAIXA)
    patrimonio = caixa + sum(q * precos[t].loc[data, 'Close']
                             for t, (_, _, q) in posicoes.items()
                             if data in precos[t].index)
    valores.append(patrimonio/anterior - 1); anterior = patrimonio
    expos.append(1 - caixa/patrimonio)
serie = pd.Series(valores, index=datas)
m = portfolio_metrics(serie)
print(f"CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
      f"DD {m['max_drawdown_%']:.1f}% exposicao media {np.mean(expos):.1%} "
      f"trades {ntrades}")
bova = bruto['Close']['BOVA11.SA'].loc[datas].pct_change().dropna()
print(f"BOVA11 CAGR {portfolio_metrics(bova)['cagr_%']:.1f}%")
serie.to_csv('varredura_universo_serie.csv')
