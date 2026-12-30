"""Varredura de todos os métodos técnicos no universo inteiro.

70 empresas, vagas de 10%, 20%, 30%, 50% e 100% por sinal até
saldo, prioridade por liquidez, caixa a 10%/ano, custo 10 bps,
abr/2020-abr/2026. Resultados consolidados em
resultados_tarde_2026-12-19.csv (transcrição dos valores
reportados em 19/12/2026); vagas grandes exigem o teste de
dependência de caminho antes de qualquer leitura de "melhor".
"""
import sys
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
from estrategia_mes_a_mes_v2 import sinal_sobreposto

corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2018-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
CAIXA = 1.10 ** (1/252) - 1

def sinais_metodo(metodo):
    sinais = {}
    for t in universo:
        c = close[t].dropna()
        if len(c) < 260:
            continue
        if metodo == 'ema_9_21':
            s = (c.ewm(span=9, adjust=False).mean() >
                 c.ewm(span=21, adjust=False).mean()).astype(float)
        elif metodo == 'cruzamento_inclinacao':
            r = c.ewm(span=9, adjust=False).mean()
            s = ((r > c.ewm(span=50, adjust=False).mean()) &
                 (r > r.shift(5))).astype(float)
        elif metodo == 'tendencia_20_100':
            s = (c.rolling(20).mean() > c.rolling(100).mean()).astype(float)
        elif metodo == 'reversao_z20':
            z = (c - c.rolling(20).mean()) / c.rolling(20).std()
            s = (z < -1).astype(float)
        elif metodo == 'aceleracao':
            s = sinal_sobreposto(c)
        elif metodo == 'fibonacci_382':
            topo, fundo = c.rolling(60).max(), c.rolling(60).min()
            linha = topo - 0.382 * (topo - fundo)
            s = ((c > linha) & (c > c.ewm(span=50, adjust=False).mean())).astype(float)
        sinais[t] = s.shift(1).fillna(0)
    return sinais

def simular(sinais, peso=0.10):
    datas = close.loc['2020-04-15':'2026-04-15'].index
    caixa, posicoes, anterior = 1.0, {}, 1.0
    valores, expos = [], []
    for data in datas:
        precos = close.loc[data]
        for t in list(posicoes):
            if sinais[t].get(data, 0) <= 0 and not np.isnan(precos[t]):
                caixa += posicoes.pop(t) * precos[t] * 0.999
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items()
                                 if not np.isnan(precos[t]))
        for t in universo:
            if t in sinais and t not in posicoes and sinais[t].get(data, 0) > 0 \
                    and not np.isnan(precos[t]):
                alvo = peso * patrimonio * min(sinais[t].get(data, 0), 1.0)
                if caixa >= alvo > 0:
                    caixa -= alvo; posicoes[t] = alvo * 0.999 / precos[t]
        caixa *= (1 + CAIXA)
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items()
                                 if not np.isnan(precos[t]))
        valores.append(patrimonio/anterior - 1); anterior = patrimonio
        expos.append(1 - caixa/patrimonio)
    serie = pd.Series(valores, index=datas)
    m = portfolio_metrics(serie)
    return m['cagr_%'], m['sharpe_sobre_caixa'], m['max_drawdown_%'], 100*np.mean(expos)

import sys
for metodo in ['ema_9_21','cruzamento_inclinacao','tendencia_20_100',
               'reversao_z20','aceleracao','fibonacci_382']:
    sinais = sinais_metodo(metodo)
    for peso in [0.1,0.2,0.3,0.5,1.0]:
        cagr, sharpe, dd, expos = simular(sinais, peso)
        print(f"{metodo} peso {peso:.0%}: CAGR {cagr:.1f}% Sharpe {sharpe:.2f} DD {dd:.1f}% exposicao {expos:.0f}%", flush=True)
bova = close['BOVA11'].loc['2020-04-15':'2026-04-15'].pct_change().dropna()
print(f"BOVA11: CAGR {portfolio_metrics(bova)['cagr_%']:.1f}%")
