"""EV/EBIT estimado dentro do setor por ROIC/ROE (ideia registrado).

Regressão log(EV/EBIT) ~ ROIC e/ou ROE dentro de cada setor-ano
(mínimo de 6 empresas), desconto = múltiplo estimado / real - 1.
Carteiras top 10 e uma por setor, 2020-2025, custo de 25 bps.
"""

import numpy as np
import pandas as pd

import valor_intrinseco_backtest as valor

if __name__ == "__main__":
    painel = pd.read_csv("dcf_previsoes.csv")
    painel["ev_ebit"] = painel["ev"] / painel["ebit"]
    painel = painel[(painel["ebit"] > 0) & (painel["ev_ebit"] > 0)
                    & (painel["ev_ebit"] < 100)]
    print("Empresas por setor-ano:")
    print(painel.groupby(["ano", "setor"]).size().describe())
    linhas = []
    for feats in [["roc"], ["roe"], ["roc", "roe"],
                  ["roc", "roe", "cresc_lucro_exp"]]:
        partes = []
        for (_, _), grupo in painel.groupby(["ano", "setor"]):
            if len(grupo) < 6:
                continue
            X = np.column_stack(
                [np.ones(len(grupo))]
                + [grupo[f].fillna(grupo[f].median()).clip(-1, 2)
                   for f in feats])
            beta, *_ = np.linalg.lstsq(X, np.log(grupo["ev_ebit"]),
                                       rcond=None)
            grupo = grupo.copy()
            grupo["desconto_setor"] = (np.exp(X @ beta)
                                       / grupo["ev_ebit"].to_numpy() - 1)
            partes.append(grupo)
        dados = pd.concat(partes)
        bova = dados.groupby("ano")["retorno_bova11"].first()
        um_por_setor = dados.loc[dados.groupby(
            ["ano", "setor"])["desconto_setor"].idxmax()]
        for nome, retornos in [
                ("top10", valor.retorno_carteira(
                    dados, "desconto_setor", 10)[0]),
                ("um_por_setor", (1 + um_por_setor.groupby(
                    "ano")["retorno_12m"].mean()) * 0.9975 - 1)]:
            m = valor.metricas(retornos, bova)
            sem = retornos.loc[2021:]
            linhas.append({
                "features": "+".join(feats), "carteira": nome,
                "cagr_%": 100 * m["cagr"],
                "cagr_sem2020_%": 100 * ((1 + sem).prod()
                                         ** (1 / len(sem)) - 1),
                "excesso_bova_pp": 100 * (m["cagr"] - valor.metricas(
                    bova, bova)["cagr"]),
                "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"]})
            print(linhas[-1])
    pd.DataFrame(linhas).to_csv("multiplo_setor_roic.csv", index=False)
