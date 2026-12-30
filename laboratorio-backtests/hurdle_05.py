"""Rótulo da logística: hurdle 0,2% vs 0,5% em 5 pregões."""
import sys
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ema_crossover import portfolio_metrics
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
ano = int(sys.argv[1])
lista = prev[prev.ano == ano].nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in lista], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
CAIXA = 1.10 ** (1/252) - 1
for hurdle in [0.002, 0.005]:
    series, dur, ops = [], [], set()
    for t in lista:
        c = close[t].dropna()
        prob = walk_forward_ml(c, vol[t], hurdle=hurdle)['probs']['logistica_C0.1'].dropna()
        pos = hysteresis_signal(prob)
        serie = pos.shift(1).fillna(0) * c.pct_change() + (1-pos.shift(1).fillna(0)) * CAIXA \
            - pos.diff().abs().fillna(0) * 0.001
        series.append(serie.loc[f'{ano}-04-15':f'{ano+1}-04-15'])
        janela = pos.loc[f'{ano}-04-15':f'{ano+1}-04-15']
        ops.update(janela.index[janela.diff().fillna(janela.iloc[0] if len(janela) else 0) != 0])
        blocos = (janela != janela.shift()).cumsum()
        dur += [len(g) for _, g in janela.groupby(blocos) if len(g) and g.iloc[0] == 1]
    total = pd.concat(series, axis=1).mean(axis=1).dropna()
    total.to_csv(f'hurdle_{hurdle}_{ano}.csv')
    print(ano, hurdle, 'retorno_ano_%', round(100*((1+total).prod()-1),1),
          'dias_ativos', len(ops), 'trades', len(dur),
          'dur_media', round(float(np.mean(dur)),1) if dur else None)
