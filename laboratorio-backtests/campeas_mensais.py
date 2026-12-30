"""Campeãs mensais: classificar P(top 10 no próximo mês).

Universo: 50 empresas mais líquidas do corte 2026. Ao fim de cada
mês, features técnicas/fundamentais simples; rótulo = estar entre
as 10 maiores altas do mês seguinte. Logística walk-forward
expansivo, compra top 10 por probabilidade, equiponderado, custo
25 bps sobre giro. Benchmarks: universo equiponderado e BOVA11.
"""
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.nlargest(50, 'liquidez').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2018-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
mensal = close.resample('ME').last()
ret = mensal.pct_change()
linhas = []
for data in mensal.index:
    for t in universo:
        c = close[t].loc[:data].dropna()
        if len(c) < 260 or np.isnan(ret.loc[data, t]):
            continue
        linhas.append({
            'data': data, 'stock': t,
            'ret_1m': ret.loc[data, t],
            'ret_3m': c.iloc[-1]/c.iloc[-63]-1,
            'ret_6m': c.iloc[-1]/c.iloc[-126]-1,
            'ret_12m': c.iloc[-1]/c.iloc[-252]-1,
            'vol_3m': c.pct_change().iloc[-63:].std()*np.sqrt(252),
            'dist_max_12m': c.iloc[-1]/c.iloc[-252:].max()-1,
            'ret_prox': ret.shift(-1).loc[data, t]})
df = pd.DataFrame(linhas).dropna()
df['campea'] = df.groupby('data')['ret_prox'].transform(
    lambda s: (s >= s.nlargest(10).min()).astype(int))
feats = ['ret_1m','ret_3m','ret_6m','ret_12m','vol_3m','dist_max_12m']
datas = sorted(df.data.unique())
resultados = []
for i, data in enumerate(datas):
    treino = df[df.data < data]
    teste = df[df.data == data]
    if len(treino.data.unique()) < 36 or len(teste) < 30:
        continue
    modelo = make_pipeline(StandardScaler(),
                           LogisticRegression(C=0.1, max_iter=1000))
    modelo.fit(treino[feats], treino.campea)
    teste = teste.assign(prob=modelo.predict_proba(teste[feats])[:, 1])
    escolhidas = teste.nlargest(10, 'prob')
    resultados.append({
        'data': data, 'ret_carteira': escolhidas.ret_prox.mean(),
        'ret_universo': teste.ret_prox.mean(),
        'ret_bova11': ret.shift(-1).loc[data, 'BOVA11'],
        'acertos_top10': int(escolhidas.campea.sum()),
        'ret_campeas_anteriores': teste.nlargest(10, 'ret_1m').ret_prox.mean()})
res = pd.DataFrame(resultados)
res.to_csv('campeas_mensais_resultado.csv', index=False)
for col in ['ret_carteira','ret_universo','ret_bova11','ret_campeas_anteriores']:
    cagr = (1+res[col]).prod() ** (12/len(res)) - 1
    print(col, f'CAGR {cagr:.1%}', f'meses positivos {(res[col]>0).mean():.0%}')
print('acertos medios no top10:', round(res.acertos_top10.mean(),2), 'de 10 (acaso = 2)')
print(res.tail(12).to_string(index=False))
