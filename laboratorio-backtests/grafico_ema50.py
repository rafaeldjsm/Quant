"""Gráfico EMA 9/21 vaga 50% no universo vs BOVA11."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np, pandas as pd, yfinance as yf

corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2018-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
sinais = {}
for t in universo:
    c = close[t].dropna()
    if len(c) < 260:
        continue
    sinais[t] = (c.ewm(span=9, adjust=False).mean() >
                 c.ewm(span=21, adjust=False).mean()).astype(float).shift(1).fillna(0)
datas = close.loc['2020-04-15':'2026-04-15'].index
caixa, posicoes, anterior, valores = 1.0, {}, 1.0, []
CAIXA = 1.10 ** (1/252) - 1
for data in datas:
    precos = close.loc[data]
    for t in list(posicoes):
        if sinais[t].get(data, 0) <= 0 and not np.isnan(precos[t]):
            caixa += posicoes.pop(t) * precos[t] * 0.999
    patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
    for t in universo:
        if t in sinais and t not in posicoes and sinais[t].get(data, 0) > 0 and not np.isnan(precos[t]):
            alvo = 0.50 * patrimonio
            if caixa >= alvo:
                caixa -= alvo; posicoes[t] = alvo * 0.999 / precos[t]
    caixa *= (1 + CAIXA)
    patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
    valores.append(patrimonio); anterior = patrimonio
estrategia = pd.Series(valores, index=datas)
bova = close['BOVA11'].loc[datas]
bova = bova / bova.iloc[0]
fig, ax = plt.subplots(figsize=(11, 6))
ax.plot(estrategia.index, estrategia.values, label='EMA 9/21, vaga 50%, universo 70', linewidth=1.6)
ax.plot(bova.index, bova.values, label='BOVA11 (Ibovespa)', linewidth=1.6)
ax.set_yscale('log')
ax.set_ylabel('Patrimônio (base 1, escala log)')
ax.set_title('EMA 9/21 concentrada vs Ibovespa, abr/2020 a abr/2026')
ax.grid(True, alpha=0.3, which='both')
ax.legend()
fig.tight_layout()
fig.savefig('grafico_ema50_vs_ibov.png', dpi=150)
print('final estrategia', round(float(estrategia.iloc[-1]),2),
      'bova', round(float(bova.iloc[-1]),2))
