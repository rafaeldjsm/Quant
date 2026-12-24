#!/usr/bin/env python3
"""
Meta-labeling sobre a estratégia de regime — sem dinheiro real.

Ideia (López de Prado): separar quem decide o LADO de quem decide o TAMANHO.
- Modelo primário: a estratégia combinada de regime da v1. Ela propõe
  entradas (transições caixa -> comprado) e define a saída.
- Modelo secundário (meta): uma regressão logística treinada só nos trades
  que o primário propôs, prevendo se aquele trade específico vai render
  acima do caixa, líquido de custos. Ele pode vetar a entrada ou
  dimensionar a posição pela probabilidade.

Por que isso pode funcionar onde cada peça sozinha falha: o primário tem
recall alto e precisão baixa (entra demais, gira demais); o meta-modelo
não precisa prever o mercado do zero, só filtrar os piores contextos
daquele primário específico.

Cuidados anti-vazamento:
- features do trade são as do dia da decisão de entrada;
- o rótulo só é conhecido na saída do trade: no walk-forward, um trade só
  entra no treino se a SAÍDA dele ocorreu antes do início do teste;
- scaler ajustado só no treino (Pipeline);
- avaliação fora da amostra no mesmo período da v2, com custos e caixa.

Limitação estrutural: o primário propõe poucos trades (~20/ano), então o
meta-modelo treina com dezenas de exemplos, não milhares. Regularização
forte (C=0,1) e poucos graus de liberdade são obrigatórios.

Uso:
    python meta_labeling.py --ticker BOVA11.SA --cash-annual 0.10
    python meta_labeling.py --demo
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from backtest_lab import (
    Params,
    combined_signal,
    load_csv,
    metrics,
    regime_series,
    run_backtest,
    synthetic_series,
)
from ml_classifier import build_features, hysteresis_signal, load_yfinance_ohlcv, walk_forward_ml

ACCEPT_THRESHOLD = 0.50


def extract_trades(close: pd.Series, primary: pd.Series, volume=None,
                   cost_bps: float = 10.0, cash_annual: float = 0.10) -> pd.DataFrame:
    """
    Cada segmento contínuo de sinal=1 vira um trade proposto pelo primário.
    Decisão no fechamento de `entrada`; retorno auferido do dia seguinte até
    o dia seguinte ao último dia de sinal (mesma convenção do run_backtest).
    Rótulo: retorno líquido de ida+volta supera o caixa no período?
    """
    feats = build_features(close, volume)
    regime = regime_series(close, Params())
    signal = primary.to_numpy()
    cash_daily = (1 + cash_annual) ** (1 / 252) - 1
    rows = []
    i = 0
    while i < len(signal):
        if signal[i] == 1 and (i == 0 or signal[i - 1] == 0):
            j = i
            while j + 1 < len(signal) and signal[j + 1] == 1:
                j += 1
            exit_pos = min(j + 1, len(close) - 1)
            gross = close.iloc[exit_pos] / close.iloc[i] - 1
            net = gross - 2 * cost_bps / 10_000
            holding_days = exit_pos - i
            cash_ret = (1 + cash_daily) ** holding_days - 1
            row = {
                "entrada": close.index[i],
                "saida": close.index[exit_pos],
                "inicio_sinal": i,
                "fim_sinal": j,
                "dias": holding_days,
                "retorno_liquido_%": round(100 * net, 3),
                "regime": regime.iloc[i],
                "y": int(net > cash_ret),
            }
            row.update(feats.iloc[i].to_dict())
            rows.append(row)
            i = j + 1
        else:
            i += 1
    trades = pd.DataFrame(rows).dropna()
    trades["regime_tendencia"] = (trades["regime"] == "tendencia").astype(float)
    trades["regime_lateral"] = (trades["regime"] == "lateral").astype(float)
    return trades


def make_meta_models() -> dict:
    return {
        "meta_logistica": make_pipeline(
            StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)
        ),
        "meta_random_forest": RandomForestClassifier(
            n_estimators=300, max_depth=3, min_samples_leaf=10,
            random_state=42, n_jobs=-1,
        ),
    }


def walk_forward_meta(close: pd.Series, trades: pd.DataFrame,
                      feature_cols: list[str],
                      first_test_pos: int = 1008, test_days: int = 252,
                      min_train_trades: int = 25) -> dict:
    models = make_meta_models()
    probs = {name: pd.Series(np.nan, index=trades.index) for name in models}
    folds = []
    start = first_test_pos
    while start < len(close):
        test_start_date = close.index[start]
        test_end_date = close.index[min(start + test_days, len(close)) - 1]
        # purga pelo rótulo: só treina com trades cuja saída já era conhecida
        train = trades[trades["saida"] < test_start_date]
        test = trades[(trades["entrada"] >= test_start_date)
                      & (trades["entrada"] <= test_end_date)]
        if len(train) >= min_train_trades and len(test) > 0:
            fold = {"teste_inicio": test_start_date.date(),
                    "teste_fim": test_end_date.date(),
                    "trades_treino": len(train), "trades_teste": len(test),
                    "taxa_base_teste_%": round(100 * test["y"].mean(), 1)}
            for name, model in models.items():
                model.fit(train[feature_cols], train["y"])
                p = model.predict_proba(test[feature_cols])[:, 1]
                probs[name].loc[test.index] = p
                fold[f"auc_{name}"] = (
                    round(roc_auc_score(test["y"], p), 3)
                    if test["y"].nunique() == 2 else np.nan
                )
            folds.append(fold)
        start += test_days
    oos_trades = trades.loc[probs["meta_logistica"].dropna().index].copy()
    for name in models:
        oos_trades[f"prob_{name}"] = probs[name].loc[oos_trades.index]
    return {"oos_trades": oos_trades, "folds": pd.DataFrame(folds),
            "oos_start": close.index[first_test_pos]}


def signal_from_trades(close: pd.Series, oos_trades: pd.DataFrame,
                       prob_col: str, mode: str) -> pd.Series:
    """Reconstrói o sinal diário aplicando o veredito do meta-modelo por trade."""
    signal = pd.Series(0.0, index=close.index)
    for _, trade in oos_trades.iterrows():
        p = trade[prob_col]
        if mode == "binario":
            size = 1.0 if p >= ACCEPT_THRESHOLD else 0.0
        elif mode == "dimensionado":
            size = float(np.clip((p - 0.5) * 2, 0.0, 1.0))
        elif mode == "probabilidade":
            size = float(p)
        else:
            raise ValueError(mode)
        signal.iloc[trade["inicio_sinal"]:trade["fim_sinal"] + 1] = size
    return signal


def evaluate(close: pd.Series, volume, primary: pd.Series, wf: dict,
             cost_bps: float, cash_annual: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    oos_index = close.index[close.index >= wf["oos_start"]]
    # corta o fim onde os rótulos de 5 dias da v2 também acabam, p/ comparar igual
    oos_index = oos_index[:-5]
    signals = {
        "primaria_regime_sozinha": primary,
        "meta_binario": signal_from_trades(close, wf["oos_trades"], "prob_meta_logistica", "binario"),
        "meta_dimensionado": signal_from_trades(close, wf["oos_trades"], "prob_meta_logistica", "dimensionado"),
        "meta_probabilidade": signal_from_trades(close, wf["oos_trades"], "prob_meta_logistica", "probabilidade"),
        "meta_rf_binario": signal_from_trades(close, wf["oos_trades"], "prob_meta_random_forest", "binario"),
        "buy_and_hold": pd.Series(1.0, index=close.index),
    }
    # referência da v2: logística diária direta e sua interseção com o primário
    wf_ml = walk_forward_ml(close, volume)
    prob_ml = wf_ml["probs"]["logistica_C0.1"].reindex(close.index)
    direct = hysteresis_signal(prob_ml.fillna(0.0))
    signals["logistica_direta_v2"] = direct
    signals["primaria_E_logistica_diaria"] = primary * direct

    rows = {}
    for name, signal in signals.items():
        res = run_backtest(close, signal, cost_bps, cash_annual).loc[oos_index]
        res["equity"] = (1 + res["ret"]).cumprod()
        rows[name] = metrics(res, cash_annual)
    trading = pd.DataFrame(rows).T

    diag_rows = {}
    for name in ("meta_logistica", "meta_random_forest"):
        t = wf["oos_trades"]
        p, y = t[f"prob_{name}"], t["y"]
        accepted = p >= ACCEPT_THRESHOLD
        diag_rows[name] = {
            "auc_trades_oos": round(roc_auc_score(y, p), 3) if y.nunique() == 2 else np.nan,
            "taxa_base_%": round(100 * y.mean(), 1),
            "precisao_aceitos_%": round(100 * precision_score(y, accepted.astype(int), zero_division=0), 1),
            "trades_propostos": len(t),
            "trades_aceitos": int(accepted.sum()),
            "ret_medio_aceitos_%": round(t.loc[accepted, "retorno_liquido_%"].mean(), 2),
            "ret_medio_vetados_%": round(t.loc[~accepted, "retorno_liquido_%"].mean(), 2),
        }
    return trading, pd.DataFrame(diag_rows).T


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--csv")
    ap.add_argument("--ticker", default="BOVA11.SA")
    ap.add_argument("--cost-bps", type=float, default=10.0)
    ap.add_argument("--cash-annual", type=float, default=0.10)
    ap.add_argument("--outdir", default="resultados_meta")
    args = ap.parse_args()

    if args.demo:
        close, volume, fonte = synthetic_series()["close"], None, "SINTÉTICA (demo)"
    elif args.csv:
        close, volume, fonte = load_csv(args.csv)["close"], None, f"CSV {args.csv}"
    else:
        close, volume = load_yfinance_ohlcv(args.ticker)
        fonte = f"Yahoo Finance {args.ticker} (ajustado)"

    primary = combined_signal(close, Params())
    trades = extract_trades(close, primary, volume, args.cost_bps, args.cash_annual)
    feature_cols = [c for c in trades.columns
                    if c not in ("entrada", "saida", "inicio_sinal", "fim_sinal",
                                 "dias", "retorno_liquido_%", "regime", "y")]
    wf = walk_forward_meta(close, trades, feature_cols)
    trading, diag = evaluate(close, volume, primary, wf, args.cost_bps, args.cash_annual)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    trading.to_csv(outdir / "trading_oos.csv")
    diag.to_csv(outdir / "diagnostico_trades.csv")
    wf["folds"].to_csv(outdir / "folds.csv", index=False)
    wf["oos_trades"].to_csv(outdir / "trades_oos.csv", index=False)

    print(f"Fonte: {fonte} | custo {args.cost_bps:.0f} bps | caixa {args.cash_annual:.0%}/ano")
    print(f"Trades propostos pelo primário (total): {len(trades)} | "
          f"fora da amostra: {len(wf['oos_trades'])} a partir de {wf['oos_start'].date()}\n")
    print("=== Diagnóstico do meta-modelo nos trades OOS ===")
    print(diag.to_string())
    print("\n=== Trading fora da amostra ===")
    print(trading.to_string())
    print("\n=== Folds ===")
    print(wf["folds"].to_string(index=False))
    print(f"\nArquivos em {outdir}/")


if __name__ == "__main__":
    main()
