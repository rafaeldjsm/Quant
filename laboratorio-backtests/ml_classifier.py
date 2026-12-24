#!/usr/bin/env python3
"""
Classificador de entradas (regressão logística e amigos) — sem dinheiro real.

Ideia: em vez de regra fixa ("compre se RSI < 30"), treinar um classificador
que estima P(retorno futuro > hurdle | indicadores de hoje) e só entrar
quando a probabilidade passa de um limiar.

Desenho anti-vazamento (leakage), que é onde esse tipo de artigo costuma errar:
- features usam só dados até t; o rótulo usa o retorno de t até t+horizonte;
- walk-forward expansivo: treina no passado, testa no ano seguinte;
- purga: as últimas `horizonte` linhas do treino são descartadas, porque o
  rótulo delas "enxerga" o período de teste;
- padronização (StandardScaler) ajustada só no treino, via Pipeline;
- métricas de classificação fora da amostra (AUC, precisão) E métricas de
  trading com custos, comparadas a buy & hold no mesmo período;
- limiar com hysteresis (entra >= 0,55, sai < 0,45) para não girar todo dia.

Fundamentalistas ficam para uma v2 com ações individuais: exigem dados
point-in-time (o que era conhecido na data, sem revisão posterior nem
vazamento de balanço ainda não publicado). Para BOVA11, só técnicos.

Uso:
    pip install scikit-learn yfinance
    python ml_classifier.py --ticker BOVA11.SA --cash-annual 0.10
    python ml_classifier.py --demo
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backtest_lab import (
    Params,
    combined_signal,
    efficiency_ratio,
    load_csv,
    metrics,
    run_backtest,
    synthetic_series,
)

HORIZON = 5            # rótulo: retorno dos próximos 5 pregões
HURDLE = 0.002         # precisa superar +0,20% em 5 dias (~caixa + custos)
ENTER, EXIT = 0.55, 0.45


def build_features(close: pd.Series, volume: pd.Series | None = None) -> pd.DataFrame:
    ret = close.pct_change()
    sma20, sma100 = close.rolling(20).mean(), close.rolling(100).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + gain / loss.replace(0, np.nan))
    ema12, ema26 = close.ewm(span=12, adjust=False).mean(), close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_hist = macd - macd.ewm(span=9, adjust=False).mean()
    vol20 = ret.rolling(20).std()
    feats = pd.DataFrame(
        {
            "ret_1d": ret,
            "ret_5d": close.pct_change(5),
            "ret_20d": close.pct_change(20),
            "ret_60d": close.pct_change(60),
            "dist_sma20": close / sma20 - 1,
            "dist_sma100": close / sma100 - 1,
            "sma20_sma100": sma20 / sma100 - 1,
            "rsi14": rsi / 100.0,
            "macd_hist_norm": macd_hist / close,
            "vol20": vol20,
            "vol_ratio": vol20 / ret.rolling(60).std(),
            "zscore20": (close - sma20) / close.rolling(20).std(),
            "efficiency_ratio20": efficiency_ratio(close, 20),
            "drawdown_252": close / close.rolling(252).max() - 1,
        },
        index=close.index,
    )
    if volume is not None:
        feats["volume_ratio20"] = volume / volume.rolling(20).mean()
    return feats


def make_models() -> dict:
    return {
        "logistica_C0.1": make_pipeline(
            StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)
        ),
        "logistica_C1": make_pipeline(
            StandardScaler(), LogisticRegression(C=1.0, max_iter=1000)
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=3, min_samples_leaf=20,
            random_state=42, n_jobs=-1,
        ),
        "grad_boosting": HistGradientBoostingClassifier(
            max_depth=2, learning_rate=0.05, max_iter=200, random_state=42
        ),
    }


def hysteresis_signal(prob: pd.Series, enter: float = ENTER, exit_: float = EXIT) -> pd.Series:
    pos, holding = [], False
    for p in prob:
        if not holding and p >= enter:
            holding = True
        elif holding and p < exit_:
            holding = False
        pos.append(1.0 if holding else 0.0)
    return pd.Series(pos, index=prob.index)


def walk_forward_ml(close: pd.Series, volume: pd.Series | None = None,
                    horizon: int = HORIZON, hurdle: float = HURDLE,
                    min_train_years: int = 3, test_years: int = 1) -> dict:
    feats = build_features(close, volume)
    future_ret = close.shift(-horizon) / close - 1
    y = (future_ret > hurdle).astype(float)
    data = feats.copy()
    data["y"] = y
    data["future_ret"] = future_ret
    data = data.dropna()

    train_n, test_n = min_train_years * 252, test_years * 252
    models = make_models()
    probs = {name: pd.Series(np.nan, index=data.index) for name in models}
    folds, last_coefs = [], None
    start = train_n
    while start < len(data):
        test_idx = data.index[start:start + test_n]
        if len(test_idx) < 60:
            break
        # purga: rótulos do treino não podem alcançar o período de teste
        train = data.iloc[:start - horizon]
        test = data.iloc[start:start + test_n]
        fold = {"teste_inicio": test_idx[0].date(), "teste_fim": test_idx[-1].date(),
                "n_treino": len(train), "taxa_base_teste_%": round(100 * test["y"].mean(), 1)}
        for name, model in models.items():
            model.fit(train[feats.columns], train["y"])
            p = model.predict_proba(test[feats.columns])[:, 1]
            probs[name].loc[test_idx] = p
            fold[f"auc_{name}"] = round(roc_auc_score(test["y"], p), 3) \
                if test["y"].nunique() == 2 else np.nan
            if name == "logistica_C0.1":
                last_coefs = pd.Series(
                    model[-1].coef_[0], index=feats.columns
                ).sort_values(key=abs, ascending=False)
        folds.append(fold)
        start += test_n

    oos = data.loc[probs["logistica_C0.1"].dropna().index]
    return {"data": data, "oos": oos, "probs": probs,
            "folds": pd.DataFrame(folds), "coefs": last_coefs,
            "feature_cols": list(feats.columns)}


def evaluate(close: pd.Series, result_wf: dict, cost_bps: float,
             cash_annual: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    oos_index = result_wf["oos"].index
    # preços desde um pouco antes do OOS para aquecer indicadores da combinada
    warm_start = close.index.get_loc(oos_index[0]) - 200
    close_warm = close.iloc[warm_start:]
    rows, class_rows = {}, {}
    y_true = result_wf["oos"]["y"]
    for name, prob in result_wf["probs"].items():
        p = prob.loc[oos_index]
        signal = hysteresis_signal(p).reindex(close_warm.index).fillna(0.0)
        # fora do OOS o sinal é 0; medimos só a janela OOS
        res = run_backtest(close_warm, signal, cost_bps, cash_annual).loc[oos_index]
        res["equity"] = (1 + res["ret"]).cumprod()
        rows[name] = metrics(res, cash_annual)
        pred = (p >= ENTER).astype(int)
        class_rows[name] = {
            "auc_oos": round(roc_auc_score(y_true, p), 3),
            "acuracia_%": round(100 * accuracy_score(y_true, (p >= 0.5).astype(int)), 1),
            "taxa_base_%": round(100 * y_true.mean(), 1),
            "precisao_entrada_%": round(100 * precision_score(y_true, pred, zero_division=0), 1),
            "recall_entrada_%": round(100 * recall_score(y_true, pred, zero_division=0), 1),
            "brier": round(brier_score_loss(y_true, p), 4),
            "dias_sinal_entrada_%": round(100 * pred.mean(), 1),
        }
    # referências no mesmo período OOS
    for name, signal in {
        "buy_and_hold": pd.Series(1.0, index=close_warm.index),
        "combinada_regime_v1": combined_signal(close_warm, Params()),
    }.items():
        res = run_backtest(close_warm, signal, cost_bps, cash_annual).loc[oos_index]
        res["equity"] = (1 + res["ret"]).cumprod()
        rows[name] = metrics(res, cash_annual)
    return pd.DataFrame(rows).T, pd.DataFrame(class_rows).T


def load_yfinance_ohlcv(ticker: str, start: str = "2015-01-01"):
    import yfinance as yf
    raw = yf.download(ticker, start=start, auto_adjust=True, progress=False)
    if raw.empty:
        raise SystemExit(f"Nenhum dado retornado para {ticker}.")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw.index = pd.to_datetime(raw.index).tz_localize(None)
    return raw["Close"].rename("close"), raw["Volume"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--csv")
    ap.add_argument("--ticker", default="BOVA11.SA")
    ap.add_argument("--horizon", type=int, default=HORIZON)
    ap.add_argument("--cost-bps", type=float, default=10.0)
    ap.add_argument("--cash-annual", type=float, default=0.10)
    ap.add_argument("--outdir", default="resultados_ml")
    args = ap.parse_args()

    if args.demo:
        close, volume, fonte = synthetic_series()["close"], None, "SINTÉTICA (demo)"
    elif args.csv:
        close, volume, fonte = load_csv(args.csv)["close"], None, f"CSV {args.csv}"
    else:
        close, volume = load_yfinance_ohlcv(args.ticker)
        fonte = f"Yahoo Finance {args.ticker} (ajustado)"

    wf = walk_forward_ml(close, volume, horizon=args.horizon)
    trading, classification = evaluate(close, wf, args.cost_bps, args.cash_annual)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    trading.to_csv(outdir / "trading_oos.csv")
    classification.to_csv(outdir / "classificacao_oos.csv")
    wf["folds"].to_csv(outdir / "folds.csv", index=False)
    if wf["coefs"] is not None:
        wf["coefs"].to_csv(outdir / "coeficientes_logistica.csv", header=["coef_padronizado"])

    print(f"Fonte: {fonte} | horizonte do rótulo: {args.horizon} pregões | "
          f"custo {args.cost_bps:.0f} bps | caixa {args.cash_annual:.0%}/ano")
    print(f"Período fora da amostra: {wf['oos'].index[0].date()} a "
          f"{wf['oos'].index[-1].date()} ({len(wf['oos'])} pregões)\n")
    print("=== Classificação fora da amostra ===")
    print(classification.to_string())
    print("\n=== Trading fora da amostra (mesmo período) ===")
    print(trading.to_string())
    print("\n=== Folds (AUC por ano de teste) ===")
    print(wf["folds"].to_string(index=False))
    print("\n=== Coeficientes da logística (último fold, padronizados) ===")
    print(wf["coefs"].round(3).to_string())
    print(f"\nArquivos em {outdir}/")


if __name__ == "__main__":
    main()
