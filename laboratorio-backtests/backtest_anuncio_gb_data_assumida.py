"""Backtest prêmio do anúncio com ITR trimestral + DFP."""
import glob
import numpy as np, pandas as pd, yfinance as yf
from ema_crossover import portfolio_metrics
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
mapa = prev.drop_duplicates('CD_CVM').set_index('CD_CVM').stock.to_dict()
partes = []
for arquivo in sorted(glob.glob('/tmp/itr_cia_aberta_*.csv')):
    df = pd.read_csv(arquivo, sep=';', encoding='latin1')
    df = df[df.VERSAO == 1]
    df['DT_RECEB'] = pd.to_datetime(df.DT_REFER) + pd.Timedelta(days=43)
    partes.append(df[['CD_CVM','DT_RECEB']])
itr = pd.concat(partes)
itr['stock'] = itr.CD_CVM.map(mapa)
itr = itr.dropna(subset=['stock']).drop_duplicates()
itr['DT_RECEB'] = pd.to_datetime(itr.DT_RECEB)
dfp = prev[['stock','DT_RECEB']].dropna().drop_duplicates()
dfp['DT_RECEB'] = pd.to_datetime(dfp.DT_RECEB)  # DFP mantida real
eventos = pd.concat([itr[['stock','DT_RECEB']], dfp]).drop_duplicates()
# filtro GB: só eventos de empresas no top 10 do ano da carteira
esc = {a: set(g.nlargest(10, 'desconto_ev_gradient_boosting').stock)
       for a, g in prev.groupby('ano') if 2020 <= a <= 2025}
def no_top10(linha):
    data = linha.DT_RECEB
    ano = data.year if data >= pd.Timestamp(f'{data.year}-04-15') else data.year - 1
    return linha.stock in esc.get(ano, set())
eventos = eventos[eventos.apply(no_top10, axis=1)]
print('eventos filtrados GB:', len(eventos))
print('eventos ITR+DFP:', len(eventos))
universo = sorted(eventos.stock.unique())
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2018-01-01', end='2026-04-16', auto_adjust=True,
                    progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
datas = close.loc['2020-04-15':'2026-04-15'].index
compras, vendas = {}, {}
for _, ev in eventos.iterrows():
    if ev.stock not in close: continue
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
