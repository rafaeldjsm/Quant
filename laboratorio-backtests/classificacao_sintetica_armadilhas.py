#!/usr/bin/env python3
"""
Armadilhas de metodologia de classificação, com dados 100% sintéticos.

Quatro cenários controlados, onde conhecemos a verdade:
1. Ruído puro + seleção de features olhando a amostra inteira:
   o AUC "fora da amostra" parece real, mas é vazamento de seleção.
2. Sinal fraco verdadeiro + muitas features de ruído:
   split aleatório superestima; walk-forward temporal é honesto.
3. Feature com vazamento (contém informação do rótulo):
   AUC quase perfeito no teste, inútil em produção.
4. Ajuste do limiar de decisão no próprio conjunto de teste:
   a acurácia reportada é otimista por construção.

Nenhum dado real é usado. O objetivo é calibrar o olhar metodológico
para qualquer problema de classificação sequencial.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

RNG = np.random.default_rng(42)


def modelo() -> object:
    return make_pipeline(StandardScaler(),
                         LogisticRegression(C=0.1, max_iter=1000))


def cenario_ruido_selecao(n=1000, p=200, k=10) -> dict:
    """y é moeda justa; X é ruído. Selecionar features com y inteiro vaza."""
    X = RNG.normal(size=(n, p))
    y = RNG.integers(0, 2, n)
    # jeito errado: escolhe as k features mais correlacionadas usando tudo
    correlacoes = np.abs([np.corrcoef(X[:, j], y)[0, 1] for j in range(p)])
    escolhidas = np.argsort(correlacoes)[-k:]
    X_tr, X_te, y_tr, y_te = train_test_split(
        X[:, escolhidas], y, test_size=0.3, random_state=1)
    m = modelo().fit(X_tr, y_tr)
    auc_vazado = roc_auc_score(y_te, m.predict_proba(X_te)[:, 1])
    # jeito certo: seleção só dentro do treino
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=1)
    correlacoes = np.abs([np.corrcoef(X_tr[:, j], y_tr)[0, 1] for j in range(p)])
    escolhidas = np.argsort(correlacoes)[-k:]
    m = modelo().fit(X_tr[:, escolhidas], y_tr)
    auc_honesto = roc_auc_score(y_te, m.predict_proba(X_te[:, escolhidas])[:, 1])
    return {"auc_selecao_vazada": auc_vazado, "auc_selecao_honesta": auc_honesto}


def cenario_sinal_fraco_temporal(n=3000, p_ruido=97) -> dict:
    """3 features com sinal fraco que enfraquece no tempo + ruído."""
    sinal = RNG.normal(size=(n, 3))
    ruido = RNG.normal(size=(n, p_ruido))
    X = np.hstack([sinal, ruido])
    # coeficiente do sinal cai de 0,8 para 0,1 ao longo da série (drift)
    coef = np.linspace(0.8, 0.1, n)
    logit = coef * sinal.sum(axis=1) / np.sqrt(3)
    prob = 1 / (1 + np.exp(-logit))
    y = (RNG.random(n) < prob).astype(int)
    # split aleatório mistura passado e futuro
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=1)
    m = modelo().fit(X_tr, y_tr)
    auc_aleatorio = roc_auc_score(y_te, m.predict_proba(X_te)[:, 1])
    # walk-forward: treina no passado, testa no bloco seguinte
    aucs = []
    for corte in range(1500, n - 500, 500):
        m = modelo().fit(X[:corte], y[:corte])
        aucs.append(roc_auc_score(y[corte:corte + 500],
                                  m.predict_proba(X[corte:corte + 500])[:, 1]))
    return {"auc_split_aleatorio": auc_aleatorio,
            "auc_walk_forward_medio": float(np.mean(aucs)),
            "auc_walk_forward_blocos": [round(a, 3) for a in aucs]}


def cenario_vazamento(n=2000) -> dict:
    """Uma feature é o rótulo disfarçado: perfeita no teste, ausente depois."""
    X = RNG.normal(size=(n, 5))
    y = (X[:, 0] + RNG.normal(size=n) > 0).astype(int)
    vazada = y + RNG.normal(scale=0.3, size=n)
    X_com = np.hstack([X, vazada.reshape(-1, 1)])
    X_tr, X_te, y_tr, y_te = train_test_split(X_com, y, test_size=0.3, random_state=1)
    m = modelo().fit(X_tr, y_tr)
    auc_com = roc_auc_score(y_te, m.predict_proba(X_te)[:, 1])
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=1)
    m = modelo().fit(X_tr, y_tr)
    auc_sem = roc_auc_score(y_te, m.predict_proba(X_te)[:, 1])
    return {"auc_com_vazamento": auc_com, "auc_sem_vazamento": auc_sem}


def cenario_limiar_no_teste(n=2000) -> dict:
    """Escolher o limiar que maximiza a acurácia do teste infla o reporte."""
    X = RNG.normal(size=(n, 3))
    y = (X.sum(axis=1) + RNG.normal(scale=2.0, size=n) > 0).astype(int)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, random_state=1)
    m = modelo().fit(X_tr, y_tr)
    prob_te = m.predict_proba(X_te)[:, 1]
    limiares = np.linspace(0.2, 0.8, 61)
    acuracias = [accuracy_score(y_te, prob_te >= t) for t in limiares]
    return {"acuracia_limiar_0_5": accuracy_score(y_te, prob_te >= 0.5),
            "acuracia_limiar_otimo_no_teste": max(acuracias)}


if __name__ == "__main__":
    print("1. Ruído puro, seleção de features (verdade: AUC = 0,50)")
    for k, v in cenario_ruido_selecao().items():
        print(f"   {k}: {v:.3f}")
    print("2. Sinal fraco com drift temporal")
    for k, v in cenario_sinal_fraco_temporal().items():
        print(f"   {k}: {v}")
    print("3. Feature com vazamento do rótulo")
    for k, v in cenario_vazamento().items():
        print(f"   {k}: {v:.3f}")
    print("4. Limiar ajustado no teste")
    for k, v in cenario_limiar_no_teste().items():
        print(f"   {k}: {v:.3f}")
