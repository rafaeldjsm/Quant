"""Menor EV/EBIT por setor, uma empresa por setor, anual."""
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
print(prev.columns.tolist())

painel = prev[(prev.ano >= 2020) & (prev.ano <= 2025)].copy()
painel['ev_ebit'] = painel.ev / painel.ebit
painel = painel[(painel.ebit > 0) & (painel.ev > 0)]
for nome, filtro in [
    ('menor EV/EBIT por setor', lambda g: g.nsmallest(1, 'ev_ebit')),
    ('2 menores por setor', lambda g: g.nsmallest(2, 'ev_ebit')),
    ('menor EV/EBIT por setor, ROE>0', lambda g: g[g.roe > 0].nsmallest(1, 'ev_ebit')),
    ('10 menores EV/EBIT geral', None)]:
    retornos = []
    for ano, grupo in painel.groupby('ano'):
        if filtro is None:
            escolhidas = grupo.nsmallest(10, 'ev_ebit')
        else:
            escolhidas = grupo.groupby('setor', group_keys=False).apply(filtro)
        retornos.append(escolhidas.retorno_12m.mean())
    retornos = np.array(retornos)
    cagr = np.prod(1+retornos) ** (1/len(retornos)) - 1
    sem = np.prod(1+retornos[1:]) ** (1/5) - 1
    print(f"{nome}: CAGR {cagr:.1%} sem2020 {sem:.1%} anos {[f'{r:.0%}' for r in retornos]}")
bova = painel.groupby('ano').retorno_bova11.first().values
print('BOVA11:', f"{np.prod(1+bova)**(1/6)-1:.1%}", [f'{r:.0%}' for r in bova])
