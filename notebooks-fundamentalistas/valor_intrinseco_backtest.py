"""Backtest da ideia de valor intrínseco relativo registrado.

Pergunta original: quais variáveis explicam melhor o valor de uma ação?
Com esse modelo, estimar um "valor intrínseco", selecionar as ações com
maior desconto entre valor estimado e valor atual e testar investir
nelas.

Desenho, sem dinheiro real:

1. Base point-in-time CVM, cortes anuais de 15 de abril de 2016 a 2025,
   financeiras fora, uma classe por empresa e liquidez > R$ 1 milhão.
   Fundamento só entra depois de recebido pela CVM (DFP versão 1).
2. Modelo principal estima log(EV) a partir de fundamentos e setor.
   Valor intrínseco do equity = EV estimado - dívida líquida.
   Desconto = valor estimado do equity / valor de mercado atual - 1.
3. Modelo alternativo estima EBIT/EV; o EV implícito é
   EBIT / yield estimado. É a mesma ideia pela ótica do múltiplo.
4. Comparações: OLS, Ridge, Random Forest e HistGradientBoosting,
   além do ranking simples por earnings yield.
5. Validação walk-forward: para comprar no corte de um ano, o modelo é
   treinado somente nos cortes anteriores. Primeiros testes em 2020,
   após treino em 2016-2019; último em 2025, com retorno até abr/2026.
6. Carteiras equiponderadas top 10 e top 20 por desconto, rebalanceadas
   anualmente, custo de 25 bps sobre a soma das mudanças de peso.
   Benchmarks: universo elegível equiponderado e BOVA11 (proxy IBOV),
   com excesso e alfa/beta de Jensen usando caixa ilustrativo de 10%.

Limitações importantes:
- Universo montado da lista atual de papéis: viés de sobrevivência.
- "Valor intrínseco" aqui é valor relativo estimado por pares/modelo,
  não DCF nem verdade fundamental. Resíduo pode ser risco omitido,
  erro do modelo ou informação que o mercado tem e o fundamento não.
- Só seis carteiras anuais fora da amostra; alfa/beta têm incerteza alta.
- A winsorização herdada do painel foi calculada no painel inteiro;
  o efeito é pequeno, mas impede chamar o teste de perfeitamente limpo.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer

AQUI = Path(__file__).parent
LAB = AQUI.parent / "backtest-lab"
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(LAB))

from eleicao_multiplo_cvm import montar_painel  # noqa: E402
from magic_backtest_cvm import baixar_precos  # noqa: E402

PAINEL_CSV = AQUI / "painel_valor_intrinseco.csv"
CUSTO = 0.0025
CAIXA = 0.10
PRIMEIRO_TESTE = 2020

FEATURES_EV = [
    "log_receita", "log_patrimonio", "log_ativo_circ", "log_imobilizado",
    "mrg_ebit", "mrg_liq", "roe", "roc", "div_liq_ebit",
    "cresc_receita", "patrimonio_ativo_circ",
    "cresc_receita_exp", "cresc_receita_exp_pen",
    "cresc_lucro_exp", "cresc_lucro_exp_pen",
]
FEATURES_YIELD = [
    "roc", "roe", "mrg_ebit", "mrg_liq", "div_liq_ebit",
    "cresc_receita", "log_receita", "log_liquidez",
    "patrimonio_ativo_circ", "cresc_receita_exp",
    "cresc_receita_exp_pen", "cresc_lucro_exp", "cresc_lucro_exp_pen",
]


def carregar_painel() -> pd.DataFrame:
    """Carrega o painel salvo ou reconstrói a base point-in-time."""
    if PAINEL_CSV.exists():
        painel = pd.read_csv(PAINEL_CSV)
    else:
        painel = montar_painel(range(2016, 2027))
        painel = painel[painel["ano"] <= 2025].copy()
        painel.to_csv(PAINEL_CSV, index=False)

    # Correção de qualidade descoberta nesta rodada: em parte das
    # empresas, a composição de capital da CVM traz ações em milhares.
    # O sintoma é valor de mercado menor que 20 dias de liquidez média,
    # impossível para os papéis líquidos do universo. Sem corrigir,
    # EV e earnings yield dessas empresas ficam artificialmente altos.
    suspeita = painel["valor_mercado"] < 20 * painel["liquidez"]
    print(f"Correção de escala de ações em {suspeita.sum()} empresa-ano")
    painel.loc[suspeita, "acoes"] *= 1_000
    painel.loc[suspeita, "valor_mercado"] = (
        painel.loc[suspeita, "preco"] * painel.loc[suspeita, "acoes"])
    painel["ev"] = (painel["valor_mercado"] + painel["divida_bruta"]
                    - painel["caixa_total"])
    painel["earnings_yield"] = painel["ebit"] / painel["ev"]
    painel["pl"] = painel["valor_mercado"] / painel["lucro"]

    # Exclui resíduos implausíveis de escala/preço (ex.: split não
    # compatível com número de ações) em vez de deixar o modelo
    # transformar erro de dado em "desconto".
    vm_receita = painel["valor_mercado"] / painel["receita"]
    valido = vm_receita.between(0.02, 20) & (painel["ev"] > 0)
    print(f"Excluídas {(~valido).sum()} observações por valor de mercado implausível")
    painel = painel[valido].copy()

    painel["divida_liquida"] = painel["divida_bruta"] - painel["caixa_total"]
    painel["log_ev"] = np.log(painel["ev"].clip(lower=1))
    painel["log_patrimonio"] = np.log(painel["patrimonio"].clip(lower=1))
    painel["log_ativo_circ"] = np.log(painel["ativo_circ"].clip(lower=1))
    painel["log_imobilizado"] = np.log(painel["imobilizado"].clip(lower=1))
    return painel


def adicionar_retornos(painel: pd.DataFrame) -> pd.DataFrame:
    """Retorno total de 12 meses e retorno do BOVA11 na mesma janela."""
    _, ajustado, _ = baixar_precos(sorted(painel["stock"].unique()))

    def preco(ticker: str, data: pd.Timestamp) -> float:
        serie = ajustado[ticker].loc[:data].dropna()
        return float(serie.iloc[-1]) if len(serie) else np.nan

    linhas = []
    for _, linha in painel.iterrows():
        inicio = pd.Timestamp(f"{int(linha['ano'])}-04-15")
        fim = pd.Timestamp(f"{int(linha['ano']) + 1}-04-15")
        p0, p1 = preco(linha["stock"], inicio), preco(linha["stock"], fim)
        b0, b1 = preco("BOVA11", inicio), preco("BOVA11", fim)
        linha = linha.copy()
        linha["retorno_12m"] = p1 / p0 - 1 if p0 and p1 else np.nan
        linha["retorno_bova11"] = b1 / b0 - 1 if b0 and b1 else np.nan
        linhas.append(linha)
    return pd.DataFrame(linhas)


def preparar_X(treino: pd.DataFrame, teste: pd.DataFrame,
               features: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Winsoriza pelos quantis do treino e cria dummies de setor."""
    X_treino = treino[features].copy()
    X_teste = teste[features].copy()
    for coluna in features:
        inferior, superior = X_treino[coluna].quantile([0.01, 0.99])
        X_treino[coluna] = X_treino[coluna].clip(inferior, superior)
        X_teste[coluna] = X_teste[coluna].clip(inferior, superior)
    for dados, original in [(X_treino, treino), (X_teste, teste)]:
        dados["setor"] = original["setor"].to_numpy()
    return X_treino, X_teste


def modelo(nome: str):
    """Modelos fixados a priori, sem busca de hiperparâmetros no teste."""
    if nome == "ols":
        estimador = LinearRegression()
    elif nome == "ridge":
        estimador = RidgeCV(alphas=np.logspace(-2, 3, 50))
    elif nome == "random_forest":
        estimador = RandomForestRegressor(
            n_estimators=500, min_samples_leaf=5, n_jobs=-1, random_state=42)
    elif nome == "gradient_boosting":
        estimador = HistGradientBoostingRegressor(
            max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=10, l2_regularization=0.1, random_state=42)
    else:
        raise ValueError(nome)

    numericas = [c for c in FEATURES_EV + FEATURES_YIELD]
    # O ColumnTransformer é montado por nome de coluna presente no X;
    # colunas ausentes são ignoradas pelo remainder='drop' após seleção.
    return estimador


def ajustar_prever(nome: str, X_treino: pd.DataFrame, y_treino: pd.Series,
                   X_teste: pd.DataFrame) -> np.ndarray:
    """Pipeline com imputação, escala (lineares) e one-hot de setor."""
    features = [c for c in X_treino.columns if c != "setor"]
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"),
                              StandardScaler()), features),
        ("setor", OneHotEncoder(handle_unknown="ignore"), ["setor"]),
    ])
    pipeline = make_pipeline(pre, modelo(nome))
    pipeline.fit(X_treino, y_treino)
    return pipeline.predict(X_teste)


def gerar_previsoes(painel: pd.DataFrame) -> pd.DataFrame:
    """Walk-forward anual: treina no passado, estima desconto no corte."""
    resultados = []
    for ano in range(PRIMEIRO_TESTE, 2026):
        treino = painel[painel["ano"] < ano]
        teste = painel[painel["ano"] == ano].copy()
        print(f"{ano}: treino {len(treino)} | teste {len(teste)}")

        # Modelo de valor: log(EV) -> EV estimado -> equity estimado.
        Xtr, Xte = preparar_X(treino, teste, FEATURES_EV)
        for nome in ["ols", "ridge", "random_forest", "gradient_boosting"]:
            log_ev_estimado = ajustar_prever(
                nome, Xtr, treino["log_ev"], Xte)
            ev_estimado = np.exp(log_ev_estimado)
            equity_estimado = ev_estimado - teste["divida_liquida"].to_numpy()
            teste[f"desconto_ev_{nome}"] = (
                equity_estimado / teste["valor_mercado"].to_numpy() - 1)

        # Modelo de múltiplo: EBIT/EV estimado -> EV implícito.
        Xtr, Xte = preparar_X(treino, teste, FEATURES_YIELD)
        for nome in ["ridge", "random_forest"]:
            yield_estimado = ajustar_prever(
                nome, Xtr, treino["earnings_yield"], Xte)
            # Yield estimado <=1% gera EV implícito explosivo/sem sentido.
            yield_valido = np.where(yield_estimado > 0.01,
                                    yield_estimado, np.nan)
            ev_implicito = teste["ebit"].to_numpy() / yield_valido
            equity_implicito = ev_implicito - teste["divida_liquida"].to_numpy()
            teste[f"desconto_yield_{nome}"] = (
                equity_implicito / teste["valor_mercado"].to_numpy() - 1)

        teste["desconto_earnings_yield"] = teste["earnings_yield"]
        resultados.append(teste)
    return pd.concat(resultados, ignore_index=True)


def retorno_carteira(previsoes: pd.DataFrame, coluna: str,
                     n: int) -> tuple[pd.Series, dict[int, list[str]]]:
    """Retorno anual top-n equiponderado, líquido de custo de giro."""
    retornos, carteiras, pesos_anteriores = {}, {}, {}
    for ano, grupo in previsoes.groupby("ano"):
        escolhidas = (grupo.dropna(subset=[coluna, "retorno_12m"])
                      .nlargest(n, coluna))
        pesos = {ticker: 1 / len(escolhidas)
                 for ticker in escolhidas["stock"]}
        giro = sum(abs(pesos.get(t, 0) - pesos_anteriores.get(t, 0))
                   for t in set(pesos) | set(pesos_anteriores))
        bruto = escolhidas["retorno_12m"].mean()
        retornos[ano] = (1 + bruto) * (1 - CUSTO * giro) - 1
        carteiras[ano] = list(escolhidas["stock"])
        pesos_anteriores = pesos
    return pd.Series(retornos), carteiras


def metricas(retornos: pd.Series, benchmark: pd.Series) -> dict:
    """CAGR, volatilidade anual, drawdown anual e alfa/beta de Jensen."""
    anos = len(retornos)
    cagr = (1 + retornos).prod() ** (1 / anos) - 1
    curva = (1 + retornos).cumprod()
    drawdown = (curva / curva.cummax() - 1).min()
    excesso = retornos - CAIXA
    excesso_bench = benchmark - CAIXA
    beta = np.cov(excesso, excesso_bench, ddof=1)[0, 1] / np.var(
        excesso_bench, ddof=1)
    alfa = excesso.mean() - beta * excesso_bench.mean()
    return {"cagr": cagr, "vol_anual": retornos.std(ddof=1),
            "drawdown_anual": drawdown, "beta": beta, "alfa": alfa}


if __name__ == "__main__":
    painel = adicionar_retornos(carregar_painel())
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    previsoes = gerar_previsoes(painel)
    previsoes.to_csv(AQUI / "valor_intrinseco_previsoes.csv", index=False)

    universo = previsoes.groupby("ano")["retorno_12m"].mean()
    bova = previsoes.groupby("ano")["retorno_bova11"].first()
    print("\nBenchmarks anuais:")
    print(pd.DataFrame({"universo": universo, "bova11": bova}).round(3))

    colunas = [c for c in previsoes.columns if c.startswith("desconto_")]
    linhas = []
    for coluna in colunas:
        # Sinal: desconto maior prevê retorno futuro maior?
        rho, _ = stats.spearmanr(
            previsoes[coluna], previsoes["retorno_12m"],
            nan_policy="omit")
        for n in [10, 20]:
            retornos, _ = retorno_carteira(previsoes, coluna, n)
            m_universo = metricas(retornos, universo)
            m_bova = metricas(retornos, bova)
            linhas.append({
                "modelo": coluna.replace("desconto_", ""), "top_n": n,
                "spearman_desconto_retorno": rho,
                "cagr": m_universo["cagr"],
                "vol_anual": m_universo["vol_anual"],
                "drawdown_anual": m_universo["drawdown_anual"],
                "excesso_cagr_universo": m_universo["cagr"] - (
                    (1 + universo).prod() ** (1 / len(universo)) - 1),
                "alfa_universo": m_universo["alfa"],
                "beta_universo": m_universo["beta"],
                "excesso_cagr_bova11": m_bova["cagr"] - (
                    (1 + bova).prod() ** (1 / len(bova)) - 1),
                "alfa_bova11": m_bova["alfa"],
                "beta_bova11": m_bova["beta"],
                "retornos_anuais": ";".join(
                    f"{ano}:{ret:.3f}" for ano, ret in retornos.items()),
            })
    resultado = pd.DataFrame(linhas).sort_values(
        ["top_n", "cagr"], ascending=[True, False])
    resultado.to_csv(AQUI / "valor_intrinseco_resultado.csv", index=False)
    print("\nResultado walk-forward 2020-2025:")
    print(resultado.drop(columns="retornos_anuais").round(3).to_string(index=False))
    print("\nBenchmark CAGR universo:",
          round(float((1 + universo).prod() ** (1 / len(universo)) - 1), 4),
          "| BOVA11:",
          round(float((1 + bova).prod() ** (1 / len(bova)) - 1), 4))
