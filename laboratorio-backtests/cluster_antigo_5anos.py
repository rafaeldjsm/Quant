"""Pré-registro (18/12/2026, antes de rodar): hipótese gerada no
teste 2021-2025 de que perseguir o cluster vencedor sofre
reversão. Teste em dado não usado para gerar a hipótese: cortes
de abril de 2013 a 2019, com DFPs da CVM desde 2012 e preços
desde 2010. Regras fixadas:
- clusterizar no corte t (k por silhueta, features padronizadas);
- medir desempenho dos clusters em 12 meses;
- em t+1, comprar top 10 mais similares ao centroide PERDEDOR
  (hipótese) e, como controle, ao VENCEDOR;
- sucesso da hipótese: excesso positivo contra o universo
  equiponderado nos mesmos anos.
Janela de 5 anos (pergunta registrada): medir o cluster vencedor
em 5 anos e segurar as similares por 5 anos, carteiras
sobrepostas, retorno anualizado. Viés de sobrevivência maior
nos anos antigos: universo é a lista atual de tickers.
"""

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import RobustScaler

import magic_backtest_cvm as magic

FEATURES = ["log_receita", "log_patrimonio", "mrg_ebit", "roe",
            "roc", "div_liq_ebit"]
CUSTO = 0.0025


def matriz(corte: pd.DataFrame) -> np.ndarray:
    X = corte[FEATURES].replace([np.inf, -np.inf], np.nan)
    X = X.fillna(X.median()).clip(X.quantile(0.01), X.quantile(0.99),
                                  axis=1)
    return RobustScaler().fit_transform(X)


def clusterizar(corte: pd.DataFrame):
    Xs = matriz(corte)
    melhor = (-1.0, None, None)
    for k in range(2, 9):
        modelo = KMeans(n_clusters=k, n_init=10, random_state=42)
        rotulos = modelo.fit_predict(Xs)
        score = silhouette_score(Xs, rotulos)
        if score > melhor[0]:
            melhor = (score, rotulos, modelo.cluster_centers_)
    return melhor[1], melhor[2]


if __name__ == "__main__":
    mapa = magic.mapa_tickers()
    simbolos = [f"{t}.SA" for t in sorted(mapa["stock"].unique())]
    bruto = yf.download(simbolos + ["BOVA11.SA"], start="2010-01-01",
                        auto_adjust=False, progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    ajustado = bruto["Adj Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))

    def retorno_entre(ticker: str, inicio: pd.Timestamp,
                      fim: pd.Timestamp) -> float:
        serie = ajustado[ticker].loc[inicio:fim].dropna()
        if len(serie) < 20:
            return np.nan
        return serie.iloc[-1] / serie.iloc[0] - 1

    cortes = {}
    for ano in range(2013, 2026):
        dfp = magic.extrair_dfp(ano - 1)
        universo = magic.montar_universo(
            pd.Timestamp(f"{ano}-04-15"), dfp, mapa, fechamento, volume)
        if universo.empty:
            continue
        universo["ano"] = ano
        universo["log_receita"] = np.log(universo["receita"].clip(lower=1))
        universo["log_patrimonio"] = np.log(
            universo["patrimonio"].clip(lower=1))
        universo["div_liq_ebit"] = ((universo["divida_bruta"]
                                     - universo["caixa_total"])
                                    / universo["ebit"])
        for horizonte in (1, 5):
            universo[f"retorno_{horizonte}a"] = [
                retorno_entre(t, pd.Timestamp(f"{ano}-04-15"),
                              pd.Timestamp(f"{ano + horizonte}-04-15"))
                for t in universo["stock"]]
        cortes[ano] = universo.dropna(subset=["retorno_1a"])
        print(f"Corte {ano}: {len(cortes[ano])} empresas")

    # Teste pré-registrado, cortes antigos, janela de 1 ano.
    resultados = {"perdedor": {}, "vencedor": {}}
    universo_anos, bova_anos = {}, {}
    for ano in range(2013, 2019):
        corte, proximo = cortes[ano], cortes[ano + 1]
        rotulos, centroides = clusterizar(corte)
        desempenho = (corte.assign(cluster=rotulos)
                      .groupby("cluster")["retorno_1a"].mean())
        for nome, cluster in [("perdedor", desempenho.idxmin()),
                              ("vencedor", desempenho.idxmax())]:
            distancias = np.linalg.norm(
                matriz(proximo) - centroides[cluster], axis=1)
            escolhidas = proximo.assign(d=distancias).nsmallest(10, "d")
            resultados[nome][ano + 1] = escolhidas["retorno_1a"].mean()
        universo_anos[ano + 1] = proximo["retorno_1a"].mean()
        bova_anos[ano + 1] = retorno_entre(
            "BOVA11", pd.Timestamp(f"{ano + 1}-04-15"),
            pd.Timestamp(f"{ano + 2}-04-15"))
        print(f"{ano}: vencedor {desempenho.max():.1%}, "
              f"perdedor {desempenho.min():.1%}")
    for nome, serie in list(resultados.items()) + [
            ("universo", universo_anos), ("bova11", bova_anos)]:
        retornos = pd.Series(serie).sort_index()
        cagr = (1 + retornos).prod() ** (1 / len(retornos)) - 1
        print(f"{nome}: CAGR {cagr:.1%} anos {list(retornos.index)}")

    # Janela de 5 anos: cluster vencedor em 5a, similares por 5a.
    print("\nJanela de 5 anos (carteiras sobrepostas):")
    for nome in ("vencedor", "perdedor"):
        anualizados, universo_5a = [], []
        for ano in range(2013, 2021):
            corte = cortes[ano].dropna(subset=["retorno_5a"])
            proximo = cortes[ano + 1].dropna(subset=["retorno_5a"])
            rotulos, centroides = clusterizar(corte)
            desempenho = (corte.assign(cluster=rotulos)
                          .groupby("cluster")["retorno_5a"].mean())
            cluster = (desempenho.idxmax() if nome == "vencedor"
                       else desempenho.idxmin())
            distancias = np.linalg.norm(
                matriz(proximo) - centroides[cluster], axis=1)
            escolhidas = proximo.assign(d=distancias).nsmallest(10, "d")
            anualizados.append(
                (1 + escolhidas["retorno_5a"].mean()) ** 0.2 - 1)
            universo_5a.append((1 + proximo["retorno_5a"].mean()) ** 0.2 - 1)
        print(f"{nome}: retorno anualizado médio das carteiras de 5a "
              f"{np.mean(anualizados):.1%} vs universo "
              f"{np.mean(universo_5a):.1%}")
