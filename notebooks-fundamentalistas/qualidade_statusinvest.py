"""Checklist de qualidade estilo Status Invest como sistema de votos.

Pedido registrado (18/12/2026). Doze quesitos binários por empresa:
lucro positivo e crescente em 5 anos, receita crescente, ROE > 15%,
ROIC > 10%, margem EBIT > 10%, dívida líquida/EBIT entre 0 e 3,
liquidez corrente > 1,5, P/L < 15, P/VP < 2, valor de mercado
> R$ 500 milhões e liquidez diária > R$ 1 milhão. Carteiras top 10
por votos (desempate por earnings yield) e todas com 9+ ou 10+.
"""

import pandas as pd

import valor_intrinseco_backtest as valor

if __name__ == "__main__":
    historico = valor.carregar_painel()
    teste = pd.read_csv("dcf_previsoes.csv")
    linhas = []
    for ano, grupo in teste.groupby("ano"):
        for _, r in grupo.iterrows():
            h = historico[(historico["stock"] == r["stock"])
                          & (historico["ano"] < ano)].sort_values(
                              "ano").tail(5)
            votos = {
                "lucro_positivo_5a": len(h) >= 4 and (h["lucro"] > 0).all(),
                "lucro_crescente": (len(h) >= 4
                                    and h["lucro"].iloc[-1]
                                    > h["lucro"].iloc[0] > 0),
                "receita_crescente": (len(h) >= 4
                                      and h["receita"].iloc[-1]
                                      > h["receita"].iloc[0]),
                "roe_15": r["roe"] > 0.15,
                "roic_10": r["roc"] > 0.10,
                "margem_ebit_10": r["mrg_ebit"] > 0.10,
                "divida_equilibrada": 0 <= r["div_liq_ebit"] < 3,
                "liquidez_corrente": (r["ativo_circ"]
                                      / max(r["passivo_circ"], 1) > 1.5),
                "pl_15": 0 < r["pl"] < 15,
                "pvp_2": 0 < r["valor_mercado"] / max(r["patrimonio"], 1) < 2,
                "valor_mercado_500mi": r["valor_mercado"] > 5e8,
                "liquidez_1mi": r["liquidez"] > 1e6,
            }
            linhas.append({"ano": ano, "stock": r["stock"],
                           "votos": sum(votos.values()),
                           "retorno_12m": r["retorno_12m"],
                           "retorno_bova11": r["retorno_bova11"],
                           "earnings_yield": r["earnings_yield"], **votos})
    dados = pd.DataFrame(linhas)
    dados.to_csv("qualidade_statusinvest_votos.csv", index=False)
    print(dados.drop(columns=["ano", "stock", "retorno_12m",
                              "retorno_bova11",
                              "earnings_yield"]).mean().round(2))
    carteiras = {
        "top10_votos": dados.sort_values(
            ["ano", "votos", "earnings_yield"],
            ascending=[True, False, False]).groupby("ano").head(10),
        "todos_9mais": dados[dados["votos"] >= 9],
        "todos_10mais": dados[dados["votos"] >= 10],
    }
    bova = dados.groupby("ano")["retorno_bova11"].first()
    universo = dados.groupby("ano")["retorno_12m"].mean()
    # Resumo salvo em CSV: o resultado da rodada não fica só no chat.
    resumo = []
    for nome, carteira in carteiras.items():
        retornos = (1 + carteira.groupby("ano")["retorno_12m"].mean()
                    ) * 0.9975 - 1
        m = valor.metricas(retornos, bova)
        sem = retornos.loc[2021:]
        cagr_sem = (1 + sem).prod() ** (1 / len(sem)) - 1
        excesso_bova = m["cagr"] - valor.metricas(bova, bova)["cagr"]
        excesso_universo = (m["cagr"]
                            - valor.metricas(universo, bova)["cagr"])
        resumo.append({
            "carteira": nome,
            "empresas_por_ano": ";".join(
                str(n) for n in carteira.groupby("ano").size()),
            "cagr_%": 100 * m["cagr"],
            "cagr_sem2020_%": 100 * cagr_sem,
            "excesso_bova_pp": 100 * excesso_bova,
            "excesso_universo_pp": 100 * excesso_universo,
            "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"]})
        print(nome, carteira.groupby("ano").size().tolist(),
              f"CAGR {m['cagr']:.1%} sem2020 {cagr_sem:.1%} "
              f"excesso BOVA {excesso_bova:+.1%} "
              f"excesso universo {excesso_universo:+.1%} "
              f"beta {m['beta']:.2f} alfa {m['alfa']:.1%}")
    pd.DataFrame(resumo).to_csv(
        "qualidade_statusinvest_resultado.csv", index=False)
