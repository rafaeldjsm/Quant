"""Excesso sem 2020: top10/top5 EV, qualidade/renda, blue chips.

Mesma régua: walk-forward abril 2020-2025, painel corrigido,
custo 25 bps sobre giro, CAGR geométrico. Sem 2020 = carteiras
2021-2025. BOVA11 sem 2020 recalculado da série anual = 10,78%
(campeao_sem2020 fixava 10,82%; diferença 0,04 p.p. nos excessos).
Blue chips = top 10 por valor de mercado do universo a cada
corte, equiponderado (proxy, universo não é o Ibovespa inteiro).
Qualidade/renda: valores de campeao_sem2020_2026-12-21.csv,
excesso recalculado contra 10,78% para consistência.
"""
from pathlib import Path
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
CUSTO = 0.0025

def cagr(r):
    return float((1 + r).prod() ** (1 / len(r)) - 1)

def carteira(prev, coluna, n):
    ret, cart, ant = {}, {}, {}
    for ano, g in prev.groupby("ano"):
        esc = g.dropna(subset=[coluna, "retorno_12m"]).nlargest(n, coluna)
        pesos = {t: 1 / len(esc) for t in esc["stock"]}
        giro = sum(abs(pesos.get(t, 0) - ant.get(t, 0))
                   for t in set(pesos) | set(ant))
        ret[ano] = (1 + esc["retorno_12m"].mean()) * (1 - CUSTO * giro) - 1
        cart[ano] = list(esc["stock"]); ant = pesos
    return pd.Series(ret), cart

prev = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
# desconto % de EV do GB evoluído por identidade exata
col = "desconto_gb_dy_divpat"
prev["desc_ev"] = ((1 + prev[col]) * prev["valor_mercado"]
                   + prev["divida_liquida"]) / prev["ev"] - 1
bova = prev.groupby("ano")["retorno_bova11"].first()
bova_sem = cagr(bova.loc[2021:])
print(f"BOVA11 CAGR completo {100*cagr(bova):.2f}% | sem2020 {100*bova_sem:.2f}%")

linhas = []
def add(nome, definicao, ret, cart=None):
    sem = ret.loc[2021:]
    linhas.append({
        "carteira": nome, "definicao": definicao,
        "cagr_%": 100 * cagr(ret), "cagr_sem2020_%": 100 * cagr(sem),
        "excesso_bova_sem2020_pp": 100 * (cagr(sem) - bova_sem),
        "retornos_anuais_%": " | ".join(f"{a}:{100*r:.2f}" for a, r in ret.items()),
        "composicao_por_ano": " | ".join(f"{a}:" + ",".join(cart[a]) for a in sorted(cart)) if cart else "",
    })

for n, nome in [(10, "Top 10 desconto % EV (GB evoluído)"),
                (5, "Top 5 desconto % EV (GB evoluído, agressiva)")]:
    ret, cart = carteira(prev, "desc_ev", n)
    add(nome, f"top{n} equiponderado por (EV est-EV real)/EV real", ret, cart)

ret, cart = carteira(prev, "valor_mercado", 10)
add("Blue chips top10 valor de mercado",
    "top10 equiponderado por valor_mercado do universo a cada corte (proxy)", ret, cart)
add("BOVA11", "benchmark, sem custo", bova)

camp = pd.read_csv(AQUI / "campeao_sem2020_2026-12-21.csv")
for metodo, top in [("Bazin DY>=6% (DY proxy)", 10),
                    ("Ranking cadu 4 indicadores", 20),
                    ("Magic Formula Greenblatt", 10)]:
    r = camp[(camp.metodo == metodo) & (camp.top_n == top)].iloc[0]
    linhas.append({
        "carteira": f"{metodo} top{top}",
        "definicao": "qualidade/renda, campeao_sem2020_2026-12-21.csv",
        "cagr_%": r["cagr_%"], "cagr_sem2020_%": r["cagr_sem2020_%"],
        "excesso_bova_sem2020_pp": r["cagr_sem2020_%"] - 100 * bova_sem,
        "retornos_anuais_%": "", "composicao_por_ano": "",
    })

tab = pd.DataFrame(linhas)
tab.to_csv(AQUI / "excesso_sem2020_top5_top10_qualidade.csv", index=False)
print(tab.drop(columns=["retornos_anuais_%", "composicao_por_ano"]).round(2).to_string(index=False))
for _, r in tab.iterrows():
    if r["composicao_por_ano"]:
        print(r["carteira"], "|", r["composicao_por_ano"])
