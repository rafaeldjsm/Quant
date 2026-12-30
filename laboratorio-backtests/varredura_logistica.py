"""Varredura logística no universo, 10% por sinal até saldo."""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ema_crossover import portfolio_metrics
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2015-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
sinais = {}
for t in universo:
    c = close[t].dropna()
    if len(c) < 500:
        continue
    prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
    sinais[t] = hysteresis_signal(prob).shift(1).fillna(0)
    print(t, flush=True)
datas = close.loc['2020-04-15':'2026-04-15'].index
caixa, posicoes, anterior, valores, expos = 1.0, {}, 1.0, [], []
CAIXA = 1.10 ** (1/252) - 1
for data in datas:
    precos = close.loc[data]
    for t in list(posicoes):
        if sinais[t].get(data, 0) <= 0 and not np.isnan(precos[t]):
            caixa += posicoes.pop(t) * precos[t] * 0.999
    patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
    for t in universo:
        if t in sinais and t not in posicoes and sinais[t].get(data, 0) > 0 and not np.isnan(precos[t]):
            alvo = 0.10 * patrimonio
            if caixa >= alvo:
                caixa -= alvo; posicoes[t] = alvo * 0.999 / precos[t]
    caixa *= (1 + CAIXA)
    patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
    valores.append(patrimonio/anterior - 1); anterior = patrimonio
    expos.append(1 - caixa/patrimonio)
m = portfolio_metrics(pd.Series(valores, index=datas))
print(f"logistica: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
      f"DD {m['max_drawdown_%']:.1f}% exposicao {100*np.mean(expos):.0f}%")
