"""Logistica com entrada mais exigente: raridade versus certeza.

Pergunta de Rafael em 23/12/2026: ajustando a regra de entrada da
logistica, da para melhorar o retorno considerando so o tempo
dentro, mesmo que a estrategia fique rara, mais "certeira"?

Base: trades_tecnicos_tempo_dentro.py (70 empresas, abr/2020-
abr/2026, histerese 0,55/0,45, 1.106 trades, 58,1% de sucesso,
12,38%/ano por dia dentro, exposicao de 41%).

Variantes declaradas antes de rodar:
- limiar de entrada 0,60, 0,65, 0,70, 0,75 e 0,80, saida fixa
  em 0,45 (histerese mais larga);
- entrada 0,55 com filtro no dia do sinal: volume_ratio20 > 1,
  volume_ratio20 > 1,5, histograma do MACD positivo;
- combinacoes: entrada 0,65 + volume > 1, entrada 0,65 +
  volume > 1,5, entrada 0,70 + volume > 1.
O filtro vale so no dia em que a posicao abriria; se nao passar,
continua fora e tenta de novo no dia seguinte (probabilidade e
filtro precisam valer juntos no mesmo dia). Saida sempre prob <
0,45. Sinal deslocado 1 pregao, custo de 10 bps por ponta, como
na base.

Risco de mineracao: sao 12 variantes varridas sobre o mesmo
periodo; a melhor delas no periodo cheio esta enviesada para
cima. Por isso a validacao em duas metades: escolhe-se a melhor
variante (por retorno/dia dentro) na primeira metade
(abr/2020-abr/2023) e le-se o resultado dela na segunda metade
(abr/2023-abr/2026), que nao participou da escolha. Trade entra
na metade da data de entrada.
"""
import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import ml_classifier
from ml_classifier import build_features, walk_forward_ml

ml_classifier.make_models = lambda: {'logistica_C0.1': make_pipeline(
    StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}

INICIO, MEIO, FIM = '2020-04-15', '2023-04-15', '2026-04-15'
CUSTO = 0.001
SAIDA = 0.45

corte = pd.read_csv(
    '/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo],
                    start='2015-01-01', end='2026-04-16',
                    auto_adjust=True, progress=False, threads=True)
close = bruto['Close'].rename(columns=lambda c: c.replace('.SA', ''))
vol = bruto['Volume'].rename(columns=lambda c: c.replace('.SA', ''))


def sinal_com_filtro(prob: pd.Series, enter: float,
                     filtro: pd.Series | None) -> pd.Series:
    """Histerese: entra se prob >= enter e filtro vale no dia."""
    pos, holding = [], False
    f = (filtro.reindex(prob.index).fillna(False)
         if filtro is not None else pd.Series(True, index=prob.index))
    for p, ok in zip(prob, f):
        if not holding and p >= enter and ok:
            holding = True
        elif holding and p < SAIDA:
            holding = False
        pos.append(1.0 if holding else 0.0)
    return pd.Series(pos, index=prob.index)


# Variantes: nome -> (limiar de entrada, tipo de filtro)
VARIANTES = {
    'base_0.55': (0.55, None),
    'entrada_0.60': (0.60, None),
    'entrada_0.65': (0.65, None),
    'entrada_0.70': (0.70, None),
    'entrada_0.75': (0.75, None),
    'entrada_0.80': (0.80, None),
    'base_vol>1': (0.55, 'vol1'),
    'base_vol>1.5': (0.55, 'vol15'),
    'base_macd>0': (0.55, 'macd'),
    'entrada_0.65_vol>1': (0.65, 'vol1'),
    'entrada_0.65_vol>1.5': (0.65, 'vol15'),
    'entrada_0.70_vol>1': (0.70, 'vol1'),
}

trades = {nome: [] for nome in VARIANTES}
exposicao = {nome: [0, 0] for nome in VARIANTES}  # dentro, total

for t in universo:
    c = close[t].dropna()
    if len(c) < 500:
        continue
    prob = walk_forward_ml(c, vol[t])['probs']['logistica_C0.1'].dropna()
    feats = build_features(c, vol[t])
    filtros = {
        None: None,
        'vol1': feats['volume_ratio20'] > 1,
        'vol15': feats['volume_ratio20'] > 1.5,
        'macd': feats['macd_hist_norm'] > 0,
    }
    ret = c.pct_change()
    for nome, (enter, tipo) in VARIANTES.items():
        s = sinal_com_filtro(prob, enter, filtros[tipo])
        s = s.reindex(c.index).fillna(0).shift(1).fillna(0)
        janela = s.loc[INICIO:FIM]
        exposicao[nome][0] += int((janela > 0).sum())
        exposicao[nome][1] += len(janela)
        bloco = (janela != janela.shift()).cumsum()
        for _, idx in janela.groupby(bloco).groups.items():
            if janela.loc[idx].iloc[0] <= 0:
                continue
            r = ret.reindex(idx).dropna()
            if r.empty:
                continue
            trades[nome].append({
                'entrada': idx[0],
                'retorno': float((1 + r).prod()) * (1 - CUSTO) ** 2 - 1,
                'dias': len(r),
            })
    print(t, 'ok', flush=True)


def resumo(df: pd.DataFrame) -> dict:
    """Metricas so no tempo dentro, como na base."""
    if df.empty:
        return {'n_trades': 0}
    log_total = np.log1p(df['retorno']).sum()
    return {
        'n_trades': len(df),
        'pct_sucesso': 100 * (df['retorno'] > 0).mean(),
        'ret_por_dia_dentro_anualizado_%':
            100 * (np.exp(log_total / df['dias'].sum() * 252) - 1),
        'ret_medio_geom_trade_%':
            100 * (np.exp(log_total / len(df)) - 1),
        'duracao_media_pregoes': df['dias'].mean(),
        'dias_dentro_total': int(df['dias'].sum()),
    }


linhas = []
for nome in VARIANTES:
    df = pd.DataFrame(trades[nome])
    dentro, total = exposicao[nome]
    linha = {'variante': nome, 'exposicao_%': 100 * dentro / total}
    linha.update({f'{k}': v for k, v in resumo(df).items()})
    metade1 = df[df['entrada'] < MEIO]
    metade2 = df[df['entrada'] >= MEIO]
    for rotulo, parte in [('m1', metade1), ('m2', metade2)]:
        for k, v in resumo(parte).items():
            linha[f'{k}_{rotulo}'] = v
    linhas.append(linha)

resultado = pd.DataFrame(linhas)
resultado.to_csv('logistica_entrada_certeira.csv', index=False)
pd.set_option('display.width', 250)
print(resultado[['variante', 'n_trades', 'pct_sucesso',
                 'ret_por_dia_dentro_anualizado_%',
                 'ret_medio_geom_trade_%', 'duracao_media_pregoes',
                 'exposicao_%']].round(2).to_string(index=False))
print()
print('Validacao em duas metades (escolha na m1, leitura na m2):')
print(resultado[['variante', 'n_trades_m1',
                 'ret_por_dia_dentro_anualizado_%_m1', 'pct_sucesso_m1',
                 'n_trades_m2', 'ret_por_dia_dentro_anualizado_%_m2',
                 'pct_sucesso_m2']].round(2).to_string(index=False))
melhor_m1 = resultado.loc[
    resultado['ret_por_dia_dentro_anualizado_%_m1'].idxmax(), 'variante']
print('melhor na primeira metade:', melhor_m1)
