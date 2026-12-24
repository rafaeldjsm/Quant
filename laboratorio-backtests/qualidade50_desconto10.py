"""Qualidade primeiro, desconto depois (pedido registrado, 23/12/2026).

A cada corte de abril 2020-2025: 50 melhores em qualidade pelo
checklist Status Invest de 12 votos (votos salvos por
qualidade_statusinvest_corrigido.py; desempate por earnings
yield, como no teste original) e, dentre essas 50, as 10 com
maior desconto percentual de EV pelo GB evoluído
(DY + dívida bruta/patrimônio, o seletor do paper).

Desconto de EV recuperado por identidade exata das previsões
walk-forward corrigidas, como em regua_ev_vs_equity_2026-12-21.py:
desconto_EV = desconto_equity * valor_mercado / EV real.

Mesma régua: top 10 equiponderado, custo de 25 bps sobre o giro,
CAGR geométrico, excesso vs BOVA11 e vs universo, com e sem 2020.
Referências recalculadas no mesmo código: top 10 EV sem filtro e
qualidade pura top 10. Variante: eleitas+DCF OLS como seletor.

Ressalva estrutural: o universo tem 35 empresas em 2020 e 43 em
2021, logo o corte de 50 não filtra nada nesses anos; só morde
de 2022 em diante (56, 52, 57 e 62 empresas).

Corte 2026: votos recalculados com a mesma função do checklist
sobre o painel corrigido + corte_2026_corrigido.csv; desconto de
equity evoluído de selecao_2026_corrigido.csv convertido a EV.

Uso: ~/workspace/.venv-ml/bin/python qualidade50_desconto10.py
"""
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
CUSTO = 0.0025


def cagr(s: pd.Series) -> float:
    """CAGR geométrico de retornos anuais."""
    return float((1 + s).prod() ** (1 / len(s)) - 1)


def retorno_carteira(escolhas: dict[int, pd.DataFrame]) -> pd.Series:
    """Retorno anual equiponderado líquido de custo de giro."""
    retornos, pesos_ant = {}, {}
    for ano in sorted(escolhas):
        g = escolhas[ano]
        pesos = {t: 1 / len(g) for t in g["stock"]}
        giro = sum(abs(pesos.get(t, 0) - pesos_ant.get(t, 0))
                   for t in set(pesos) | set(pesos_ant))
        retornos[ano] = (1 + g["retorno_12m"].mean()) * (1 - CUSTO * giro) - 1
        pesos_ant = pesos
    return pd.Series(retornos)


def votos_checklist(r: pd.Series, historico: pd.DataFrame) -> int:
    """12 votos do checklist, réplica de qualidade_statusinvest."""
    h = historico[(historico["stock"] == r["stock"])
                  & (historico["ano"] < r["ano"])].sort_values("ano").tail(5)
    votos = [
        len(h) >= 4 and (h["lucro"] > 0).all(),
        len(h) >= 4 and h["lucro"].iloc[-1] > h["lucro"].iloc[0] > 0,
        len(h) >= 4 and h["receita"].iloc[-1] > h["receita"].iloc[0],
        r["roe"] > 0.15,
        r["roc"] > 0.10,
        r["mrg_ebit"] > 0.10,
        0 <= r["div_liq_ebit"] < 3,
        r["ativo_circ"] / max(r["passivo_circ"], 1) > 1.5,
        0 < r["pl"] < 15,
        0 < r["valor_mercado"] / max(r["patrimonio"], 1) < 2,
        r["valor_mercado"] > 5e8,
        r["liquidez"] > 1e6,
    ]
    return int(sum(bool(v) for v in votos))


# --- dados 2020-2025 -------------------------------------------------
prev = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
votos = pd.read_csv(AQUI / "qualidade_statusinvest_corrigido_votos.csv")
dados = prev.merge(votos[["ano", "stock", "votos"]], on=["ano", "stock"],
                   how="inner")
assert len(dados) == len(prev), "merge votos x previsões perdeu linhas"
for nome, coluna in [("gb_evoluido", "desconto_gb_dy_divpat"),
                     ("eleitas_ols", "desconto_eleitas_dcf_ols")]:
    dados[f"desc_ev_{nome}"] = (dados[coluna] * dados["valor_mercado"]
                                / dados["ev"])
print("universo por ano:", dados.groupby("ano").size().to_dict())

bova = dados.groupby("ano")["retorno_bova11"].first()
universo = dados.groupby("ano")["retorno_12m"].mean()
print(f"BOVA11 {cagr(bova):.2%} completo, {cagr(bova.loc[2021:]):.2%} sem 2020"
      f" | universo {cagr(universo):.2%}, {cagr(universo.loc[2021:]):.2%}")


def top_qualidade(grupo: pd.DataFrame, n: int) -> pd.DataFrame:
    return grupo.sort_values(["votos", "earnings_yield"],
                             ascending=False).head(n)


def montar(filtro_qualidade: int | None, coluna_desconto: str | None,
           n_final: int = 10) -> dict[int, pd.DataFrame]:
    escolhas = {}
    for ano, grupo in dados.groupby("ano"):
        pool = (top_qualidade(grupo, filtro_qualidade)
                if filtro_qualidade else grupo)
        if coluna_desconto:
            pool = pool.nlargest(n_final, coluna_desconto)
        else:
            pool = top_qualidade(pool, n_final)
        escolhas[ano] = pool
    return escolhas


carteiras = {
    "qualidade50_desconto10_gb_evoluido_ev": montar(50, "desc_ev_gb_evoluido"),
    "qualidade50_desconto10_eleitas_ols_ev": montar(50, "desc_ev_eleitas_ols"),
    "top10_ev_sem_filtro_referencia": montar(None, "desc_ev_gb_evoluido"),
    "qualidade_pura_top10_referencia": montar(None, None),
    "eleitas_ols_ev_sem_filtro_referencia": montar(None, "desc_ev_eleitas_ols"),
}

resumo = []
for nome, escolhas in carteiras.items():
    ret = retorno_carteira(escolhas)
    sem = ret.loc[2021:]
    resumo.append({
        "carteira": nome,
        "cagr_%": 100 * cagr(ret),
        "cagr_sem2020_%": 100 * cagr(sem),
        "excesso_bova_pp": 100 * (cagr(ret) - cagr(bova)),
        "excesso_bova_sem2020_pp": 100 * (cagr(sem) - cagr(bova.loc[2021:])),
        "excesso_universo_pp": 100 * (cagr(ret) - cagr(universo)),
        "excesso_universo_sem2020_pp": 100 * (cagr(sem)
                                              - cagr(universo.loc[2021:])),
        "retornos_anuais_%": ";".join(f"{a}:{100*r:.1f}"
                                      for a, r in ret.items()),
        "top10_por_ano": " | ".join(
            f"{ano}:" + ",".join(g.sort_values(
                "desc_ev_gb_evoluido", ascending=False)["stock"]
                if "desc_ev_gb_evoluido" in g else g["stock"])
            for ano, g in sorted(escolhas.items())),
    })
    print(f"{nome}: CAGR {cagr(ret):.2%} sem2020 {cagr(sem):.2%} "
          f"exc {100*(cagr(ret)-cagr(bova)):+.2f} / "
          f"{100*(cagr(sem)-cagr(bova.loc[2021:])):+.2f} p.p.")

# --- corte 2026 ------------------------------------------------------
painel = pd.read_csv(NB / "painel_valor_intrinseco_corrigido.csv")
corte = pd.read_csv(NB / "corte_2026_corrigido.csv")
sel = pd.read_csv(AQUI / "selecao_2026_corrigido.csv")
sel = sel[sel["painel"] == "corrigido"][["stock", "desconto_evoluido"]]
corte = corte.merge(sel, on="stock", how="left")
corte["votos"] = [votos_checklist(r, painel) for _, r in corte.iterrows()]
corte["desc_ev"] = corte["desconto_evoluido"] * corte["valor_mercado"] / corte["ev"]
corte["earnings_yield"] = corte["lucro"] / corte["valor_mercado"]
pool50 = top_qualidade(corte, 50)
top10_2026 = pool50.nlargest(10, "desc_ev").sort_values(
    "desc_ev", ascending=False)
print("\nCorte 2026, qualidade50 -> desconto10 (GB evoluído, EV):")
print(top10_2026[["stock", "votos", "desc_ev"]].to_string(index=False))
print("Fora do pool de qualidade entre o top10 EV sem filtro:",
      [t for t in corte.nlargest(10, "desc_ev")["stock"]
       if t not in set(pool50["stock"])])

resumo.append({
    "carteira": "corte_2026_qualidade50_desconto10",
    "top10_por_ano": "2026:" + ",".join(
        f"{r.stock}(v{int(r.votos)},{100*r.desc_ev:.0f}%)"
        for r in top10_2026.itertuples()),
})
pd.DataFrame(resumo).to_csv(AQUI / "qualidade50_desconto10.csv", index=False)
print("\nsalvo qualidade50_desconto10.csv")
