"""Checklist de qualidade estilo Status Invest, painel corrigido.

Recalculo de 23/12/2026 do teste de 18/12/2026
(../notebooks-fundamentalistas/qualidade_statusinvest.py), mesma régua:
walk-forward cortes de abril 2020-2025, top 10 por votos
equiponderado (desempate por earnings yield), variantes todas
com 9+ e 10+ votos, custo 25 bps ao ano, CAGR geométrico,
excesso vs BOVA11 e universo, com e sem 2020.

Doze quesitos binários: lucro positivo nos últimos 5 anos
(mín. 4 observações), lucro crescente no período, receita
crescente, ROE > 15%, ROIC (roc) > 10%, margem EBIT > 10%,
dívida líquida/EBIT entre 0 e 3, liquidez corrente > 1,5,
P/L entre 0 e 15, P/VP entre 0 e 2, valor de mercado
> R$ 500 milhões, liquidez diária > R$ 1 milhão.
"""
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
import valor_intrinseco_backtest as valor  # noqa: E402

painel = pd.read_csv(NB / "painel_valor_intrinseco_corrigido.csv")
historico = painel.copy()
painel = valor.adicionar_retornos(painel)
painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
teste = painel[painel["ano"].between(2020, 2025)].copy()

linhas = []
for _, r in teste.iterrows():
    h = historico[(historico["stock"] == r["stock"])
               & (historico["ano"] < r["ano"])].sort_values("ano").tail(5)
    votos = {
        "lucro_positivo_5a": len(h) >= 4 and (h["lucro"] > 0).all(),
        "lucro_crescente": (len(h) >= 4
                            and h["lucro"].iloc[-1] > h["lucro"].iloc[0] > 0),
        "receita_crescente": (len(h) >= 4
                              and h["receita"].iloc[-1] > h["receita"].iloc[0]),
        "roe_15": r["roe"] > 0.15,
        "roic_10": r["roc"] > 0.10,
        "margem_ebit_10": r["mrg_ebit"] > 0.10,
        "divida_equilibrada": 0 <= r["div_liq_ebit"] < 3,
        "liquidez_corrente": r["ativo_circ"] / max(r["passivo_circ"], 1) > 1.5,
        "pl_15": 0 < r["pl"] < 15,
        "pvp_2": 0 < r["valor_mercado"] / max(r["patrimonio"], 1) < 2,
        "valor_mercado_500mi": r["valor_mercado"] > 5e8,
        "liquidez_1mi": r["liquidez"] > 1e6,
    }
    linhas.append({"ano": r["ano"], "stock": r["stock"],
                   "votos": sum(votos.values()),
                   "retorno_12m": r["retorno_12m"],
                   "retorno_bova11": r["retorno_bova11"],
                   "earnings_yield": r["earnings_yield"], **votos})
dados = pd.DataFrame(linhas)
dados.to_csv(AQUI / "qualidade_statusinvest_corrigido_votos.csv", index=False)
print(dados.drop(columns=["ano", "stock", "retorno_12m",
                          "retorno_bova11", "earnings_yield"]).mean().round(2))

carteiras = {
    "top10_votos": dados.sort_values(
        ["ano", "votos", "earnings_yield"],
        ascending=[True, False, False]).groupby("ano").head(10),
    "todos_9mais": dados[dados["votos"] >= 9],
    "todos_10mais": dados[dados["votos"] >= 10],
}
bova = dados.groupby("ano")["retorno_bova11"].first()
universo = dados.groupby("ano")["retorno_12m"].mean()


def cagr(s):
    return (1 + s).prod() ** (1 / len(s)) - 1


print("bova", cagr(bova), cagr(bova.loc[2021:]),
      "universo", cagr(universo), cagr(universo.loc[2021:]))
resumo = []
for nome, carteira in carteiras.items():
    retornos = (1 + carteira.groupby("ano")["retorno_12m"].mean()) * 0.9975 - 1
    resumo.append({
        "carteira": nome,
        "empresas_por_ano": ";".join(
            str(n) for n in carteira.groupby("ano").size()),
        "cagr_%": 100 * cagr(retornos),
        "cagr_sem2020_%": 100 * cagr(retornos.loc[2021:]),
        "excesso_bova_pp": 100 * (cagr(retornos) - cagr(bova)),
        "excesso_bova_sem2020_pp": 100 * (cagr(retornos.loc[2021:])
                                          - cagr(bova.loc[2021:])),
        "excesso_universo_pp": 100 * (cagr(retornos) - cagr(universo)),
        "excesso_universo_sem2020_pp": 100 * (cagr(retornos.loc[2021:])
                                              - cagr(universo.loc[2021:])),
        "top10_por_ano": " | ".join(
            f"{ano}:" + ",".join(g["stock"])
            for ano, g in carteira.groupby("ano")),
    })
    print(nome, carteira.groupby("ano").size().tolist(),
          f"CAGR {cagr(retornos):.2%} sem2020 {cagr(retornos.loc[2021:]):.2%}")
pd.DataFrame(resumo).to_csv(
    AQUI / "qualidade_statusinvest_corrigido.csv", index=False)
