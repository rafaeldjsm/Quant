"""Reexecução da cadeia após auditoria preço x ações (21/12/2026).

Mesma régua do placar: walk-forward cortes de abril 2020-2025,
treino só em cortes anteriores, top 10 equiponderado, custo de
25 bps sobre o giro, CAGR geométrico, excesso contra universo
equiponderado e BOVA11, completo e sem a carteira de 2020.

Compara painel original (carregar_painel, com a escala x1000 e as
2 exclusões) contra painel corrigido
(painel_valor_intrinseco_corrigido.csv, sem x1000: ETER3 2021 e
PCAR3 2024 voltam, declaradas na auditoria).

Variantes: OLS/Ridge/RF/GB log(EV) 15 variáveis + setor; yield
Ridge/RF; eleitas-60 + log VPL DCF (GB e OLS; log_vpl_dcf é
invariante à correção porque equity_dcf não depende do preço);
PSBe como seletor; GB+DY+divida/patrimonio (modelo evoluído do
corte 2026). Seleção 2026: GB base e modelo evoluído, antes/depois.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
import gb_dy_liquidez as abl  # noqa: E402
import psbe_valor_intrinseco as psbe  # noqa: E402
import valor_intrinseco_backtest as valor  # noqa: E402
from dcf_valor_intrinseco import adicionar_descontos_dcf  # noqa: E402


def ajustar_denso(nome, X_treino, y_treino, X_teste):
    """Mesmo pipeline de valor.ajustar_prever, saída densa.

    O sklearn atual devolve matriz esparsa do OneHotEncoder e o
    HistGradientBoosting recusa; valor_eleitas_60.py já usava esta
    variante densa. Hiperparâmetros intactos (valor.modelo).
    """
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


def carregar_corrigido() -> pd.DataFrame:
    """Painel corrigido com os mesmos filtros de validade, sem x1000."""
    painel = pd.read_csv(NB / "painel_valor_intrinseco_corrigido.csv")
    painel["divida_liquida"] = (painel["divida_bruta"]
                                - painel["caixa_total"])
    painel["log_ev"] = np.log(painel["ev"].clip(lower=1))
    painel["log_liquidez"] = np.log(painel["liquidez"].clip(lower=1))
    for coluna in ("patrimonio", "ativo_circ", "imobilizado"):
        painel[f"log_{coluna}"] = np.where(
            painel[coluna] > 0, np.log(painel[coluna].clip(lower=1)), np.nan)
    razao = painel["valor_mercado"] / painel["receita"]
    painel = painel[razao.between(0.02, 20) & (painel["ev"] > 0)]
    return painel.reset_index(drop=True)


def previsoes(painel: pd.DataFrame) -> pd.DataFrame:
    """Descontos walk-forward 2020-2025 de todas as variantes."""
    painel = abl.preparar(valor.adicionar_retornos(painel))
    painel = adicionar_descontos_dcf(painel)
    equity_dcf = (1 + painel["desconto_dcf"]) * painel["valor_mercado"]
    ev_dcf = equity_dcf + painel["divida_liquida"]
    painel["log_vpl_dcf"] = np.where(ev_dcf > 0, np.log(ev_dcf.clip(lower=1)),
                                     np.nan)
    rno = painel["lucro"] / (1 - psbe.ETR) - painel["ebit"]
    base_psbe = np.array([psbe.valor_psbe(pl, rl, ll, r, 7.65) for pl, rl, ll, r
                          in zip(painel["patrimonio"], painel["receita"],
                                 painel["lucro"], rno)])
    painel["desconto_psbe"] = base_psbe / painel["valor_mercado"] - 1
    variantes = {
        "ev_ols": ("ols", valor.FEATURES_EV, "log_ev"),
        "ev_ridge": ("ridge", valor.FEATURES_EV, "log_ev"),
        "ev_rf": ("random_forest", valor.FEATURES_EV, "log_ev"),
        "ev_gb": ("gradient_boosting", valor.FEATURES_EV, "log_ev"),
        "eleitas_dcf_gb": ("gradient_boosting",
                           ["roe", "div_liq_ebit", "log_liquidez",
                            "log_receita", "log_vpl_dcf"], "log_ev"),
        "eleitas_dcf_ols": ("ols",
                            ["roe", "div_liq_ebit", "log_liquidez",
                             "log_receita", "log_vpl_dcf"], "log_ev"),
        "gb_dy_divpat": ("gradient_boosting",
                         valor.FEATURES_EV + ["dy", "div_bruta_patrimonio"],
                         "log_ev"),
    }
    partes = []
    for ano in range(2020, 2026):
        treino = painel[painel["ano"] < ano]
        teste = painel[painel["ano"] == ano].copy()
        for nome, (modelo, features, alvo) in variantes.items():
            Xtr, Xte = valor.preparar_X(treino, teste, features)
            log_ev = valor.ajustar_prever(modelo, Xtr, treino[alvo], Xte)
            equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
            teste[f"desconto_{nome}"] = equity / teste["valor_mercado"] - 1
        for modelo in ("ridge", "random_forest"):
            Xtr, Xte = valor.preparar_X(treino, teste, valor.FEATURES_YIELD)
            teste[f"desconto_yield_{modelo}"] = valor.ajustar_prever(
                modelo, Xtr, treino["earnings_yield"], Xte)
        partes.append(teste)
    return pd.concat(partes, ignore_index=True)


def resumir(prev: pd.DataFrame, rotulo: str) -> pd.DataFrame:
    """CAGR/excessos top10 por variante, régua do placar."""
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    cagr_u = valor.metricas(universo, universo)["cagr"]
    cagr_b = valor.metricas(bova, bova)["cagr"]
    linhas = []
    for coluna in [c for c in prev.columns if c.startswith("desconto_")]:
        retornos, carteiras = valor.retorno_carteira(prev, coluna, 10)
        m = valor.metricas(retornos, bova)
        sem = retornos.loc[2021:]
        linhas.append({
            "painel": rotulo, "variante": coluna.removeprefix("desconto_"),
            "cagr_%": 100 * m["cagr"],
            "cagr_sem2020_%": 100 * ((1 + sem).prod() ** (1 / len(sem)) - 1),
            "excesso_bova_pp": 100 * (m["cagr"] - cagr_b),
            "excesso_universo_pp": 100 * (m["cagr"] - cagr_u),
            "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"],
            "spearman": stats.spearmanr(
                prev[coluna].fillna(prev[coluna].median()),
                prev["retorno_12m"]).statistic,
            "top10_por_ano": " | ".join(
                f"{ano}:" + ",".join(carteiras[ano])
                for ano in sorted(carteiras)),
        })
    print(rotulo, f"universo {cagr_u:.2%} BOVA11 {cagr_b:.2%}")
    return pd.DataFrame(linhas)


def selecao_2026(painel_treino: pd.DataFrame, corte: pd.DataFrame,
                 rotulo: str) -> pd.DataFrame:
    """Desconto 2026 GB base e modelo evoluído."""
    treino = abl.preparar(valor.adicionar_retornos(painel_treino))
    corte = corte.copy()
    corte["divida_liquida"] = corte["divida_bruta"] - corte["caixa_total"]
    for coluna in ("patrimonio", "ativo_circ", "imobilizado"):
        corte[f"log_{coluna}"] = np.where(
            corte[coluna] > 0, np.log(corte[coluna].clip(lower=1)), np.nan)
    teste = abl.preparar(corte)
    for nome, features in [
            ("desconto_base", valor.FEATURES_EV),
            ("desconto_evoluido",
             valor.FEATURES_EV + ["dy", "div_bruta_patrimonio"])]:
        Xtr, Xte = valor.preparar_X(treino, teste, features)
        log_ev = valor.ajustar_prever("gradient_boosting", Xtr,
                                      treino["log_ev"], Xte)
        equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
        teste[nome] = equity / teste["valor_mercado"] - 1
    teste["painel"] = rotulo
    return teste[["painel", "stock", "preco", "valor_mercado",
                  "desconto_base", "desconto_evoluido", "dy"]]


if __name__ == "__main__":
    original = valor.carregar_painel()
    corrigido = carregar_corrigido()
    print("linhas treino original", len(original),
          "corrigido", len(corrigido))
    prev_o, prev_c = previsoes(original), previsoes(corrigido)
    prev_c.to_csv(NB / "valor_intrinseco_previsoes_corrigido.csv",
                  index=False)
    resultado = pd.concat([resumir(prev_o, "original"),
                           resumir(prev_c, "corrigido")], ignore_index=True)
    resultado.to_csv(AQUI / "reexecucao_cadeia_corrigida_resultado.csv",
                     index=False)
    print(resultado.drop(columns="top10_por_ano").round(2)
          .to_string(index=False))
    for rotulo, painel, corte in [
            ("original", original, pd.read_csv(NB / "corte_2026.csv")),
            ("corrigido", corrigido,
             pd.read_csv(NB / "corte_2026_corrigido.csv"))]:
        sel = selecao_2026(painel, corte, rotulo)
        sel.to_csv(AQUI / f"selecao_2026_{rotulo}.csv", index=False)
        for coluna in ("desconto_base", "desconto_evoluido"):
            top = sel.nlargest(15, coluna)
            print(rotulo, coluna, list(top["stock"]))
            print(top[["stock", coluna]].round(3).to_string(index=False))
