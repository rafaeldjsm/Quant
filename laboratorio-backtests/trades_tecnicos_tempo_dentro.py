"""Trades tecnicos: resultado so no tempo dentro da operacao.

Pergunta de Rafael em 23/12/2026: computando so os trades tecnicos,
considerando so o tempo dentro das operacoes, qual metodo tem o
melhor resultado absoluto e qual o percentual de trades com sucesso?

Universo padronizado: as 70 empresas do corte 2026 (mesma varredura
de varredura_todos.py/varredura_logistica.py), abr/2020-abr/2026.
Trade = episodio continuo com sinal ligado em um papel. Sinal
conhecido no fechamento e deslocado 1 pregao, como nas varreduras.
Retorno do trade = produto dos retornos diarios dentro do episodio,
menos custo de 10 bps na entrada e 10 bps na saida.

Metricas por metodo: n trades, % de trades positivos, retorno
acumulado composto de todos os trades (sequencial, sem caixa fora;
favorece metodo com muitos trades e ignora sobreposicao entre
papeis), retorno geometrico medio por trade, retorno por dia dentro
anualizado (252 pregoes; criterio de ordenacao, pois normaliza o
tempo dentro), duracao media/mediana e exposicao media (fracao dos
dias-papel com sinal ligado).
"""
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import ml_classifier
from estrategia_mes_a_mes_v2 import sinal_sobreposto
from ml_classifier import hysteresis_signal, walk_forward_ml

ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}

INICIO, FIM = '2020-04-15', '2026-04-15'
CUSTO = 0.001

corte = pd.read_csv(
    '/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo] + ['BOVA11.SA'],
                    start='2015-01-01', end='2026-04-16',
                    auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))
ohlc = {campo: bruto[campo].rename(columns=lambda c: c.replace('.SA', ''))
        for campo in ['Open', 'High', 'Low', 'Close']}


def sinal(metodo: str, t: str) -> pd.Series | None:
    """Serie diaria 0/1 do metodo no papel, ja deslocada 1 pregao."""
    c = close[t].dropna()
    if len(c) < 500:
        return None
    if metodo == 'ema_9_21':
        s = (c.ewm(span=9, adjust=False).mean()
             > c.ewm(span=21, adjust=False).mean()).astype(float)
    elif metodo == 'cruzamento_inclinacao':
        r = c.ewm(span=9, adjust=False).mean()
        s = ((r > c.ewm(span=50, adjust=False).mean())
             & (r > r.shift(5))).astype(float)
    elif metodo == 'tendencia_20_100':
        s = (c.rolling(20).mean() > c.rolling(100).mean()).astype(float)
    elif metodo == 'reversao_z20':
        z = (c - c.rolling(20).mean()) / c.rolling(20).std()
        s = (z < -1).astype(float)
    elif metodo == 'aceleracao':
        # sinal_sobreposto ja vem deslocado 1 pregao; versao binaria
        return sinal_sobreposto(c, fracionario=False).astype(float)
    elif metodo == 'fibonacci_382':
        topo, fundo = c.rolling(60).max(), c.rolling(60).min()
        linha = topo - 0.382 * (topo - fundo)
        s = ((c > linha)
             & (c > c.ewm(span=50, adjust=False).mean())).astype(float)
    elif metodo == 'logistica':
        prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
        s = hysteresis_signal(prob).astype(float)
        s = s.reindex(c.index).fillna(0)
    elif metodo == 'cauda_canguru_10d':
        # Proxy de cauda_canguru.py aplicado ao universo: sinal da
        # cauda, posicao por 10 pregoes, sem stop (declarado).
        o = pd.DataFrame({k: v[t] for k, v in ohlc.items()}).dropna()
        amp = o['High'] - o['Low']
        pavio = o[['Open', 'Close']].min(axis=1) - o['Low']
        cauda = ((amp >= 2 * amp.rolling(20).median())
                 & (pavio >= 0.5 * amp)
                 & (o['Close'] >= o['Low'] + 2 / 3 * amp))
        s = cauda.rolling(10).max().astype(float).reindex(c.index).fillna(0)
    else:
        raise ValueError(metodo)
    return s.shift(1).fillna(0)


def trades_do_papel(s: pd.Series, c: pd.Series) -> list[dict]:
    """Episodios continuos de sinal ligado dentro da janela."""
    janela = s.loc[INICIO:FIM]
    ret = c.pct_change().reindex(janela.index)
    trades, bloco = [], (janela != janela.shift()).cumsum()
    for _, idx in janela.groupby(bloco).groups.items():
        if janela.loc[idx].iloc[0] <= 0:
            continue
        r = ret.loc[idx].dropna()
        if r.empty:
            continue
        bruto_ret = float((1 + r).prod())
        trades.append({'retorno': bruto_ret * (1 - CUSTO) ** 2 - 1,
                       'dias': len(r)})
    return trades


linhas = []
for metodo in ['ema_9_21', 'cruzamento_inclinacao', 'tendencia_20_100',
               'reversao_z20', 'aceleracao', 'fibonacci_382',
               'cauda_canguru_10d', 'logistica']:
    todos, dias_papel, dias_dentro = [], 0, 0
    for t in universo:
        s = sinal(metodo, t)
        if s is None:
            continue
        janela = s.loc[INICIO:FIM]
        dias_papel += len(janela)
        dias_dentro += int((janela > 0).sum())
        todos += trades_do_papel(s, close[t].dropna())
    df = pd.DataFrame(todos)
    log_total = np.log1p(df['retorno']).sum()
    linhas.append({
        'metodo': metodo,
        'n_trades': len(df),
        'pct_sucesso': 100 * (df['retorno'] > 0).mean(),
        'acumulado_so_dentro_%': 100 * (np.exp(log_total) - 1),
        'ret_medio_geom_trade_%': 100 * (np.exp(log_total / len(df)) - 1),
        'ret_por_dia_dentro_anualizado_%':
            100 * (np.exp(log_total / df['dias'].sum() * 252) - 1),
        'duracao_media_pregoes': df['dias'].mean(),
        'duracao_mediana_pregoes': df['dias'].median(),
        'exposicao_%_dias_papel': 100 * dias_dentro / dias_papel,
        'dias_dentro_total': int(df['dias'].sum()),
    })
    print(linhas[-1], flush=True)

# Referencia: buy & hold do universo equiponderado diario, janela igual
ret_univ = close[universo].pct_change().loc[INICIO:FIM].mean(axis=1).dropna()
print('universo B&H acumulado %:',
      100 * ((1 + ret_univ).prod() - 1),
      'anualizado %:', 100 * ((1 + ret_univ).prod() ** (252 / len(ret_univ)) - 1))

resultado = pd.DataFrame(linhas).sort_values(
    'ret_por_dia_dentro_anualizado_%', ascending=False)
resultado.to_csv('trades_tecnicos_tempo_dentro.csv', index=False)
print(resultado.to_string(index=False))
