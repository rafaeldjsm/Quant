"""Teste isolado skfolio: pesos por medidas de baixa vs peso igual, 7 papeis consenso.
Rebalanceamento anual: estima pesos nos 252 pregoes anteriores, avalia no ano seguinte.
Sem dinheiro real, sem tocar paper/pre-registros."""
import numpy as np, pandas as pd, yfinance as yf, skfolio
from skfolio import RiskMeasure
from skfolio.optimization import MeanRisk, ObjectiveFunction

TICKERS = ["ALLD3","RIAA3","CASH3","HAPV3","MGLU3","CSED3","TASA4"]
MEASURES = {"CVaR": RiskMeasure.CVAR, "CDaR": RiskMeasure.CDAR,
            "MaxDrawdown": RiskMeasure.MAX_DRAWDOWN, "SemiDeviation": RiskMeasure.SEMI_DEVIATION,
            "EDaR": RiskMeasure.EDAR, "AverageDrawdown": RiskMeasure.AVERAGE_DRAWDOWN}
COST = 0.0025  # 25 bps sobre giro

px = yf.download([t+".SA" for t in TICKERS]+["BOVA11.SA"], start="2021-01-01", end="2026-12-31",
                 auto_adjust=True, progress=False)["Close"]
px.columns = [c.replace(".SA","") for c in px.columns]
px = px.dropna(subset=TICKERS)  # primeiro pregao com os 7
print("precos:", px.index.min().date(), px.index.max().date(), len(px))
rets = px.pct_change().dropna()
bench = rets["BOVA11"]; R = rets[TICKERS]

# anos de avaliacao: primeiro ano completo apos 252 pregoes de estimacao
years = [y for y in range(2023, 2027)]
strategies = {k: [] for k in list(MEASURES)+["PesoIgual"]}
weights_rows = []
prev_w = {k: np.zeros(7) for k in strategies}
for y in years:
    eval_idx = R.index[R.index.year == y]
    if len(eval_idx) == 0: continue
    train = R.loc[R.index < eval_idx[0]].tail(252)
    assert len(train) == 252, (y, len(train))
    for name, meas in MEASURES.items():
        model = MeanRisk(risk_measure=meas, objective_function=ObjectiveFunction.MINIMIZE_RISK, solver="ECOS")
        model.fit(train)
        w = np.asarray(model.weights_, dtype=float)
        w = np.clip(w, 0, None); w = w / w.sum()
        weights_rows.append({"ano_avaliacao": y, "medida": name, **dict(zip(TICKERS, w.round(4)))})
        turn = np.abs(w - prev_w[name]).sum() / 2 if prev_w[name].sum() > 0 else 1.0
        daily = R.loc[eval_idx].values @ w
        daily[0] -= COST * turn
        strategies[name].append(pd.Series(daily, index=eval_idx))
        prev_w[name] = w
    w = np.repeat(1/7, 7)
    weights_rows.append({"ano_avaliacao": y, "medida": "PesoIgual", **dict(zip(TICKERS, w.round(4)))})
    turn = np.abs(w - prev_w["PesoIgual"]).sum() / 2 if prev_w["PesoIgual"].sum() > 0 else 1.0
    daily = R.loc[eval_idx].values @ w; daily[0] -= COST * turn
    strategies["PesoIgual"].append(pd.Series(daily, index=eval_idx)); prev_w["PesoIgual"] = w

series = {k: pd.concat(v) for k, v in strategies.items()}
b = bench.loc[series["PesoIgual"].index]

def stats(s):
    yrs = len(s) / 252
    cagr = (1 + s).prod() ** (1 / yrs) - 1
    vol = s.std() * np.sqrt(252)
    cum = (1 + s).cumprod(); mdd = (cum / cum.cummax() - 1).min()
    sharpe_cash = ((s - 0.10/252).mean() * 252) / vol if vol else np.nan
    return cagr, vol, mdd, sharpe_cash

rows = []
bcagr = stats(b)[0]; ecagr = stats(series["PesoIgual"])[0]
for k, s in series.items():
    c, v, m, sh = stats(s)
    rows.append({"estrategia": k, "CAGR": c, "excesso_vs_BOVA11_pp": (c-bcagr)*100,
                 "excesso_vs_PesoIgual_pp": (c-ecagr)*100, "vol": v, "maxDD": m, "Sharpe_sobre_caixa10": sh})
rows.append({"estrategia": "BOVA11 (benchmark)", "CAGR": bcagr, "excesso_vs_BOVA11_pp": 0,
             "excesso_vs_PesoIgual_pp": (bcagr-ecagr)*100, "vol": stats(b)[1], "maxDD": stats(b)[2],
             "Sharpe_sobre_caixa10": stats(b)[3]})
res = pd.DataFrame(rows); wdf = pd.DataFrame(weights_rows)
print("skfolio", skfolio.__version__, "| periodo avaliacao", series["PesoIgual"].index.min().date(),
      series["PesoIgual"].index.max().date(), len(b), "pregoes")
print(res.round(4).to_string(index=False)); print(wdf.to_string(index=False))
res.to_csv("resultado_skfolio.csv", index=False); wdf.to_csv("pesos_skfolio.csv", index=False)
px.to_csv("precos_usados.csv")
