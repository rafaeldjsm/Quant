"""Backtest do prêmio do anúncio: compra 5 pregões antes da DFP,
vende 5 depois, vaga de 10% até saldo, caixa a 10%/ano."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
eventos = prev[['stock','DT_RECEB']].dropna().drop_duplicates()
eventos['DT_RECEB'] = pd.to_datetime(eventos.DT_RECEB)
universo = sorted(eventos.stock.unique())
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2015-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
datas = close.loc['2016-01-01':'2026-04-15'].index
# agenda: compra em -5, venda em +5 pregões do anúncio
compras, vendas = {}, {}
for _, ev in eventos.iterrows():
    serie = close[ev.stock].dropna()
    posteriores = serie.index[serie.index >= ev.DT_RECEB]
    if len(posteriores) == 0: continue
    i = serie.index.get_loc(posteriores[0])
    if i < 6 or i + 6 >= len(serie): continue
    compras.setdefault(serie.index[i-5], []).append(ev.stock)
    vendas.setdefault(serie.index[i+5], []).append(ev.stock)
CAIXA = 1.10 ** (1/252) - 1
for peso in [0.10, 0.20, 0.50]:
    caixa, posicoes, anterior, valores, expos, n = 1.0, {}, 1.0, [], [], 0
    for data in datas:
        precos = close.loc[data]
        for t in vendas.get(data, []):
            if t in posicoes and not np.isnan(precos[t]):
                caixa += posicoes.pop(t) * precos[t] * 0.999
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        for t in compras.get(data, []):
            if t not in posicoes and not np.isnan(precos[t]):
                alvo = peso * patrimonio
                if caixa >= alvo:
                    caixa -= alvo; posicoes[t] = alvo*0.999/precos[t]; n += 1
        caixa *= (1+CAIXA)
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        valores.append(patrimonio/anterior-1); anterior = patrimonio
        expos.append(1-caixa/patrimonio)
    m = portfolio_metrics(pd.Series(valores, index=datas))
    print(f"vaga {peso:.0%}: CAGR {m['cagr_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
          f"DD {m['max_drawdown_%']:.1f}% exposicao {np.mean(expos):.0%} trades {n}")
bova = close['BOVA11'].loc[datas].pct_change().dropna()
print(f"BOVA11 CAGR {portfolio_metrics(bova)['cagr_%']:.1f}%")
