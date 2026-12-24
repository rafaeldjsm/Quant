"""Transformações de potência tipo Box-Cox nos modelos de valor.

Ideia registrada em (18/12/2026), da avaliação de imóveis: testar
x^-2, x^-1, x^-1/2, log(x), x^1/2, x e x^2 em cada variável.
Como há variáveis negativas, usa potência com sinal. Modos:
linear, escolha da melhor potência por variável no treino,
todas as potências juntas e interações x1*x2. OLS e Ridge.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.preprocessing import StandardScaler

import valor_intrinseco_backtest as valor
from dcf_valor_intrinseco import adicionar_descontos_dcf

POTENCIAS = [-2, -1, -0.5, "log", 0.5, 1, 2]


def transformar(x: np.ndarray, potencia) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if potencia == "log":
        return np.sign(x) * np.log1p(np.abs(x))
    return np.sign(x) * (np.abs(x) + 0.01) ** potencia


def montar(treino, teste, features, modo, setores):
    X_treino, X_teste = [], []
    for feature in features:
        a = treino[feature].fillna(treino[feature].median()).clip(
            -5, 10).to_numpy()
        b = teste[feature].fillna(treino[feature].median()).clip(
            -5, 10).to_numpy()
        if modo == "boxcox_escolha":
            y = treino["log_ev"].to_numpy()
            melhor = max(
                POTENCIAS,
                key=lambda p: abs(np.corrcoef(transformar(a, p), y)[0, 1])
                if np.std(transformar(a, p)) > 0 else 0)
            X_treino.append(transformar(a, melhor))
            X_teste.append(transformar(b, melhor))
        elif modo == "todas_potencias":
            for potencia in POTENCIAS:
                X_treino.append(transformar(a, potencia))
                X_teste.append(transformar(b, potencia))
        else:
            X_treino.append(a)
            X_teste.append(b)
    if modo == "interacoes":
        for i in range(len(features)):
            for j in range(i + 1, len(features)):
                X_treino.append(X_treino[i] * X_treino[j])
                X_teste.append(X_teste[i] * X_teste[j])
    for setor in setores:
        X_treino.append((treino["setor"] == setor).astype(float).to_numpy())
        X_teste.append((teste["setor"] == setor).astype(float).to_numpy())
    return (np.nan_to_num(np.column_stack(X_treino), nan=0.0,
                          posinf=1e6, neginf=-1e6),
            np.nan_to_num(np.column_stack(X_teste), nan=0.0,
                          posinf=1e6, neginf=-1e6))


if __name__ == "__main__":
    historico = adicionar_descontos_dcf(valor.carregar_painel())
    teste = pd.read_csv("dcf_previsoes.csv")
    for dados in (historico, teste):
        equity = (1 + dados["desconto_dcf"]) * dados["valor_mercado"]
        dados["log_vpl_dcf"] = np.log(
            (equity + dados["divida_liquida"]).clip(lower=1))
    setores = sorted(historico["setor"].unique())
    conjuntos = {
        "eleitas5": ["roe", "div_liq_ebit", "log_liquidez",
                     "log_receita", "log_vpl_dcf"],
        "base15": valor.FEATURES_EV,
    }
    linhas = []
    for nome_conjunto, features in conjuntos.items():
        for modo in ["linear", "boxcox_escolha", "todas_potencias",
                     "interacoes"]:
            for modelo in ["ols", "ridge"]:
                previsoes = []
                for ano in range(2020, 2026):
                    treino = historico[historico["ano"] < ano]
                    corte = teste[teste["ano"] == ano].copy()
                    Xtr, Xte = montar(treino, corte, features, modo, setores)
                    escala = StandardScaler().fit(Xtr)
                    estimador = (LinearRegression() if modelo == "ols"
                                 else RidgeCV(alphas=np.logspace(-2, 4, 60)))
                    estimador.fit(escala.transform(Xtr), treino["log_ev"])
                    log_ev = estimador.predict(escala.transform(Xte))
                    corte["desconto"] = (
                        (np.exp(log_ev) - corte["divida_liquida"].to_numpy())
                        / corte["valor_mercado"].to_numpy() - 1)
                    previsoes.append(corte)
                dados = pd.concat(previsoes)
                retornos, _ = valor.retorno_carteira(dados, "desconto", 10)
                bova = dados.groupby("ano")["retorno_bova11"].first()
                m = valor.metricas(retornos, bova)
                sem = retornos.loc[2021:]
                linhas.append({
                    "conjunto": nome_conjunto, "modo": modo,
                    "modelo": modelo, "cagr_%": 100 * m["cagr"],
                    "cagr_sem2020_%": 100 * ((1 + sem).prod()
                                             ** (1 / len(sem)) - 1),
                    "excesso_bova_pp": 100 * (m["cagr"] - valor.metricas(
                        bova, bova)["cagr"])})
                print(linhas[-1])
    pd.DataFrame(linhas).to_csv("transformacoes_boxcox.csv", index=False)
