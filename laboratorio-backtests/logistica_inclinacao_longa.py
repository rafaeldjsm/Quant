"""Logística com inclinação das médias como variáveis extras."""
import sys
import numpy as np, pandas as pd, yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import ml_classifier
from ml_classifier import hysteresis_signal, walk_forward_ml

original = ml_classifier.build_features
def com_inclinacao(close, volume=None):
    feats = original(close, volume)
    for janela in [10, 20]:
        for span in [9, 21, 50]:
            ema = close.ewm(span=span, adjust=False).mean()
            feats[f'inclinacao_ema{span}_{janela}d'] = ema.pct_change(janela)
        feats[f'inclinacao_sma20_{janela}d'] = close.rolling(20).mean().pct_change(janela)
        if volume is not None:
            vol_media = volume.rolling(20).mean()
            feats[f'inclinacao_volume_{janela}d'] = vol_media.pct_change(janela).replace([float('inf'), float('-inf')], 0).clip(-2, 2)
    return feats

ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}
prev = pd.read_csv('/home/hatch/workspace/your_files/notebooks-check/valor_intrinseco_previsoes.csv')
ano = int(sys.argv[1])
lista = prev[prev.ano == ano].nlargest(10, 'desconto_ev_gradient_boosting').stock.tolist()
bruto = yf.download([f'{t}.SA' for t in lista], start='2015-01-01',
                    end='2026-04-16', auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
CAIXA = 1.10 ** (1/252) - 1
for nome, funcao in [('base', original), ('com_inclinacao', com_inclinacao)]:
    ml_classifier.build_features = funcao
    series = []
    for t in lista:
        c = close[t].dropna()
        prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
        pos = hysteresis_signal(prob).loc[f'{ano}-04-15':f'{ano+1}-04-15']
        cc = close[t].reindex(pos.index)
        serie = pos.shift(1).fillna(0)*cc.pct_change() + (1-pos.shift(1).fillna(0))*CAIXA \
            - pos.diff().abs().fillna(0)*0.001
        series.append(serie)
    total = pd.concat(series, axis=1).mean(axis=1).dropna()
    print(ano, nome, round(100*((1+total).prod()-1),1))
