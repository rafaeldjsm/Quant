"""Estudo de evento: retorno ao redor da data ex-dividendo."""
import numpy as np, pandas as pd, yfinance as yf
corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.nlargest(50, 'liquidez').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2018-01-01', end='2026-04-16', auto_adjust=False,
                    progress=False, threads=True, actions=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
divs = bruto['Dividends'].rename(columns=lambda c: c.replace('.SA', ''))
ret = close.pct_change()
ret_excesso = ret.sub(ret['BOVA11'], axis=0)
janelas = {(a, b): [] for a, b in [(-10,-6),(-5,-1),(0,0),(1,5),(6,10),(-5,5)]}
n_eventos = 0
for t in universo:
    datas_ex = divs.index[divs[t] > 0]
    serie = ret_excesso[t]
    for data in datas_ex:
        if data not in serie.index: continue
        i = serie.index.get_loc(data)
        if i < 11 or i + 11 >= len(serie): continue
        n_eventos += 1
        for (a, b), lista in janelas.items():
            lista.append(serie.iloc[i+a:i+b+1].sum())
print('eventos:', n_eventos)
for janela, lista in janelas.items():
    arr = np.array(lista)
    print(f"janela {janela}: excesso medio {arr.mean():.2%} mediana {np.median(arr):.2%} "
          f"positivos {(arr>0).mean():.0%}")
