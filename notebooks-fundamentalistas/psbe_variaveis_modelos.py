"""Variáveis do PSBe em modelos de regressão, árvores e rede neural.

Pergunta registrado (18/12/2026): a fórmula PSBe tem lógica própria
interessante; o que acontece se pegarmos só as variáveis dela
(patrimônio, receita, lucro, RNO e margem líquida), medirmos a
importância de cada uma e deixarmos modelos flexíveis aprenderem a
combinação, em vez da forma funcional fixa do fórum?

Desenho, na mesma régua dos demais modelos:
- Alvo: log do valor de mercado (equity), cortes de abril,
  walk-forward 2020-2025, treino só em cortes anteriores.
- Features cruas do PSBe, transformadas: log patrimônio,
  log receita, asinh do lucro, RNO/receita e margem líquida.
- Variante "+ termo PSBe": acrescenta o multiplicador exponencial
  |ML|^(-7,65|ML|) e o log do valor PSBe sem RNO, para ver se a
  forma funcional do fórum carrega informação além das variáveis.
- Modelos: OLS, Ridge, Random Forest, Gradient Boosting e MLP
  (rede neural do scikit-learn, média de 5 sementes). Com ~340
  observações de treino e 5-7 features, deep learning maior que
  isso é overfitting com nome bonito; a MLP pequena é o teste
  honesto da família.
- Importância: eleição por sistema de votos (12 eleitores) sobre
  log do valor de mercado residualizado por ano, e importância por
  permutação fora da amostra (queda de R² no ano de teste, média
  dos 6 folds) no Random Forest e na MLP.
- Carteiras top 10/20 por desconto, custo de 25 bps, excesso e
  alfa/beta contra universo equiponderado e BOVA11.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import psbe_valor_intrinseco as psbe
import selecao_variaveis as selecao
import valor_intrinseco_backtest as valor

FEATURES_CRUAS = ["log_patrimonio", "log_receita", "asinh_lucro",
                  "rno_receita", "margem_liquida"]
FEATURES_TERMO = FEATURES_CRUAS + ["multiplicador_psbe", "log_psbe"]


def preparar(painel: pd.DataFrame) -> pd.DataFrame:
    """Features do PSBe a partir das colunas do painel CVM."""
    saida = painel.copy()
    rno = saida["lucro"] / (1 - psbe.ETR) - saida["ebit"]
    saida["log_patrimonio"] = np.log(saida["patrimonio"].clip(lower=1))
    saida["log_receita"] = np.log(saida["receita"].clip(lower=1))
    escala = saida["lucro"].abs().median()
    saida["asinh_lucro"] = np.arcsinh(saida["lucro"] / escala)
    saida["rno_receita"] = rno / saida["receita"]
    saida["margem_liquida"] = saida["lucro"] / saida["receita"]
    saida["multiplicador_psbe"] = [psbe.multiplicador(m)
                                   for m in saida["margem_liquida"]]
    valores = np.array([psbe.valor_psbe(pl, rl, ll, 0.0, 7.65)
                        for pl, rl, ll in zip(saida["patrimonio"],
                                              saida["receita"],
                                              saida["lucro"])])
    saida["log_psbe"] = np.log(np.clip(valores, 1, None))
    saida["log_valor_mercado"] = np.log(saida["valor_mercado"])
    return saida


def modelos() -> dict:
    """Modelos com hiperparâmetros fixados a priori."""
    return {
        "ols": make_pipeline(StandardScaler(), LinearRegression()),
        "ridge": make_pipeline(StandardScaler(),
                               RidgeCV(alphas=np.logspace(-2, 3, 30))),
        "random_forest": RandomForestRegressor(
            n_estimators=500, min_samples_leaf=5, n_jobs=-1,
            random_state=42),
        "gradient_boosting": HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=10, random_state=42),
        "mlp": make_pipeline(StandardScaler(), MLPRegressor(
            hidden_layer_sizes=(32, 16), alpha=1.0, max_iter=2000,
            random_state=42)),
    }


def walk_forward(painel: pd.DataFrame, features: list[str]):
    """Previsões fora da amostra e importância por permutação."""
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    for nome in modelos():
        teste[f"desconto_{nome}"] = np.nan
    importancias = {nome: [] for nome in ("random_forest", "mlp")}
    for ano in range(2020, 2026):
        treino = painel[painel["ano"] < ano]
        atual = teste["ano"] == ano
        X_tr, X_te = treino[features].copy(), teste.loc[atual, features].copy()
        for coluna in features:  # winsoriza e imputa só com o treino
            inferior, superior = X_tr[coluna].quantile([0.01, 0.99])
            mediana = X_tr[coluna].median()
            X_tr[coluna] = X_tr[coluna].clip(inferior, superior).fillna(mediana)
            X_te[coluna] = X_te[coluna].clip(inferior, superior).fillna(mediana)
        y_tr = treino["log_valor_mercado"]
        for nome, modelo in modelos().items():
            if nome == "mlp":  # média de sementes: MLP é instável
                previsoes = []
                for semente in range(5):
                    rede = make_pipeline(StandardScaler(), MLPRegressor(
                        hidden_layer_sizes=(32, 16), alpha=1.0,
                        max_iter=2000, random_state=semente))
                    rede.fit(X_tr, y_tr)
                    previsoes.append(rede.predict(X_te))
                previsto = np.mean(previsoes, axis=0)
                modelo = rede
            else:
                modelo.fit(X_tr, y_tr)
                previsto = modelo.predict(X_te)
            teste.loc[atual, f"desconto_{nome}"] = (
                np.exp(previsto) / teste.loc[atual, "valor_mercado"] - 1)
            if nome in importancias:
                imp = permutation_importance(
                    modelo, X_te, teste.loc[atual, "log_valor_mercado"],
                    n_repeats=10, random_state=42)
                importancias[nome].append(
                    pd.Series(imp.importances_mean, index=features))
    importancia = pd.DataFrame({
        nome: pd.concat(series, axis=1).mean(axis=1)
        for nome, series in importancias.items()})
    return teste, importancia


if __name__ == "__main__":
    painel = preparar(valor.adicionar_retornos(valor.carregar_painel()))
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])

    # Eleição de importância: alvo residualizado por ano.
    eleicao_dados = painel.copy()
    eleicao_dados["alvo_resid"] = eleicao_dados.groupby("ano")[
        "log_valor_mercado"].transform(lambda s: s - s.mean())
    for coluna in FEATURES_TERMO:
        eleicao_dados[coluna] = eleicao_dados.groupby("ano")[coluna].transform(
            lambda s: s - s.mean())
    votos = selecao.sistema_de_votos(eleicao_dados, FEATURES_TERMO,
                                     "alvo_resid", k=4)
    votos.to_csv("psbe_variaveis_votos.csv")
    print("Eleição de importância (12 eleitores):")
    print(votos[["votos", "consenso", "escore"]].round(2).to_string())

    linhas = []
    for rotulo, features in [("cruas", FEATURES_CRUAS),
                             ("com_termo", FEATURES_TERMO)]:
        teste, importancia = walk_forward(painel, features)
        importancia.to_csv(f"psbe_variaveis_importancia_{rotulo}.csv")
        print(f"\nImportância por permutação fora da amostra ({rotulo}):")
        print(importancia.round(3).to_string())
        universo = teste.groupby("ano")["retorno_12m"].mean()
        bova = teste.groupby("ano")["retorno_bova11"].first()
        cagr_u = valor.metricas(universo, universo)["cagr"]
        cagr_b = valor.metricas(bova, bova)["cagr"]
        for nome in modelos():
            coluna = f"desconto_{nome}"
            rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                                  nan_policy="omit").statistic
            for n in (10, 20):
                retornos, _ = valor.retorno_carteira(teste, coluna, n)
                m_u = valor.metricas(retornos, universo)
                m_b = valor.metricas(retornos, bova)
                sem = retornos[retornos.index > 2020]
                linhas.append({
                    "features": rotulo, "modelo": nome, "top_n": n,
                    "spearman": rho, "cagr": m_u["cagr"],
                    "cagr_sem_2020": (1 + sem).prod() ** (1 / len(sem)) - 1,
                    "vol_anual": m_u["vol_anual"],
                    "drawdown_anual": m_u["drawdown_anual"],
                    "excesso_universo": m_u["cagr"] - cagr_u,
                    "alfa_universo": m_u["alfa"], "beta_universo": m_u["beta"],
                    "excesso_bova11": m_b["cagr"] - cagr_b,
                    "alfa_bova11": m_b["alfa"], "beta_bova11": m_b["beta"],
                })
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("psbe_variaveis_resultado.csv", index=False)
    print("\n", resultado.round(3).to_string(index=False))
