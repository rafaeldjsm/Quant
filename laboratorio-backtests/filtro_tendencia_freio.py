"""Filtro de tendência com freio sobre GB top10 + logística.

Regra: exposição só quando logística ligada E tendência de alta:
(1) SMA50 hoje > SMA50 de 10 pregões atrás;
(2) fechamento acima da SMA50;
(3) inclinação por barra >= 0,05 x ATR14 (limiar fixado antes do teste).
Sensibilidade: 0,10 x ATR14.
"""
import sys
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
ano = int(sys.argv[1])
lista = prev[prev.ano == ano].nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in lista], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
high = bruto['High'].rename(columns=lambda c: c.replace('.SA', ''))
low = bruto['Low'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
CAIXA = 1.10 ** (1/252) - 1
def atr14(t):
    c, h, l = close[t], high[t], low[t]
    tr = pd.concat([h-l, (h-c.shift()).abs(), (l-c.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/14, adjust=False).mean()
series = {'base': [], 'freio005': [], 'freio010': []}
expos = {'base': [], 'freio005': [], 'freio010': []}
for t in lista:
    c = close[t].dropna()
    prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
    pos = hysteresis_signal(prob)
    sma50 = c.rolling(50).mean()
    inclinacao = (sma50 - sma50.shift(10)) / 10
    for nome, limiar in [('base', None), ('freio005', 0.05), ('freio010', 0.10)]:
        if limiar is None:
            p = pos
        else:
            tendencia = (sma50 > sma50.shift(10)) & (c > sma50) & (inclinacao >= limiar * atr14(t).reindex(c.index))
            p = pos * tendencia.reindex(pos.index).fillna(False).astype(float)
        p = p.loc[f'{ano}-04-15':f'{ano+1}-04-15']
        cc = close[t].reindex(p.index)
        serie = p.shift(1).fillna(0)*cc.pct_change() + (1-p.shift(1).fillna(0))*CAIXA \
            - p.diff().abs().fillna(0)*0.001
        series[nome].append(serie); expos[nome].append(p.fillna(0).mean())
for nome in series:
    total = pd.concat(series[nome], axis=1).mean(axis=1).dropna()
    print(ano, nome, round(100*((1+total).prod()-1),1), 'expos', round(100*np.nanmean(expos[nome])))
