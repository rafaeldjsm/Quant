"""PEG variante de Rafael (post Pense Rico) na nossa régua (30/12/2026).

Fórmula dele: log(1 + g * P/L) / log(1 + g), menor melhor, com
g = crescimento exponencial do lucro (cresc_lucro_exp dos escores
TTM salvos, regressão log/asinh sobre 5 exercícios) em fração.
Contra: PEG clássico (P/L)/(100*g), P/L puro, Graham produto
(P/L)*(P/VP), descasamento e consenso 2-de-3 (votos>=2).
Tratamento declarado: P/L negativo (lucro TTM <= 0) excluído de
todos os métodos baseados em P/L; g <= 0 excluído dos dois PEG
(fórmula indefinida/sem sentido); Graham exige patrimônio > 0.
Top10 equiponderado (consenso: todos com votos>=2), custo 25 bps
sobre giro, CAGR geométrico, excesso vs BOVA11 e universo.
Réguas: abril 2020-2026, longa abril 2016-2026 (+pré-2020),
janeiro TTM, média dos 12 meses de entrada, TTM trimestral.
Nada adotado. Uso: ~/workspace/.venv-ml/bin/python analise_ssrn3453295.py
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
CUSTO = 0.0025
METODOS = ("baixa_vol", "mom_residual", "reversao_1m", "combo_desc_baixavol", "descasamento", "consenso")


def preparar(esc, ajustado):
    d=esc.copy()
    # sinais de preço point-in-time calculados no corte
    rets=ajustado.pct_change()
    bova=rets["BOVA11"]
    for idx,row in d.iterrows():
        stock,corte=row["stock"],row["corte"]
        if stock not in ajustado.columns: continue
        r=rets[stock].loc[:corte].dropna().tail(252)
        if len(r)>200: d.at[idx,"baixa_vol"]=r.std()*np.sqrt(252)
        # momentum residual 12-1: resíduo acumulado vs BOVA11
        rr=rets[stock].loc[:corte].dropna().tail(252).iloc[:-21]
        bb=bova.reindex(rr.index).dropna(); rr=rr.reindex(bb.index)
        if len(rr)>180 and bb.var()>0:
            beta=np.cov(rr,bb,ddof=1)[0,1]/bb.var(ddof=1)
            alpha=rr.mean()-beta*bb.mean()
            d.at[idx,"mom_residual"]=alpha*252
        p=ajustado[stock].loc[:corte].dropna()
        if len(p)>22: d.at[idx,"reversao_1m"]=-(p.iloc[-1]/p.iloc[-22]-1)
    # combo ranks dentro do corte
    d["combo_desc_baixavol"]=np.nan
    for corte,g in d.groupby("corte"):
        ok=g.dropna(subset=["descasamento","baixa_vol"])
        if len(ok):
            score=ok["descasamento"].rank(pct=True)+ (1-ok["baixa_vol"].rank(pct=True))
            d.loc[ok.index,"combo_desc_baixavol"]=score
    return d


def preco_em(ajustado, stock, data):
    if stock not in ajustado.columns:
        return np.nan
    s = ajustado[stock].loc[:data].dropna()
    return float(s.iloc[-1]) if len(s) else np.nan


def selecoes(grupo: pd.DataFrame) -> dict[str, list[str]]:
    sel = {}
    sel["baixa_vol"]=grupo.dropna(subset=["baixa_vol"]).nsmallest(10,"baixa_vol")["stock"].tolist()
    for m in ("mom_residual","reversao_1m","combo_desc_baixavol"):
        sel[m]=grupo.dropna(subset=[m]).nlargest(10,m)["stock"].tolist()
    sel["descasamento"] = grupo.dropna(subset=["descasamento"]).nlargest(
        10, "descasamento")["stock"].tolist()
    sel["consenso"] = grupo[grupo["votos"] >= 2]["stock"].tolist()
    sel["universo"] = grupo["stock"].tolist()
    return sel


def serie(esc, ajustado, cortes, fim, periodos_ano):
    linhas, pesos_ant = [], {}
    for i, corte in enumerate(cortes):
        proximo = cortes[i + 1] if i + 1 < len(cortes) else fim
        grupo = esc[esc["corte"] == corte]
        sel = selecoes(grupo)
        linha = {"corte": corte, "proximo": proximo,
                 "n_universo": len(grupo),
                 "n_peg_valido": int(grupo["baixa_vol"].notna().sum()),
                 "n_pl_valido": int(grupo["mom_residual"].notna().sum())}
        for metodo, stocks in sel.items():
            pesos = {s: 1 / len(stocks) for s in stocks} if stocks else {}
            bruto = 0.0
            for stock, peso in pesos.items():
                p0, p1 = (preco_em(ajustado, stock, corte),
                          preco_em(ajustado, stock, proximo))
                if np.isfinite(p0) and np.isfinite(p1) and p0 > 0:
                    bruto += peso * (p1 / p0 - 1)
            ant = pesos_ant.get(metodo, {})
            giro = sum(abs(pesos.get(t, 0) - ant.get(t, 0))
                       for t in set(pesos) | set(ant))
            linha[metodo] = (1 + bruto) * (1 - CUSTO * giro) - 1
            linha[f"giro_{metodo}"] = giro
            linha[f"n_{metodo}"] = len(stocks)
            linha[f"carteira_{metodo}"] = ",".join(stocks)
            pesos_ant[metodo] = pesos
        linha["bova11"] = (preco_em(ajustado, "BOVA11", proximo)
                           / preco_em(ajustado, "BOVA11", corte) - 1)
        linha["giro_bova11"] = np.nan
        linha["n_bova11"] = np.nan
        linhas.append(linha)
    return pd.DataFrame(linhas)


def metricas(ret, coluna, periodos_ano):
    s, bench = ret[coluna], ret["bova11"]
    anos = len(ret) / periodos_ano
    cagr = (1 + s).prod() ** (1 / anos) - 1
    curva = (1 + s).cumprod()
    beta = np.cov(s, bench, ddof=1)[0, 1] / np.var(bench, ddof=1)
    alfa = s.mean() - beta * bench.mean()
    return {"cagr_%": 100 * cagr, "beta_bova": beta,
            "alfa_anual_%": 100 * ((1 + alfa) ** periodos_ano - 1),
            "vol_anual_%": 100 * s.std(ddof=1) * np.sqrt(periodos_ano),
            "drawdown_%": 100 * (curva / curva.cummax() - 1).min(),
            "giro_medio": ret[f"giro_{coluna}"].mean(),
            "n_medio": ret[f"n_{coluna}"].mean()}


def resumir(ret, regime, periodos_ano, extras=None):
    recortes = {"completo": ret, "sem_primeira_perna": ret.iloc[1:]}
    if extras:
        recortes.update(extras(ret))
    linhas = []
    for nome, sub in recortes.items():
        if len(sub) < 2:
            continue
        bova = metricas(sub, "bova11", periodos_ano)["cagr_%"]
        univ = metricas(sub, "universo", periodos_ano)["cagr_%"]
        for metodo in METODOS:
            m = metricas(sub, metodo, periodos_ano)
            linhas.append({"regime": regime, "recorte": nome,
                           "metodo": metodo, "n_pernas": len(sub), **m,
                           "excesso_bova_pp": m["cagr_%"] - bova,
                           "excesso_universo_pp": m["cagr_%"] - univ,
                           "cagr_bova_%": bova, "cagr_universo_%": univ,
                           "cobertura_peg_%": 100 * sub["n_peg_valido"].mean()
                           / sub["n_universo"].mean()})
    return linhas


def grafico(resumo):
    regimes = ["anual_abril_2020_2026", "longa_2016_2026",
               "ttm_trimestral", "ttm_janeiro"]
    rotulos = ["Abril\n2020-26", "Longa abril\n2016-26",
               "TTM trimestral", "Janeiro TTM"]
    fig, eixos = plt.subplots(1, 2, figsize=(14, 5.4),
                              gridspec_kw={"width_ratios": [1.3, 1]})
    x = np.arange(len(regimes))
    for j, recorte in enumerate(("completo", "sem_primeira_perna")):
        for k, metodo in enumerate(METODOS):
            vals = [resumo[(resumo.regime == r) & (resumo.recorte == recorte)
                           & (resumo.metodo == metodo)]
                    ["excesso_bova_pp"].iloc[0] for r in regimes]
            eixos[0].bar(x + (k - 2.5) * 0.13, vals, width=0.13,
                         alpha=1.0 if j == 0 else 0.45,
                         label=f"{metodo} {recorte}")
    eixos[0].axhline(0, color="black", linewidth=0.8)
    eixos[0].set_xticks(x, rotulos, fontsize=8)
    eixos[0].set_ylabel("Excesso vs BOVA11 (p.p./ano)")
    eixos[0].set_title("SSRN 151 estratégias: ideias novas por régua", fontsize=10)
    eixos[0].legend(fontsize=7, ncol=2)
    eixos[0].grid(alpha=0.3, axis="y")
    meses = resumo[resumo.regime.str.startswith("mes_")]
    for metodo in METODOS:
        for recorte, estilo in (("completo", "-"),
                                ("sem_primeira_perna", "--")):
            sub = meses[(meses.metodo == metodo)
                        & (meses.recorte == recorte)].copy()
            sub["mes"] = sub.regime.str[4:].astype(int)
            sub = sub.sort_values("mes")
            eixos[1].plot(sub.mes, sub.excesso_bova_pp, estilo,
                          marker="o", label=f"{metodo} {recorte}")
    eixos[1].axhline(0, color="black", linewidth=0.8)
    eixos[1].set_xticks(range(1, 13),
                        ["jan", "fev", "mar", "abr", "mai", "jun",
                         "jul", "ago", "set", "out", "nov", "dez"])
    eixos[1].set_xlabel("Mês de entrada (corte dia 15)")
    eixos[1].set_title("12 meses de entrada", fontsize=10)
    eixos[1].legend(fontsize=7)
    eixos[1].grid(alpha=0.3)
    fig.suptitle("Baixa vol, momentum residual, reversão 1m, combo")
    fig.text(0.01, 0.01,
             "Premissas: custo 25 bps/giro, CAGR geométrico, escores TTM "
             "point-in-time salvos, preços ajustados,\nP/L<=0 excluído dos "
             "métodos de P/L, g<=0 excluído dos PEG, bruto de IR, "
             "sobrevivência declarada.", fontsize=7.5)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    fig.savefig(AQUI / "analise_ssrn3453295.png", dpi=150)


if __name__ == "__main__":
    _, ajustado, _, _ = pd.read_pickle(AQUI / "ttm_cache" / "precos_ttm.pkl")
    esc = preparar(pd.read_csv(AQUI / "ttm_escores.csv", parse_dates=["corte"]), ajustado)
    esc12 = preparar(pd.read_csv(AQUI / "ttm_12meses_escores.csv", parse_dates=["corte"]), ajustado)
    linhas, series = [], []

    def extras_longa(ret):
        return {"pre2020": ret[ret.corte < "2020-04-15"],
                "sem2020": ret[ret.corte >= "2021-04-15"]}

    abril = [pd.Timestamp(a, 4, 15) for a in range(2016, 2026)]
    ret_longa = serie(esc, ajustado, abril, pd.Timestamp(2026, 4, 15), 1)
    ret_longa.insert(0, "regime", "longa_2016_2026")
    series.append(ret_longa)
    linhas += resumir(ret_longa, "longa_2016_2026", 1, extras_longa)

    ret_anual = serie(esc, ajustado, abril[4:], pd.Timestamp(2026, 4, 15), 1)
    ret_anual.insert(0, "regime", "anual_abril_2020_2026")
    series.append(ret_anual)
    linhas += resumir(ret_anual, "anual_abril_2020_2026", 1)

    cortes_trim = sorted(c for c in esc.corte.unique()
                         if pd.Timestamp(2020, 4, 15) <= c
                         < pd.Timestamp(2026, 4, 15))
    ret_trim = serie(esc, ajustado, cortes_trim,
                     pd.Timestamp(2026, 4, 15), 4)
    ret_trim.insert(0, "regime", "ttm_trimestral")
    series.append(ret_trim)
    linhas += resumir(ret_trim, "ttm_trimestral", 4)

    for mes in range(1, 13):
        sub = esc12[esc12.mes_entrada == mes]
        cortes = [pd.Timestamp(a, mes, 15) for a in range(2020, 2026)]
        ret = serie(sub, ajustado, cortes, pd.Timestamp(2026, mes, 15), 1)
        regime = "ttm_janeiro" if mes == 1 else f"mes_{mes:02d}"
        ret.insert(0, "regime", regime)
        series.append(ret)
        linhas += resumir(ret, regime, 1)
        if mes == 1:
            linhas += resumir(ret, "mes_01", 1)

    resumo = pd.DataFrame(linhas)
    resumo.to_csv(AQUI / "analise_ssrn3453295.csv", index=False)
    pd.concat(series).to_csv(AQUI / "analise_ssrn3453295_serie.csv", index=False)
    grafico(resumo)
    pd.set_option("display.width", 260)
    print(resumo.round(2).to_string(index=False))
