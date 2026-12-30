"""Estudo de evento: prêmio do anúncio de resultados (DFP)."""
import numpy as np, pandas as pd, yfinance as yf
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
eventos = prev[['stock','DT_RECEB']].dropna().drop_duplicates()
eventos['DT_RECEB'] = pd.to_datetime(eventos.DT_RECEB)
universo = sorted(eventos.stock.unique())
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2015-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
ret = close.pct_change()
excesso = ret.sub(ret['BOVA11'], axis=0)
janelas = {(a,b): [] for a,b in [(-10,-6),(-5,-1),(-1,1),(0,1),(2,5),(6,10),(-5,5)]}
n = 0
for _, ev in eventos.iterrows():
    serie = excesso[ev.stock].dropna()
    posteriores = serie.index[serie.index >= ev.DT_RECEB]
    if len(posteriores) == 0: continue
    i = serie.index.get_loc(posteriores[0])
    if i < 11 or i + 11 >= len(serie): continue
    n += 1
    for (a,b), lista in janelas.items():
        lista.append(serie.iloc[i+a:i+b+1].sum())
print('eventos DFP:', n)
for janela, lista in janelas.items():
    arr = np.array(lista)
    print(f"janela {janela}: excesso medio {arr.mean():.2%} mediana {np.median(arr):.2%} positivos {(arr>0).mean():.0%}")
