#!/usr/bin/env python3
"""
Grade expandida da média lenta + busca eficiente (coarse-to-fine).

Pergunta: a média lenta ótima batia no teto da grade original (42).
Expandir até 120 melhora fora da amostra? E dá para buscar sem pagar
o custo da grade completa?

Estratégias de busca comparadas (mesmo walk-forward do ema_crossover.py):
- original:      rápida 6–14 × lenta 12–42, passo 1 (grade do Trade RAF)
- expandida:     rápida 6–14 × lenta 12–120, passo 1 (força bruta)
- log:           lenta em escala logarítmica (12,15,18,...,120) — períodos
                 longos não precisam de resolução de 1 dia
- coarse_to_fine: estágio 1 grosseiro, estágio 2 refina a vizinhança dos
                 5 melhores; avalia só uma fração das combinações

Eficiência: EMAs são pré-computadas uma vez por período e reusadas em
todos os pares/folds; cada avaliação de par é uma operação vetorizada.
Contamos combinações avaliadas e tempo de busca por estratégia.
"""

from __future__ import annotations

import itertools
import time
from pathlib import Path

import numpy as np
import pandas as pd

from backtest_lab import metrics
from ema_crossover import CASH_DAILY, COST_BPS, TICKERS, ema, portfolio_metrics
from ml_classifier import load_yfinance_ohlcv

CACHE = Path("cache_precos.csv")


def load_data() -> dict[str, pd.Series]:
    if CACHE.exists():
        frame = pd.read_csv(CACHE, index_col=0, parse_dates=True)
        return {c: frame[c].dropna() for c in frame.columns}
    series = {}
    for ticker in TICKERS:
        try:
            close, _ = load_yfinance_ohlcv(ticker)
            series[ticker] = close
        except (Exception, SystemExit):
            print(f"{ticker}: sem dados, fora do universo")
    pd.DataFrame(series).to_csv(CACHE)
    return series


class TickerEngine:
    """EMAs cacheadas + avaliação vetorizada de um par (rápida, lenta)."""

    def __init__(self, close: pd.Series, spans: set[int]):
        self.close = close
        self.asset = close.pct_change().fillna(0.0).to_numpy()
        self.emas = {s: ema(close, s).to_numpy() for s in spans}
        self._rets_cache: dict[tuple[int, int], np.ndarray] = {}

    def returns(self, fast: int, slow: int) -> np.ndarray:
        key = (fast, slow)
        if key not in self._rets_cache:
            signal = (self.emas[fast] > self.emas[slow]).astype(float)
            pos = np.empty_like(signal)
            pos[0] = 0.0
            pos[1:] = signal[:-1]
            turnover = np.abs(np.diff(pos, prepend=0.0))
            self._rets_cache[key] = (
                pos * self.asset + (1 - pos) * CASH_DAILY
                - turnover * COST_BPS / 10_000
            )
        return self._rets_cache[key]

    def sharpe(self, fast: int, slow: int, sl: slice) -> float:
        rets = self.returns(fast, slow)[sl]
        vol = rets.std() * np.sqrt(252)
        return float((rets - CASH_DAILY).mean() * 252 / vol) if vol > 0 else -np.inf


def grid_pairs(fasts, slows):
    return [(f, s) for f, s in itertools.product(fasts, slows) if f < s]


SEARCHES = {
    "original_12_42": lambda eng, tr: grid_pairs(range(6, 15), range(12, 43)),
    "expandida_12_120": lambda eng, tr: grid_pairs(range(6, 15), range(12, 121)),
    "log_12_120": lambda eng, tr: grid_pairs(
        range(5, 21, 2), [12, 15, 18, 22, 27, 33, 40, 48, 58, 70, 84, 100, 120]),
}


def coarse_to_fine(eng: TickerEngine, tr: slice) -> tuple[tuple[int, int], int]:
    """Estágio grosseiro + refinamento local dos 5 melhores."""
    evaluated: dict[tuple[int, int], float] = {}

    def evaluate(pairs):
        for p in pairs:
            if p not in evaluated and p[0] < p[1]:
                evaluated[p] = eng.sharpe(p[0], p[1], tr)

    evaluate(grid_pairs(range(6, 15, 2), range(12, 121, 8)))
    top5 = sorted(evaluated, key=evaluated.get, reverse=True)[:5]
    for f, s in top5:
        evaluate(grid_pairs(range(max(4, f - 2), f + 3),
                            range(max(10, s - 8), min(120, s + 8) + 1, 2)))
    best = max(evaluated, key=evaluated.get)
    return best, len(evaluated)


def main() -> None:
    data = load_data()
    spans = set(range(4, 22)) | set(range(10, 121))
    engines = {t: TickerEngine(c, spans) for t, c in data.items()}
    print(f"Universo: {len(data)} ações com dados")

    strategies = list(SEARCHES) + ["coarse_to_fine", "fixo_9_21", "buy_and_hold"]
    daily: dict[str, dict] = {s: {} for s in strategies}
    combos = {s: 0 for s in strategies}
    search_time = {s: 0.0 for s in strategies}
    chosen_rows = []

    for year in range(2019, 2027):
        test_start = pd.Timestamp(f"{year}-01-01")
        test_end = pd.Timestamp(f"{year}-12-31")
        train_start = test_start - pd.DateOffset(years=3)
        for ticker, eng in engines.items():
            idx = eng.close.index
            tr = slice(idx.searchsorted(train_start), idx.searchsorted(test_start))
            te = slice(idx.searchsorted(test_start), idx.searchsorted(test_end, side="right"))
            if te.stop - te.start < 100 or tr.stop - tr.start < 500:
                continue
            picks: dict[str, tuple[int, int]] = {}
            for name, make_pairs in SEARCHES.items():
                t0 = time.perf_counter()
                pairs = make_pairs(eng, tr)
                scores = [eng.sharpe(f, s, tr) for f, s in pairs]
                picks[name] = pairs[int(np.argmax(scores))]
                combos[name] += len(pairs)
                search_time[name] += time.perf_counter() - t0
            t0 = time.perf_counter()
            picks["coarse_to_fine"], n_eval = coarse_to_fine(eng, tr)
            combos["coarse_to_fine"] += n_eval
            search_time["coarse_to_fine"] += time.perf_counter() - t0
            picks["fixo_9_21"] = (9, 21)

            chosen_rows.append({"ano": year, "ticker": ticker,
                                **{k: str(v) for k, v in picks.items()}})
            dates = idx[te]
            for name, (f, s) in picks.items():
                for date, ret in zip(dates, eng.returns(f, s)[te]):
                    daily[name].setdefault(date, []).append(ret)
            for date, ret in zip(dates, eng.asset[te]):
                daily["buy_and_hold"].setdefault(date, []).append(ret)

    rows = {}
    for name in strategies:
        series = pd.Series({d: np.mean(v) for d, v in sorted(daily[name].items())})
        rows[name] = portfolio_metrics(series)
        rows[name]["combinacoes_avaliadas"] = combos[name]
        rows[name]["tempo_busca_s"] = round(search_time[name], 2)
    result = pd.DataFrame(rows).T
    print("\n=== Fora da amostra 2019–2026, carteira equiponderada ===")
    print(result.to_string())

    chosen = pd.DataFrame(chosen_rows)
    chosen.to_csv("resultados_ema_grade.csv", index=False)
    for col in ("original_12_42", "expandida_12_120", "coarse_to_fine"):
        slows = chosen[col].str.extract(r", (\d+)\)")[0].astype(int)
        print(f"{col}: lenta escolhida mediana {slows.median():.0f}, "
              f"máx {slows.max()}, % no teto da grade: "
              f"{(slows >= (42 if col == 'original_12_42' else 120)).mean() * 100:.0f}%")


if __name__ == "__main__":
    main()
