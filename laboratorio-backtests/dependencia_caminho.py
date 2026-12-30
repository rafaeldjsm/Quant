"""EMA 9/21 vaga 50%: embaralha prioridade da fila 30 vezes."""
import numpy as np, pandas as pd, yfinance as yf
corte = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo], start='2018-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
sinais = {}
for t in universo:
    c = close[t].dropna()
    if len(c) < 260: continue
    sinais[t] = (c.ewm(span=9, adjust=False).mean() >
                 c.ewm(span=21, adjust=False).mean()).astype(float).shift(1).fillna(0)
datas = close.loc['2020-04-15':'2026-04-15'].index
CAIXA = 1.10 ** (1/252) - 1
def simular(ordem):
    caixa, posicoes = 1.0, {}
    for data in datas:
        precos = close.loc[data]
        for t in list(posicoes):
            if sinais[t].get(data, 0) <= 0 and not np.isnan(precos[t]):
                caixa += posicoes.pop(t) * precos[t] * 0.999
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        for t in ordem:
            if t in sinais and t not in posicoes and sinais[t].get(data, 0) > 0 and not np.isnan(precos[t]):
                alvo = 0.50 * patrimonio
                if caixa >= alvo:
                    caixa -= alvo; posicoes[t] = alvo * 0.999 / precos[t]
        caixa *= (1 + CAIXA)
    patrimonio = caixa + sum(q*close[t].dropna().iloc[-1] for t, q in posicoes.items())
    return patrimonio ** (1/6) - 1
print('liquidez:', f"{simular(universo):.1%}")
print('alfabetica:', f"{simular(sorted(universo)):.1%}")
rng = np.random.default_rng(42)
resultados = []
for _ in range(30):
    ordem = list(rng.permutation(universo))
    resultados.append(simular(ordem))
resultados = np.array(resultados)
print(f"aleatorias: mediana {np.median(resultados):.1%} min {resultados.min():.1%} "
      f"max {resultados.max():.1%} p25 {np.percentile(resultados,25):.1%} p75 {np.percentile(resultados,75):.1%}")
