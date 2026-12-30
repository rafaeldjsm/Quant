"""Limiares de entrada/saída da logística no top 10 GB."""
import sys
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ml_classifier import walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
ano = int(sys.argv[1])
lista = prev[prev.ano == ano].nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in lista], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
probs = {}
for t in lista:
    c = close[t].dropna()
    probs[t] = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
CAIXA = 1.10 ** (1/252) - 1
for entrada, saida in [(0.50,0.50),(0.55,0.45),(0.60,0.40),(0.55,0.35),(0.65,0.45),(0.60,0.50)]:
    series, ops = [], 0
    for t in lista:
        prob = probs[t]
        estado, valores = 0, []
        for p in prob:
            if p >= entrada: estado = 1
            elif p < saida: estado = 0
            valores.append(estado)
        pos = pd.Series(valores, index=prob.index, dtype=float)
        janela = pos.loc[f'{ano}-04-15':f'{ano+1}-04-15']
        ops += int(janela.diff().abs().fillna(0).sum())
        c = close[t].reindex(janela.index)
        serie = janela.shift(1).fillna(0)*c.pct_change() + (1-janela.shift(1).fillna(0))*CAIXA \
            - janela.diff().abs().fillna(0)*0.001
        series.append(serie)
    total = pd.concat(series, axis=1).mean(axis=1).dropna()
    print(ano, entrada, saida, round(100*((1+total).prod()-1),1), 'ops', ops)
