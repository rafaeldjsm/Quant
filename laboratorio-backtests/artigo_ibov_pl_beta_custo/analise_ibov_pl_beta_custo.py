"""P/L, earnings yield, Ibovespa dolarizado, betas, ANOVA, VIX/VaR e Ke.

Fontes declaradas:
- Composição/pesos/P/L atuais: carteira teórica 04/01/2027 via
  dadosdemercado/cotacoeshoje, consulta 02/01/2027 (preços 30/12/2026).
- Histórico fundamentalista: ttm_painel.csv local (CVM por data de entrega,
  preços yfinance corrigidos na auditoria de 21/12/2026). Cobre 48 dos 76
  papéis atuais (56,0% do peso); financeiras fora. Logo a série histórica é
  AMOSTRA não financeira da composição atual, não o Ibovespa oficial, e tem
  viés de sobrevivência/composição atual.
- Preços diários: yfinance (ajustados), ^BVSP, BRL=X, ^VIX.
Premissas CAPM declaradas no CSV de premissas; não são estimativas oficiais.
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats

BASE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(BASE)

# ticker: (peso %, P/L atual ou nan, setor amplo)
IBOV: dict[str, tuple[float, float, str]] = {
 "ITUB4":(9.07,9.3,"Financeiro"),"VALE3":(8.59,109.7,"Materiais"),
 "PETR4":(7.94,3.8,"Energia"),"PETR3":(4.96,4.3,"Energia"),
 "AXIA3":(4.85,7.0,"Utilidade pública"),"SBSP3":(4.20,13.5,"Utilidade pública"),
 "EMBJ3":(3.53,41.1,"Industrial"),"ITSA4":(3.33,7.7,"Financeiro"),
 "B3SA3":(3.29,13.7,"Financeiro"),"BBDC4":(3.08,6.1,"Financeiro"),
 "WEGE3":(2.98,31.6,"Industrial"),"BPAC11":(2.82,11.2,"Financeiro"),
 "ABEV3":(2.62,14.8,"Consumo"),"ENEV3":(2.23,59.4,"Utilidade pública"),
 "CPLE3":(1.95,13.2,"Utilidade pública"),"PRIO3":(1.90,7.7,"Energia"),
 "EQTL3":(1.86,35.1,"Utilidade pública"),"BBAS3":(1.81,6.7,"Financeiro"),
 "VBBR3":(1.66,5.7,"Energia"),"RDOR3":(1.65,18.0,"Saúde"),
 "UGPA3":(1.52,6.9,"Energia"),"GGBR4":(1.36,18.5,"Materiais"),
 "SUZB3":(1.28,7.4,"Materiais"),"RENT3":(1.18,7.4,"Industrial"),
 "VIVT3":(1.09,16.1,"Comunicação"),"BBSE3":(1.00,7.9,"Financeiro"),
 "RAIL3":(0.97,23.9,"Industrial"),"CSMG3":(0.93,17.0,"Utilidade pública"),
 "RADL3":(0.90,21.6,"Consumo"),"CMIG4":(0.86,5.7,"Utilidade pública"),
 "BBDC3":(0.82,5.7,"Financeiro"),"ENGI11":(0.76,13.8,"Utilidade pública"),
 "TIMS3":(0.73,np.nan,"Comunicação"),"TOTS3":(0.70,12.9,"Tecnologia"),
 "MOTV3":(0.69,5.3,"Industrial"),"MBRF3":(0.63,57.4,"Consumo"),
 "ASAI3":(0.62,11.7,"Consumo"),"ALOS3":(0.57,12.6,"Imobiliário"),
 "ISAE4":(0.52,6.2,"Utilidade pública"),"EGIE3":(0.50,9.5,"Utilidade pública"),
 "SMFT3":(0.50,16.4,"Consumo"),"CXSE3":(0.49,12.6,"Financeiro"),
 "KLBN11":(0.48,36.8,"Materiais"),"SANB11":(0.42,7.3,"Financeiro"),
 "FLRY3":(0.42,15.3,"Saúde"),"GOAU4":(0.41,15.7,"Materiais"),
 "MULT3":(0.39,9.2,"Imobiliário"),"TAEE11":(0.37,8.2,"Utilidade pública"),
 "LREN3":(0.36,5.9,"Consumo"),"CPFE3":(0.35,8.3,"Utilidade pública"),
 "CMIN3":(0.33,20.8,"Materiais"),"CSAN3":(0.32,np.nan,"Energia"),
 "PSSA3":(0.31,7.1,"Financeiro"),"HYPE3":(0.28,8.6,"Saúde"),
 "CYRE3":(0.22,4.4,"Imobiliário"),"IGTI11":(0.22,7.1,"Imobiliário"),
 "CURY3":(0.18,7.1,"Imobiliário"),"AURE3":(0.16,np.nan,"Utilidade pública"),
 "BRAP4":(0.16,18.9,"Materiais"),"COGN3":(0.14,7.4,"Consumo"),
 "MGLU3":(0.14,np.nan,"Consumo"),"NATU3":(0.14,np.nan,"Consumo"),
 "BRAV3":(0.13,np.nan,"Energia"),"DIRR3":(0.12,5.6,"Imobiliário"),
 "YDUQ3":(0.11,20.5,"Consumo"),"USIM5":(0.10,4.0,"Materiais"),
 "CSNA3":(0.10,np.nan,"Materiais"),"POMO4":(0.10,3.6,"Industrial"),
 "TEND3":(0.08,3.8,"Imobiliário"),"AZZA3":(0.08,8.9,"Consumo"),
 "MRVE3":(0.08,np.nan,"Imobiliário"),"VIVA3":(0.08,6.5,"Consumo"),
 "BEEF3":(0.07,np.nan,"Consumo"),"VAMO3":(0.06,8.2,"Industrial"),
 "CEAB3":(0.06,3.2,"Consumo"),"HAPV3":(0.06,np.nan,"Saúde"),
}
SELIC = 0.1375          # meta dez/2026
ERP_LOCAL = 0.055       # premissa ilustrativa
RF_US, ERP_US, RISCO_BR, DIF_INFL = 0.045, 0.050, 0.020, 0.025


def baixar_precos() -> pd.DataFrame:
    """Preços ajustados diários 2015-2026, com cache local em CSV."""
    cache = os.path.join(BASE, "precos_diarios.csv")
    if os.path.exists(cache):
        return pd.read_csv(cache, parse_dates=["Date"], index_col="Date")
    import yfinance as yf
    tickers = [t + ".SA" for t in IBOV] + ["^BVSP", "BRL=X", "^VIX"]
    px = yf.download(tickers, start="2015-01-01", end="2027-01-01",
                     auto_adjust=True, progress=False)["Close"]
    px.columns = [c.replace(".SA", "") for c in px.columns]
    px.to_csv(cache)
    return px


def serie_pl() -> pd.DataFrame:
    """P/L agregado vs média simples, amostra painel ∩ Ibovespa atual."""
    p = pd.read_csv(os.path.join(LAB, "ttm_painel.csv"),
                    usecols=["stock", "corte", "valor_mercado", "lucro_ttm"])
    p = p[p.stock.isin(IBOV)].dropna(subset=["valor_mercado", "lucro_ttm"])
    p["pl"] = p.valor_mercado / p.lucro_ttm
    linhas = []
    for corte, g in p.groupby("corte"):
        pos = g[g.lucro_ttm > 0]
        linhas.append({
            "corte": corte, "n": len(g), "n_lucro_positivo": len(pos),
            "pl_agregado": g.valor_mercado.sum() / g.lucro_ttm.sum(),
            "pl_agregado_so_positivos":
                pos.valor_mercado.sum() / pos.lucro_ttm.sum(),
            "pl_media_simples_positivos": pos.pl.mean(),
            "pl_mediana_positivos": pos.pl.median(),
            "pl_harmonico_ponderado_vm":
                pos.valor_mercado.sum() / pos.lucro_ttm.sum(),
            "ey_agregado_pct": 100 * g.lucro_ttm.sum() / g.valor_mercado.sum(),
            "vm_bi": g.valor_mercado.sum() / 1e9,
            "lucro_ttm_bi": g.lucro_ttm.sum() / 1e9,
        })
    return pd.DataFrame(linhas)


def betas(px: pd.DataFrame) -> pd.DataFrame:
    """Beta semanal 5 anos vs Ibovespa, com erro padrão e R² (OLS)."""
    sem = px.resample("W-FRI").last()
    ret = np.log(sem / sem.shift(1))
    mkt = ret["^BVSP"]
    linhas = []
    for t, (peso, pl, setor) in IBOV.items():
        d = pd.concat([ret[t], mkt], axis=1).dropna()
        d = d[d.index >= "2022-01-01"]
        if len(d) < 100:
            linhas.append({"ticker": t, "peso_pct": peso, "pl_atual": pl,
                           "setor": setor, "n_semanas": len(d)})
            continue
        y, x = d.iloc[:, 0].values, d.iloc[:, 1].values
        X = np.column_stack([np.ones(len(x)), x])
        coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ coef
        s2 = (resid @ resid) / (len(x) - 2)
        cov = s2 * np.linalg.inv(X.T @ X)
        linhas.append({
            "ticker": t, "peso_pct": peso, "pl_atual": pl, "setor": setor,
            "n_semanas": len(d), "alfa_semanal": coef[0], "beta": coef[1],
            "beta_erro_padrao": np.sqrt(cov[1, 1]),
            "beta_ic95_inf": coef[1] - 1.96 * np.sqrt(cov[1, 1]),
            "beta_ic95_sup": coef[1] + 1.96 * np.sqrt(cov[1, 1]),
            "r2": 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean())),
            "vol_residual_anual_pct": 100 * resid.std(ddof=1) * np.sqrt(52),
            "vol_total_anual_pct": 100 * y.std(ddof=1) * np.sqrt(52),
            "correlacao_ibov": np.corrcoef(x, y)[0, 1],
        })
    b = pd.DataFrame(linhas)
    b["ke_local_pct"] = 100 * (SELIC + b.beta * ERP_LOCAL)
    ke_usd = RF_US + b.beta * ERP_US + RISCO_BR
    b["ke_assaf_usd_pct"] = 100 * ke_usd
    b["ke_assaf_brl_pct"] = 100 * ((1 + ke_usd) * (1 + DIF_INFL) - 1)
    return b


def anova(df: pd.DataFrame, col: str) -> dict:
    """ANOVA de uma via + Kruskal-Wallis + eta² por setor (n>=3)."""
    grupos = [g[col].dropna().values for _, g in df.groupby("setor")
              if g[col].notna().sum() >= 3]
    todos = np.concatenate(grupos)
    ss_tot = ((todos - todos.mean()) ** 2).sum()
    ss_entre = sum(len(g) * (g.mean() - todos.mean()) ** 2 for g in grupos)
    f, pf = stats.f_oneway(*grupos)
    h, ph = stats.kruskal(*grupos)
    return {"variavel": col, "n": len(todos), "n_setores": len(grupos),
            "eta2_entre_setores": ss_entre / ss_tot, "F": f, "p_anova": pf,
            "H_kruskal": h, "p_kruskal": ph}


def main() -> None:
    px = baixar_precos()
    pl = serie_pl()
    b = betas(px)
    pl.to_csv(os.path.join(BASE, "pl_historico_amostra.csv"), index=False)
    b.to_csv(os.path.join(BASE, "betas_ke_por_empresa.csv"), index=False)

    # Ibovespa dolarizado e VaR/VIX
    idx = px[["^BVSP", "BRL=X", "^VIX"]].dropna(subset=["^BVSP", "BRL=X"])
    idx["ibov_usd"] = idx["^BVSP"] / idx["BRL=X"]
    mensal = idx.resample("ME").last()
    mensal.to_csv(os.path.join(BASE, "ibov_dolarizado_mensal.csv"))
    ret_d = np.log(idx["^BVSP"] / idx["^BVSP"].shift(1)).dropna()
    var = []
    for anos in (1, 5, 10):
        r = ret_d[ret_d.index >= ret_d.index.max() - pd.DateOffset(years=anos)]
        for conf in (0.95, 0.99):
            q = r.quantile(1 - conf)
            var.append({"janela_anos": anos, "confianca": conf,
                        "var_1dia_pct": -100 * q,
                        "expected_shortfall_1dia_pct":
                            -100 * r[r <= q].mean(),
                        "vol_realizada_anual_pct":
                            100 * r.std() * np.sqrt(252)})
    pd.DataFrame(var).to_csv(os.path.join(BASE, "var_ibov.csv"), index=False)

    anovas = pd.DataFrame([anova(b, "beta"),
                           anova(b.assign(log_pl=np.log(b.pl_atual)), "log_pl")])
    anovas.to_csv(os.path.join(BASE, "anova_setores.csv"), index=False)
    b.groupby("setor").agg(n=("ticker", "count"), peso=("peso_pct", "sum"),
                           beta_mediano=("beta", "median"),
                           beta_media=("beta", "mean"),
                           beta_dp=("beta", "std"),
                           pl_mediano=("pl_atual", "median"),
                           ke_local_mediano=("ke_local_pct", "median"),
                           ke_assaf_brl_mediano=("ke_assaf_brl_pct", "median")
                           ).to_csv(os.path.join(BASE, "resumo_setores.csv"))

    # Gráficos
    plt.rcParams.update({"figure.figsize": (10, 5.5), "axes.grid": True,
                         "grid.alpha": .3})
    fig, ax = plt.subplots()
    x = pd.to_datetime(pl.corte)
    ax.plot(x, pl.pl_agregado, marker="o", label="Agregado ΣVM/Σlucro")
    ax.plot(x, pl.pl_media_simples_positivos, marker="s",
            label="Média simples dos P/L > 0")
    ax.plot(x, pl.pl_mediana_positivos, marker="^", label="Mediana P/L > 0")
    ax.set_title("P/L da amostra não financeira do Ibovespa atual (48 papéis)\n"
                 "composição atual, sobrevivência declarada")
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(BASE, "pl_historico.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots()
    vals = b.pl_atual.dropna()
    ax.hist(vals[vals <= 60], bins=18)
    ax.axvline(vals.median(), color="r", label=f"mediana {vals.median():.1f}x")
    ax.set_title("Distribuição do P/L atual dos 76 papéis (corte em 60x;\n"
                 "VALE3 109,7x fora do eixo)")
    ax.set_xlabel("P/L"); ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(BASE, "pl_distribuicao.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots()
    base = mensal[mensal.index >= "2016-01-01"]
    ax.plot(base.index, 100 * base["^BVSP"] / base["^BVSP"].iloc[0],
            label="Ibovespa em R$ (base 100)")
    ax.plot(base.index, 100 * base.ibov_usd / base.ibov_usd.iloc[0],
            label="Ibovespa em US$ (base 100)")
    ax.set_title("Ibovespa em reais e em dólares, desde 2016")
    ax.legend(); fig.tight_layout()
    fig.savefig(os.path.join(BASE, "ibov_dolarizado.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots()
    ax.errorbar(b.beta, b.r2, xerr=1.96 * b.beta_erro_padrao, fmt="o", ms=4,
                alpha=.7)
    for _, r in b.nlargest(6, "peso_pct").iterrows():
        ax.annotate(r.ticker, (r.beta, r.r2), fontsize=8)
    ax.axvline(1, color="r", ls="--")
    ax.set_xlabel("Beta semanal 5 anos (±IC95%)"); ax.set_ylabel("R² da regressão")
    ax.set_title("Beta é estimativa: precisão e poder explicativo variam")
    fig.tight_layout()
    fig.savefig(os.path.join(BASE, "beta_scatter.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 6))
    dados = [g.beta.dropna().values for _, g in b.groupby("setor")
             if g.beta.notna().sum() >= 3]
    rotulos = [s for s, g in b.groupby("setor") if g.beta.notna().sum() >= 3]
    ax.boxplot(dados, tick_labels=rotulos)
    ax.axhline(1, color="r", ls="--"); plt.setp(ax.get_xticklabels(), rotation=30)
    ax.set_title("Distribuição do beta por setor")
    fig.tight_layout()
    fig.savefig(os.path.join(BASE, "beta_setores.png"), dpi=150); plt.close(fig)

    fig, ax1 = plt.subplots()
    v = idx[idx.index >= "2016-01-01"]
    vol21 = ret_d.rolling(21).std() * np.sqrt(252) * 100
    ax1.plot(v.index, v["^VIX"], label="VIX (S&P 500, implícita)", alpha=.8)
    ax1.plot(vol21.index, vol21, label="Vol. realizada Ibovespa 21d", alpha=.8)
    ax1.set_title("Medo: VIX americano e volatilidade realizada do Ibovespa\n"
                  "(sem IVol-BR oficial da B3; proxy declarada)")
    ax1.legend(); fig.tight_layout()
    fig.savefig(os.path.join(BASE, "vix_vol.png"), dpi=150); plt.close(fig)

    fig, ax = plt.subplots()
    ax.hist(b.ke_local_pct.dropna(), bins=16, alpha=.6, label="Ke local (Selic+β·5,5%)")
    ax.hist(b.ke_assaf_brl_pct.dropna(), bins=16, alpha=.6,
            label="Ke Assaf convertido a R$")
    ax.axvline(100 * SELIC, color="r", ls="--", label="Selic 13,75%")
    ax.set_xlabel("Ke (% ao ano)"); ax.legend()
    ax.set_title("Distribuição do custo de capital próprio (premissas declaradas)")
    fig.tight_layout()
    fig.savefig(os.path.join(BASE, "ke_distribuicao.png"), dpi=150); plt.close(fig)

    print(pl.tail(3).to_string())
    print(b[["beta", "beta_erro_padrao", "r2", "ke_local_pct",
             "ke_assaf_brl_pct"]].describe().to_string())
    print(anovas.to_string())
    print(pd.DataFrame(var).to_string())
    print("IBOV 2016->2026 R$ x", base["^BVSP"].iloc[-1] / base["^BVSP"].iloc[0],
          "US$ x", base.ibov_usd.iloc[-1] / base.ibov_usd.iloc[0],
          "cambio", base["BRL=X"].iloc[0], base["BRL=X"].iloc[-1])


if __name__ == "__main__":
    main()
