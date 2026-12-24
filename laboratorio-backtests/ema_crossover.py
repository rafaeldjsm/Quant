#!/usr/bin/env python3
"""
Cruzamento de EMAs revisitado — a versão honesta do Trade RAF v4 (2021).

O notebook original otimizava os períodos das médias por ação maximizando o
retorno total nos mesmos 3 anos usados para avaliar, sem custos, sem caixa
rendendo e com um bug: BFITX/BFITX2 escolhiam o par usando `bestfit`
(lista da otimização de EMA única) em vez de `bestfitl` (a grade de pares).

Aqui, o mesmo universo de 17 ações e a mesma grade de períodos, mas:
- walk-forward: otimiza em 3 anos, testa no ano seguinte, rola;
- objetivo de otimização = Sharpe sobre o caixa (não retorno bruto);
- custos de 10 bps e caixa a 10%/ano;
- comparações: parâmetros fixos 9/21, otimizado por ação, otimizado com
  critério de platô (vizinhança estável), um par único para todas as ações
  (pooled) e o "ótimo dentro da amostra" para medir a ilusão;
- carteira equiponderada das ações disponíveis em cada dia.

Uso: python ema_crossover.py
"""

from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from backtest_lab import metrics
from ml_classifier import load_yfinance_ohlcv

TICKERS = ["LCAM3.SA", "ALUP3.SA", "UNIP3.SA", "EQTL3.SA", "AGRO3.SA",
           "SUZB3.SA", "NEOE3.SA", "MRFG3.SA", "B3SA3.SA", "ENAT3.SA",
           "VIVT3.SA", "BBSE3.SA", "ITUB3.SA", "MOVI3.SA", "PRIO3.SA",
           "TIMS3.SA", "OMGE3.SA"]
FAST_GRID = list(range(6, 15))          # mesma grade do notebook original
SLOW_GRID = list(range(12, 43))
COST_BPS, CASH_ANNUAL = 10.0, 0.10
CASH_DAILY = (1 + CASH_ANNUAL) ** (1 / 252) - 1


def ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=span, adjust=False).mean()


def positions_matrix(close: pd.Series) -> tuple[list[tuple[int, int]], np.ndarray]:
    """Posição (0/1) de cada par (rápida, lenta), já deslocada 1 dia."""
    emas = {s: ema(close, s).to_numpy() for s in set(FAST_GRID + SLOW_GRID + [9, 21])}
    pairs = [(f, s) for f, s in itertools.product(FAST_GRID, SLOW_GRID) if f < s]
    pos = np.empty((len(pairs), len(close)))
    for i, (f, s) in enumerate(pairs):
        signal = (emas[f] > emas[s]).astype(float)
        pos[i, 0] = 0.0
        pos[i, 1:] = signal[:-1]        # sinal de t rende a partir de t+1
    return pairs, pos


def strategy_returns(close: pd.Series, pos: np.ndarray) -> np.ndarray:
    """Retorno diário de cada linha de posições, com custo e caixa."""
    asset = close.pct_change().fillna(0.0).to_numpy()
    turnover = np.abs(np.diff(pos, axis=1, prepend=0.0))
    return pos * asset + (1 - pos) * CASH_DAILY - turnover * COST_BPS / 10_000


def sharpe_rows(rets: np.ndarray) -> np.ndarray:
    excess = rets - CASH_DAILY
    vol = rets.std(axis=1) * np.sqrt(252)
    return np.where(vol > 0, excess.mean(axis=1) * 252 / vol, -np.inf)


def portfolio_metrics(daily: pd.Series) -> dict:
    equity = (1 + daily).cumprod()
    frame = pd.DataFrame({"ret": daily, "equity": equity,
                          "position": 1.0, "turnover": 0.0})
    m = metrics(frame, CASH_ANNUAL)
    return {k: m[k] for k in ("cagr_%", "vol_anual_%", "sharpe_sobre_caixa",
                              "max_drawdown_%")}


def main() -> None:
    data: dict[str, dict] = {}
    for ticker in TICKERS:
        try:
            close, _ = load_yfinance_ohlcv(ticker)
        except (Exception, SystemExit) as exc:
            print(f"{ticker}: sem dados ({exc})")
            continue
        pairs, pos = positions_matrix(close)
        data[ticker] = {"close": close, "pairs": pairs,
                        "rets": strategy_returns(close, pos), "pos": pos}
        print(f"{ticker}: {len(close)} pregões, {close.index[0].date()} a {close.index[-1].date()}")

    pairs = next(iter(data.values()))["pairs"]
    pair_index = {p: i for i, p in enumerate(pairs)}
    fixed_idx = pair_index.get((9, 21))

    # janelas walk-forward pelo calendário comum (anos de teste 2019..2026)
    test_years = list(range(2019, 2027))
    strategies = ["fixo_9_21", "otimizado_por_acao", "otimizado_plato",
                  "pooled_um_par", "buy_and_hold"]
    daily = {s: {} for s in strategies}          # data -> lista de retornos
    chosen: list[dict] = []

    for year in test_years:
        test_start, test_end = pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31")
        train_start = test_start - pd.DateOffset(years=3)
        # Sharpe de treino por ação e por par
        train_sharpe: dict[str, np.ndarray] = {}
        slices: dict[str, tuple[slice, slice]] = {}
        for ticker, d in data.items():
            idx = d["close"].index
            tr = slice(idx.searchsorted(train_start), idx.searchsorted(test_start))
            te = slice(idx.searchsorted(test_start), idx.searchsorted(test_end, side="right"))
            if te.stop - te.start < 100 or tr.stop - tr.start < 500:
                continue
            slices[ticker] = (tr, te)
            train_sharpe[ticker] = sharpe_rows(d["rets"][:, tr])
        if not slices:
            continue
        # par pooled: maior mediana de Sharpe de treino entre as ações
        pooled_scores = np.median(np.vstack(list(train_sharpe.values())), axis=0)
        pooled_idx = int(np.argmax(pooled_scores))

        for ticker, (tr, te) in slices.items():
            d = data[ticker]
            scores = train_sharpe[ticker]
            best_idx = int(np.argmax(scores))
            # platô: média do Sharpe na vizinhança (±2 rápida, ±4 lenta)
            plateau = np.full(len(pairs), -np.inf)
            score_map = {p: scores[i] for i, p in enumerate(pairs)}
            for i, (f, s) in enumerate(pairs):
                neigh = [score_map[(ff, ss)]
                         for ff in range(f - 2, f + 3) for ss in range(s - 4, s + 5)
                         if (ff, ss) in score_map]
                plateau[i] = np.mean(neigh)
            plateau_idx = int(np.argmax(plateau))
            chosen.append({"ano_teste": year, "ticker": ticker,
                           "par_otimizado": pairs[best_idx],
                           "par_plato": pairs[plateau_idx],
                           "par_pooled": pairs[pooled_idx]})
            picks = {"fixo_9_21": fixed_idx, "otimizado_por_acao": best_idx,
                     "otimizado_plato": plateau_idx, "pooled_um_par": pooled_idx}
            dates = d["close"].index[te]
            for name, pidx in picks.items():
                for date, ret in zip(dates, d["rets"][pidx, te]):
                    daily[name].setdefault(date, []).append(ret)
            bh = d["close"].pct_change().fillna(0.0).to_numpy()[te]
            for date, ret in zip(dates, bh):
                daily["buy_and_hold"].setdefault(date, []).append(ret)

    print("\n=== Carteira equiponderada, fora da amostra 2019–2026 ===")
    rows = {}
    for name in strategies:
        series = pd.Series({d: np.mean(v) for d, v in sorted(daily[name].items())})
        rows[name] = portfolio_metrics(series)
    print(pd.DataFrame(rows).T.to_string())

    chosen_df = pd.DataFrame(chosen)
    print("\nPares escolhidos por ano (otimizado por ação):")
    print(chosen_df.groupby("ano_teste")["par_otimizado"].apply(list).to_string())
    print("\nPar pooled por ano:")
    print(chosen_df.groupby("ano_teste")["par_pooled"].first().to_string())

    # ilusão dentro da amostra: otimizar e avaliar no período inteiro
    print("\n=== Ilusão dentro da amostra (otimizar e avaliar no mesmo período) ===")
    ill_rows = {}
    for ticker, d in data.items():
        scores = sharpe_rows(d["rets"])
        best = int(np.argmax(scores))
        ill_rows[ticker] = {"par_otimo_is": pairs[best],
                            "sharpe_is": round(float(scores[best]), 2),
                            "sharpe_9_21": round(float(scores[fixed_idx]), 2)}
    print(pd.DataFrame(ill_rows).T.to_string())
    chosen_df.to_csv("resultados_ema_pares.csv", index=False)


if __name__ == "__main__":
    main()
