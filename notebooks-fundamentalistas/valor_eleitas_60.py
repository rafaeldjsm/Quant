"""Modelo fundamentalista com o VPL do DCF como variável independente.

Pedido registrado (18/12/2026). O valor presente do DCF (EV pelo
fluxo de caixa descontado) é reconstruído do desconto salvo:
equity_dcf = (1 + desconto_dcf) * valor_mercado e
EV_dcf = equity_dcf + dívida líquida. Entra como log_vpl_dcf.
Variante de controle: desconto_dcf direto, que contém o preço no
denominador e por isso pode vazar mecanicamente para o alvo log(EV).
Walk-forward anual 2020-2025, top 10, custo de 25 bps sobre o giro.
"""

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor
from dcf_valor_intrinseco import adicionar_descontos_dcf

def ajustar_denso(nome, X_treino, y_treino, X_teste):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    features = [c for c in X_treino.columns if c != "setor"]
    pre = ColumnTransformer([
        ("num", make_pipeline(SimpleImputer(strategy="median"),
                              StandardScaler()), features),
        ("setor", OneHotEncoder(handle_unknown="ignore",
                                sparse_output=False), ["setor"])])
    pipeline = make_pipeline(pre, valor.modelo(nome))
    pipeline.fit(X_treino, y_treino)
    return pipeline.predict(X_teste)


valor.ajustar_prever = ajustar_denso

if __name__ == "__main__":
    painel = pd.read_csv("dcf_previsoes.csv")
    historico = adicionar_descontos_dcf(valor.carregar_painel())
    for dados in (painel, historico):
        equity = (1 + dados["desconto_dcf"]) * dados["valor_mercado"]
        ev = equity + dados["divida_liquida"]
        dados["log_vpl_dcf"] = np.log(ev.clip(lower=1))
        dados.loc[ev <= 0, "log_vpl_dcf"] = np.nan
    print(f"log_vpl_dcf válido em {painel['log_vpl_dcf'].notna().mean():.0%} "
          f"das observações; correlação com log_ev: "
          f"{painel[['log_vpl_dcf', 'log_ev']].corr().iloc[0, 1]:.3f}")

    variantes = {
        "base_15": valor.FEATURES_EV,
        "eleitas_60": ["roe", "div_liq_ebit", "log_liquidez",
                       "log_receita"],
        "eleitas_50": ["roe", "div_liq_ebit", "log_liquidez",
                       "log_receita", "mrg_ebit", "roc"],
        "eleitas_60+log_vpl_dcf": ["roe", "div_liq_ebit", "log_liquidez",
                                   "log_receita", "log_vpl_dcf"],
    }
    resultados = []
    for nome_variante, features in variantes.items():
        previsoes = []
        for ano in range(2020, 2026):
            treino = historico[historico["ano"] < ano]
            teste = painel[painel["ano"] == ano].copy()
            Xtr, Xte = valor.preparar_X(treino, teste, features)
            for nome in ["ols", "ridge", "random_forest",
                         "gradient_boosting"]:
                log_ev = valor.ajustar_prever(
                    nome, Xtr, treino["log_ev"], Xte)
                equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
                teste[f"desconto_{nome}"] = (
                    equity / teste["valor_mercado"].to_numpy() - 1)
            previsoes.append(teste)
        previsoes = pd.concat(previsoes, ignore_index=True)
        bova = previsoes.groupby("ano")["retorno_bova11"].first()
        universo = previsoes.groupby("ano")["retorno_12m"].mean()
        for nome in ["ols", "ridge", "random_forest", "gradient_boosting"]:
            coluna = f"desconto_{nome}"
            retornos, _ = valor.retorno_carteira(previsoes, coluna, 10)
            m = valor.metricas(retornos, bova)
            sem = retornos.loc[2021:]
            rho = stats.spearmanr(
                previsoes[coluna].fillna(previsoes[coluna].median()),
                previsoes["retorno_12m"], nan_policy="omit").statistic
            resultados.append({
                "variante": nome_variante, "modelo": nome,
                "cagr_%": 100 * m["cagr"],
                "cagr_sem2020_%": 100 * ((1 + sem).prod()
                                         ** (1 / len(sem)) - 1),
                "excesso_bova_pp": 100 * (m["cagr"] - valor.metricas(
                    bova, bova)["cagr"]),
                "excesso_universo_pp": 100 * (m["cagr"] - valor.metricas(
                    universo, bova)["cagr"]),
                "alfa_bova_%": 100 * m["alfa"], "beta_bova": m["beta"],
                "spearman": rho})
            print(resultados[-1])
    pd.DataFrame(resultados).to_csv("valor_eleitas_60.csv", index=False)
