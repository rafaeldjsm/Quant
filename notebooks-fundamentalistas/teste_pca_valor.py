"""PCA antes dos modelos de valor: ajuda contra colinearidade?

Pergunta registrado (18/12/2026). Compara, no modelo log(EV) com as
15 variáveis completas, cada família com e sem PCA (componentes
para 90% da variância, ajustado só no treino de cada fold; setor
continua como one-hot fora do PCA). Mesma régua 2020-2025.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

import valor_intrinseco_backtest as valor


def estimador(nome: str):
    if nome == "mlp":
        return MLPRegressor(hidden_layer_sizes=(32, 16), alpha=1.0,
                            max_iter=2000, random_state=42)
    return valor.modelo(nome)


def prever(nome, usar_pca, X_tr, y_tr, X_te):
    numericas = [c for c in X_tr.columns if c != "setor"]
    passos = [SimpleImputer(strategy="median"), StandardScaler()]
    if usar_pca:
        passos.append(PCA(n_components=0.90, random_state=42))
    pre = ColumnTransformer([
        ("num", make_pipeline(*passos), numericas),
        ("setor", OneHotEncoder(handle_unknown="ignore"), ["setor"]),
    ])
    pipeline = make_pipeline(pre, estimador(nome))
    pipeline.fit(X_tr, y_tr)
    return pipeline.predict(X_te)


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    nomes = ["ols", "ridge", "random_forest", "gradient_boosting", "mlp"]
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    for nome in nomes:
        for sufixo in ("sem_pca", "com_pca"):
            teste[f"desconto_{nome}_{sufixo}"] = np.nan
    for ano in range(2020, 2026):
        treino = painel[painel["ano"] < ano]
        atual = teste["ano"] == ano
        X_tr, X_te = valor.preparar_X(treino, teste[atual], valor.FEATURES_EV)
        for nome in nomes:
            for usar_pca, sufixo in [(False, "sem_pca"), (True, "com_pca")]:
                log_ev = prever(nome, usar_pca, X_tr, treino["log_ev"], X_te)
                equity = np.exp(log_ev) - teste.loc[atual, "divida_liquida"]
                teste.loc[atual, f"desconto_{nome}_{sufixo}"] = (
                    equity / teste.loc[atual, "valor_mercado"] - 1)
    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_u = valor.metricas(universo, universo)["cagr"]
    cagr_b = valor.metricas(bova, bova)["cagr"]
    linhas = []
    for nome in nomes:
        for sufixo in ("sem_pca", "com_pca"):
            coluna = f"desconto_{nome}_{sufixo}"
            rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                                  nan_policy="omit").statistic
            retornos, _ = valor.retorno_carteira(teste, coluna, 10)
            m = valor.metricas(retornos, bova)
            sem = retornos[retornos.index > 2020]
            linhas.append({
                "modelo": nome, "pca": sufixo, "spearman": rho,
                "cagr_top10": m["cagr"],
                "cagr_sem_2020": (1 + sem).prod() ** (1 / len(sem)) - 1,
                "excesso_universo": m["cagr"] - cagr_u,
                "excesso_bova11": m["cagr"] - cagr_b,
            })
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("teste_pca_resultado.csv", index=False)
    print(resultado.round(3).to_string(index=False))
