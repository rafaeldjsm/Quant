"""Duração das operações da logística e dias ativos por ano."""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
esc = {a: g.nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
       for a, g in prev.groupby('ano') if a in ([int(x) for x in __import__('sys').argv[1:]] or list(range(2020,2026)))}
linhas, todas = [], []
for ano, lista in esc.items():
    bruto = yf.download([f'{t}.SA' for t in lista], start='2015-01-01',
                        end='2026-04-16', auto_adjust=True,
                        progress=False, threads=True)
    close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
    vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
    ops, dur, expos, n_ops = set(), [], [], 0
    for t in lista:
        c = close[t].dropna()
        prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
        pos = hysteresis_signal(prob).loc[f'{ano}-04-15':f'{ano+1}-04-15']
        if pos.empty:
            continue
        mud = pos.diff().fillna(pos.iloc[0])
        ops.update(pos.index[mud != 0]); n_ops += int((mud != 0).sum())
        blocos = (pos != pos.shift()).cumsum()
        for _, g in pos.groupby(blocos):
            if g.iloc[0] == 1:
                dur.append(len(g))
        expos.append(pos.mean())
    todas += dur
    linhas.append({'ano': f'{ano}/{ano+1}', 'dias_ativos': len(ops),
                   'operacoes': n_ops, 'trades': len(dur),
                   'duracao_media_pregoes': np.mean(dur),
                   'duracao_mediana': np.median(dur),
                   'exposicao_media_%': 100*np.mean(expos)})
    print(linhas[-1], flush=True)
pd.DataFrame(linhas).to_csv('duracao_operacoes.csv', index=False)
print(f"GERAL media {np.mean(todas):.1f} mediana {np.median(todas):.0f} "
      f"p25 {np.percentile(todas,25):.0f} p75 {np.percentile(todas,75):.0f} max {max(todas)}")
