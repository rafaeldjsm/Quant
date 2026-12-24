"""Versão melhorada da ideia do empresas_b3.ipynb (jul/2023).

O notebook original era EDA do Fundamentus: outliers por IQR,
Chauvenet e Mahalanobis, ANOVA/MANOVA por setor, correlações,
VIF, PCA e clusters hierárquico/k-means. A ideia de estratégia
latente: empresas semelhantes formam grupos, e dentro do grupo
faz sentido comparar preço. Aqui ela vira teste:

- Base CVM point-in-time corrigida, não snapshot do Fundamentus.
- Features fundamentalistas padronizadas de forma robusta e
  winsorizadas, sem zeros falsos de '-' e sem classes duplicadas.
- K-means com k escolhido por silhueta em cada corte, ajustado
  só com dados do corte.
- Estratégia: maior earnings yield dentro do próprio cluster
  (percentil intra-cluster), top 10/20, custo de 25 bps.
- Comparação: earnings yield puro, universo e BOVA11, excesso
  e Spearman, com e sem a carteira de 2020.

Correções em relação ao original: PCA/cluster sempre sobre dados
padronizados, silhueta sobre a mesma matriz agrupada, nenhuma
variável indefinida de sessão anterior, outliers tratados por
winsorização declarada em vez de exclusão em massa.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import RobustScaler

import valor_intrinseco_backtest as valor

FEATURES = ["log_receita", "log_patrimonio", "mrg_ebit", "roe",
            "roc", "div_liq_ebit", "cresc_lucro_exp"]


def percentil_no_cluster(corte: pd.DataFrame) -> pd.Series:
    """Percentil do earnings yield dentro do cluster da empresa."""
    X = corte[FEATURES].replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median()).clip(X.quantile(0.01), X.quantile(0.99),
                                  axis=1)
    Xs = RobustScaler().fit_transform(X)
    melhor_k, melhor_score, rotulos = 2, -1.0, None
    for k in range(2, 9):
        modelo = KMeans(n_clusters=k, n_init=10, random_state=42)
        candidatos = modelo.fit_predict(Xs)
        score = silhouette_score(Xs, candidatos)
        if score > melhor_score:
            melhor_k, melhor_score, rotulos = k, score, candidatos
    corte = corte.assign(cluster=rotulos)
    print(f"  k={melhor_k} silhueta={melhor_score:.3f}")
    return corte.groupby("cluster")["earnings_yield"].rank(pct=True)


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    teste = painel[painel.ano.between(2020, 2025)].dropna(
        subset=["retorno_12m", "retorno_bova11"]).copy()
    teste["desconto_cluster"] = np.nan
    for ano, corte in teste.groupby("ano"):
        print(f"Corte {ano}: {len(corte)} empresas")
        teste.loc[corte.index, "desconto_cluster"] = \
            percentil_no_cluster(corte)
    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_universo = valor.metricas(universo, bova)["cagr"]
    cagr_bova = valor.metricas(bova, bova)["cagr"]
    linhas = []
    for nome, coluna in [("earnings_yield_no_cluster", "desconto_cluster"),
                         ("earnings_yield_puro", "earnings_yield")]:
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, _ = valor.retorno_carteira(teste, coluna, n)
            m = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            linhas.append({
                "estrategia": nome, "top_n": n,
                "spearman": round(rho, 3),
                "cagr_%": round(m["cagr"] * 100, 1),
                "cagr_sem_2020_%": round(
                    ((1 + sem_2020).prod() ** 0.2 - 1) * 100, 1),
                "excesso_universo_pp": round(
                    (m["cagr"] - cagr_universo) * 100, 1),
                "excesso_bova11_pp": round((m["cagr"] - cagr_bova) * 100, 1),
            })
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("empresas_b3_resultado.csv", index=False)
    print(resultado.to_string(index=False))
