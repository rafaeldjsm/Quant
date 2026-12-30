"""Top 20 GB, 10% por sinal até saldo, hurdle semanal variando."""
import sys
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ml_classifier import hysteresis_signal, walk_forward_ml
ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
ano = int(sys.argv[1])
ranking = prev[prev.ano == ano].nlargest(20, 'desconto_ev_gradient_boosting').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in ranking], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
CAIXA = 1.10 ** (1/252) - 1
for hurdle in [0.002, 0.005, 0.010]:
    sinais = {}
    for t in ranking:
        c = close[t].dropna()
        if c.empty:
            sinais[t] = pd.Series(dtype=float); continue
        prob = walk_forward_ml(c, vol[t], hurdle=hurdle)['probs']['logistica_C0.1'].dropna()
        sinais[t] = hysteresis_signal(prob)
    datas = close.loc[f'{ano}-04-15':f'{ano+1}-04-15'].index
    caixa, posicoes, anterior, valores, expos, ops = 1.0, {}, 1.0, [], [], set()
    for data in datas:
        precos = close.loc[data]
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        for t in list(posicoes):
            if sinais[t].get(data, 0) <= 0 and not np.isnan(precos[t]):
                caixa += posicoes.pop(t) * precos[t] * 0.999; ops.add(data)
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        for t in ranking:
            alvo = 0.10 * patrimonio
            if t not in posicoes and sinais[t].get(data, 0) > 0 \
                    and not np.isnan(precos[t]) and caixa >= alvo:
                caixa -= alvo; posicoes[t] = alvo * 0.999 / precos[t]; ops.add(data)
        caixa *= (1 + CAIXA)
        patrimonio = caixa + sum(q*precos[t] for t, q in posicoes.items() if not np.isnan(precos[t]))
        valores.append(patrimonio/anterior - 1); anterior = patrimonio
        expos.append(1 - caixa/patrimonio)
    serie = pd.Series(valores, index=datas)
    print(ano, hurdle, 'retorno_%', round(100*((1+serie).prod()-1),1),
          'dias_ativos', len(ops), 'exposicao_%', round(100*np.mean(expos)))
