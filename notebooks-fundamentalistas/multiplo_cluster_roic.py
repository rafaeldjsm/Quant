"""EV/EBIT estimado dentro de clusters, maior desconto de cada um.

Pedido registrado (18/12/2026): em vez de setor, clusterizar as
empresas em 10 grupos por fundamentos e comprar o maior desconto
de cada cluster. Desconto pela regressão log(EV/EBIT) ~ ROIC + ROE
dentro do cluster, ou contra a mediana do cluster.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

import valor_intrinseco_backtest as valor

FEATURES_CLUSTER = ["log_receita", "roe", "roc", "mrg_ebit",
                    "div_liq_ebit", "cresc_lucro_exp"]

if __name__ == "__main__":
    painel = pd.read_csv("dcf_previsoes.csv")
    painel["ev_ebit"] = painel["ev"] / painel["ebit"]
    painel = painel[(painel["ebit"] > 0) & (painel["ev_ebit"] > 0)
                    & (painel["ev_ebit"] < 100)].copy()
    linhas = []
    for metodo in ["regressao_roc_roe", "mediana_cluster", "regressao_roc"]:
        partes = []
        for _, grupo in painel.groupby("ano"):
            X = grupo[FEATURES_CLUSTER].fillna(
                grupo[FEATURES_CLUSTER].median()).clip(-2, 5)
            grupo = grupo.copy()
            grupo["cluster"] = KMeans(
                10, n_init=20, random_state=42).fit_predict(
                StandardScaler().fit_transform(X))
            for _, cluster in grupo.groupby("cluster"):
                cluster = cluster.copy()
                if metodo == "mediana_cluster":
                    cluster["desconto"] = (cluster["ev_ebit"].median()
                                           / cluster["ev_ebit"] - 1)
                else:
                    feats = (["roc", "roe"] if metodo == "regressao_roc_roe"
                             else ["roc"])
                    Xc = np.column_stack(
                        [np.ones(len(cluster))]
                        + [cluster[f].fillna(cluster[f].median()).clip(-1, 2)
                           for f in feats])
                    beta, *_ = np.linalg.lstsq(
                        Xc, np.log(cluster["ev_ebit"]), rcond=None)
                    cluster["desconto"] = (np.exp(Xc @ beta)
                                           / cluster["ev_ebit"].to_numpy()
                                           - 1)
                partes.append(cluster)
        dados = pd.concat(partes)
        escolhidas = dados.loc[dados.groupby(
            ["ano", "cluster"])["desconto"].idxmax()]
        retornos = (1 + escolhidas.groupby("ano")["retorno_12m"].mean()
                    ) * 0.9975 - 1
        bova = dados.groupby("ano")["retorno_bova11"].first()
        m = valor.metricas(retornos, bova)
        sem = retornos.loc[2021:]
        linhas.append({
            "metodo": metodo, "cagr_%": 100 * m["cagr"],
            "cagr_sem2020_%": 100 * ((1 + sem).prod() ** (1 / len(sem)) - 1),
            "excesso_bova_pp": 100 * (m["cagr"] - valor.metricas(
                bova, bova)["cagr"]),
            "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"]})
        print(linhas[-1])
        print(escolhidas.groupby("ano")["stock"].apply(list).to_dict())
    pd.DataFrame(linhas).to_csv("multiplo_cluster_roic.csv", index=False)
