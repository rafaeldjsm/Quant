"""Campeão fundamentalista sem 2020, painel corrigido (21/12/2026).

Mesma régua: cortes abril 2020-2025, top10 equiponderado (top20 onde
o método original era top20, declarado), custo 25 bps sobre giro,
CAGR geométrico, excesso vs BOVA11 e universo, com e sem 2020.
Modelos ML/DCF/PSBe vêm de reexecucao_cadeia_corrigida_resultado.csv
(já corrigidos); cadu/Bazin/Magic/earnings yield/menor EV-EBIT são
recalculados aqui sobre painel_valor_intrinseco_corrigido.csv.
Bazin adaptado: DY proxy (retorno total menos preço, 12m) >= 6%,
top10 por DY (original usava dividendos yfinance/preço, diário).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))
import valor_intrinseco_backtest as valor  # noqa: E402
from ranking_cadu_greenblatt import adicionar_dy, adicionar_scores  # noqa: E402

BOVA_SEM2020 = 10.82  # régua anual, placar corrigido
# universo sem 2020 derivado: excesso_universo - excesso_bova = bova - universo (completo)
# calculado abaixo a partir dos retornos do painel

painel = pd.read_csv(NB / "painel_valor_intrinseco_corrigido.csv")
painel = valor.adicionar_retornos(painel)
painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
teste = painel[painel["ano"].between(2020, 2025)].copy()
teste = adicionar_scores(adicionar_dy(teste))

universo = teste.groupby("ano")["retorno_12m"].mean()
bova = teste.groupby("ano")["retorno_bova11"].first()
def cagr(s): return (1 + s).prod() ** (1 / len(s)) - 1
print("universo", cagr(universo), cagr(universo.loc[2021:]))
print("bova", cagr(bova), cagr(bova.loc[2021:]))
UNI_SEM = cagr(universo.loc[2021:]) * 100

# scores adicionais
teste["pvp"] = teste["valor_mercado"] / teste["patrimonio"]

def rank_score(df, indicadores):
    saida = pd.Series(index=df.index, dtype=float)
    for _, g in df.groupby("ano"):
        ranks = []
        for nome, asc in indicadores.items():
            v = g[nome].copy()
            if nome == "pl":
                v = v.where(v > 0)
            ranks.append(v.rank(ascending=asc, method="min"))
        saida.loc[g.index] = -pd.concat(ranks, axis=1).sum(axis=1)
    return saida

teste["score_greenblatt"] = rank_score(teste, {"earnings_yield": False, "roc": False})
teste["score_composto5"] = rank_score(teste, {"earnings_yield": False, "roc": False,
                                              "pl": True, "roe": False, "mrg_ebit": False})
teste["score_ey"] = teste["earnings_yield"]
teste["ev_ebit"] = teste["ev"] / teste["ebit"]
teste["score_ev_ebit"] = -teste["ev_ebit"].where((teste["ebit"] > 0) & (teste["ev"] > 0))
teste["score_bazin"] = teste["dy"].where(teste["dy"] >= 0.06)

linhas = []
def registrar(nome, coluna, n, fonte):
    ret, cart = valor.retorno_carteira(teste, coluna, n)
    sem = ret.loc[ret.index > 2020]
    linhas.append(dict(metodo=nome, top_n=n, fonte=fonte, **{
                       "cagr_%": cagr(ret) * 100, "cagr_sem2020_%": cagr(sem) * 100,
                       "excesso_bova_pp": cagr(ret) * 100 - cagr(bova) * 100,
                       "excesso_bova_sem2020_pp": cagr(sem) * 100 - BOVA_SEM2020,
                       "excesso_universo_pp": cagr(ret) * 100 - cagr(universo) * 100,
                       "excesso_universo_sem2020_pp": cagr(sem) * 100 - UNI_SEM}))

registrar("Ranking cadu 4 indicadores", "score_cadu4", 20, "recalculado painel corrigido")
registrar("Ranking cadu 4 indicadores", "score_cadu4", 10, "recalculado painel corrigido")
registrar("Bazin DY>=6% (DY proxy)", "score_bazin", 10, "recalculado painel corrigido, adaptado")
registrar("Magic Formula Greenblatt", "score_greenblatt", 10, "recalculado painel corrigido")
registrar("Magic Formula Greenblatt", "score_greenblatt", 20, "recalculado painel corrigido")
registrar("Composto 5 indicadores", "score_composto5", 10, "recalculado painel corrigido")
registrar("Composto 5 indicadores", "score_composto5", 20, "recalculado painel corrigido")
registrar("Earnings yield puro", "score_ey", 10, "recalculado painel corrigido")
registrar("Menor EV/EBIT", "score_ev_ebit", 10, "recalculado painel corrigido")

# cadeia corrigida já calculada
cadeia = pd.read_csv(AQUI / "reexecucao_cadeia_corrigida_resultado.csv")
cadeia = cadeia[cadeia["painel"] == "corrigido"]
nomes = {
    "eleitas_dcf_ols": "Eleitas-60+DCF OLS", "eleitas_dcf_gb": "Eleitas-60+DCF GB",
    "gb_dy_divpat": "GB+DY+div/patrimônio", "ev_gb": "GB log(EV) base",
    "ev_ols": "OLS log(EV)", "ev_ridge": "Ridge log(EV)", "ev_rf": "Random Forest log(EV)",
    "psbe": "PSBe", "dcf": "DCF", "dcf_pen25": "DCF pen25", "dcf_g0": "DCF g=0",
    "dcf_wacc_menos2": "DCF WACC-2", "dcf_wacc_mais2": "DCF WACC+2",
    "yield_ridge": "Yield Ridge", "yield_random_forest": "Yield Random Forest",
}
for _, r in cadeia.iterrows():
    if r["variante"] not in nomes:
        continue
    linhas.append(dict(metodo=nomes[r["variante"]], top_n=10, fonte="cadeia corrigida 21/12", **{
                       "cagr_%": r["cagr_%"], "cagr_sem2020_%": r["cagr_sem2020_%"],
                       "excesso_bova_pp": r["excesso_bova_pp"],
                       "excesso_bova_sem2020_pp": r["cagr_sem2020_%"] - BOVA_SEM2020,
                       "excesso_universo_pp": r["excesso_universo_pp"],
                       "excesso_universo_sem2020_pp": r["cagr_sem2020_%"] - UNI_SEM}))

# GB+logística referência (régua diária, declarada)
gl = pd.read_csv(AQUI / "gb_logistica_corrigido_resultado.csv").iloc[0]
linhas.append(dict(metodo="GB+logística (referência, régua diária)", top_n=10,
                   fonte="gb_logistica_corrigido, vaga 10% caixa 10% custo 10bps", **{
                   "cagr_%": gl["cagr_%"], "cagr_sem2020_%": gl["cagr_sem2020_%"],
                   "excesso_bova_pp": gl["excesso_bova_cagr_%"],
                   "excesso_bova_sem2020_pp": gl["excesso_bova_cagr_sem2020_%"],
                   "excesso_universo_pp": np.nan, "excesso_universo_sem2020_pp": np.nan}))

df = pd.DataFrame(linhas).sort_values("excesso_bova_sem2020_pp", ascending=False)
df.to_csv(AQUI / "campeao_sem2020_2026-12-21.csv", index=False)
pd.set_option("display.width", 200)
print(df.round(2).to_string(index=False))
print("universo sem2020 %", round(UNI_SEM, 2))
