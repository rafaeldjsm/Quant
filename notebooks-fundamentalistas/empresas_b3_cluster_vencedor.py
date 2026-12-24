"""Ideia original registrado para o empresas_b3.ipynb, testada.

Desenho descrito por ele em 18/12/2026:
1. Clusterizar as empresas num corte de tempo.
2. Verificar qual cluster teve melhor desempenho na janela
   seguinte (aqui, 12 meses até o próximo corte de abril).
3. No corte seguinte, selecionar as empresas com maior
   similaridade com o cluster vencedor do corte anterior
   (menor distância ao centroide vencedor).
4. Verificar o resultado desse grupo nos 12 meses seguintes.

É um walk-forward honesto: a escolha das empresas do corte t+1
usa só o desempenho realizado até t+1 e os fundamentos de t+1.
Primeira carteira em abril/2021, última em abril/2025, retorno
até abril/2026. Custo de 25 bps sobre giro, equiponderado,
excesso contra universo e BOVA11 nos mesmos anos.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import RobustScaler

import valor_intrinseco_backtest as valor
from empresas_b3_melhorado import FEATURES

CUSTO = 0.0025


def matriz_padronizada(corte: pd.DataFrame) -> np.ndarray:
    """Features winsorizadas e padronizadas de forma robusta."""
    X = corte[FEATURES].replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median()).clip(X.quantile(0.01), X.quantile(0.99),
                                  axis=1)
    return RobustScaler().fit_transform(X)


def clusterizar(corte: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """K-means com k por silhueta; devolve rótulos e centroides."""
    Xs = matriz_padronizada(corte)
    melhor = (-1.0, None, None)
    for k in range(2, 9):
        modelo = KMeans(n_clusters=k, n_init=10, random_state=42)
        rotulos = modelo.fit_predict(Xs)
        score = silhouette_score(Xs, rotulos)
        if score > melhor[0]:
            melhor = (score, rotulos, modelo.cluster_centers_)
    return melhor[1], melhor[2]


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    teste = painel[painel.ano.between(2020, 2025)].dropna(
        subset=["retorno_12m", "retorno_bova11"]).copy()
    anos = sorted(teste.ano.unique())
    carteiras = {10: {}, 20: {}}
    pesos_anteriores = {10: pd.Series(dtype=float),
                        20: pd.Series(dtype=float)}
    for ano_atual, ano_seguinte in zip(anos[:-1], anos[1:]):
        corte = teste[teste.ano == ano_atual]
        rotulos, centroides = clusterizar(corte)
        desempenho = (corte.assign(cluster=rotulos)
                      .groupby("cluster")["retorno_12m"].mean())
        vencedor = desempenho.idxmax()
        centroide = centroides[vencedor]
        print(f"{ano_atual}: {len(desempenho)} clusters, vencedor "
              f"{vencedor} com {desempenho.max():.1%} em 12m "
              f"(pior {desempenho.min():.1%})")
        proximo = teste[teste.ano == ano_seguinte].copy()
        distancias = np.linalg.norm(
            matriz_padronizada(proximo) - centroide, axis=1)
        proximo["distancia"] = distancias
        for n in (10, 20):
            escolhidas = proximo.nsmallest(n, "distancia")
            pesos = pd.Series(1 / n, index=escolhidas["stock"])
            giro = pesos.sub(pesos_anteriores[n], fill_value=0).abs().sum()
            bruto = escolhidas["retorno_12m"].mean()
            carteiras[n][ano_seguinte] = (1 + bruto) * (1 - CUSTO * giro) - 1
            pesos_anteriores[n] = pesos
            print(f"  top{n} similares em {ano_seguinte}: "
                  f"{', '.join(escolhidas['stock'])} -> {bruto:.1%}")
    anos_carteira = anos[1:]
    universo = teste[teste.ano.isin(anos_carteira)].groupby(
        "ano")["retorno_12m"].mean()
    bova = teste[teste.ano.isin(anos_carteira)].groupby(
        "ano")["retorno_bova11"].first()
    cagr_universo = (1 + universo).prod() ** (1 / len(universo)) - 1
    cagr_bova = (1 + bova).prod() ** (1 / len(bova)) - 1
    print(f"\nUniverso {anos_carteira}: CAGR {cagr_universo:.1%}; "
          f"BOVA11: {cagr_bova:.1%}")
    linhas = []
    for n, serie in carteiras.items():
        retornos = pd.Series(serie).sort_index()
        cagr = (1 + retornos).prod() ** (1 / len(retornos)) - 1
        linhas.append({"top_n": n, "cagr_%": round(cagr * 100, 1),
                       "excesso_universo_pp": round(
                           (cagr - cagr_universo) * 100, 1),
                       "excesso_bova11_pp": round(
                           (cagr - cagr_bova) * 100, 1)})
        print(f"Cluster vencedor top{n}: CAGR {cagr:.1%}, "
              f"excesso universo {cagr - cagr_universo:+.1%}, "
              f"BOVA11 {cagr - cagr_bova:+.1%}")
    pd.DataFrame(linhas).to_csv(
        "empresas_b3_cluster_vencedor_resultado.csv", index=False)
