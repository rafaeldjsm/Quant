#!/usr/bin/env python3
"""
Laboratório de backtest (sem dinheiro real).

Hipótese pré-registrada
-----------------------
Estratégias opostas funcionam em regimes opostos:
- tendência (médias móveis) em mercado direcional;
- reversão à média (z-score) em mercado lateral;
- caixa no regime intermediário/indefinido.

Regras anti-autoengano embutidas:
- sinal calculado no fechamento de t só rende a partir de t+1 (shift);
- custos de transação/slippage cobrados a cada mudança de posição;
- parâmetros fixos definidos antes do teste + análise de sensibilidade;
- walk-forward: parâmetros escolhidos só no passado, avaliados no ano seguinte;
- comparação com buy & hold e com cada estratégia isolada;
- somente posição comprada (0 = caixa, 1 = comprado). Sem alavancagem/short.

Uso:
    python backtest_lab.py --demo
    python backtest_lab.py --csv precos.csv --cost-bps 10
    python backtest_lab.py --ticker BOVA11.SA   # requer: pip install yfinance

CSV esperado: colunas de data e fechamento. Nomes aceitos:
data/date/Date e fechamento/close/Close/adj_close/Adj Close.
Use preços ajustados por proventos/splits sempre que possível.
"""

from __future__ import annotations

import argparse
import itertools
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

TRADING_DAYS = 252


@dataclass(frozen=True)
class Params:
    trend_fast: int = 20
    trend_slow: int = 100
    mr_window: int = 20
    mr_entry_z: float = -1.5   # compra quando preço está 1,5 desvio abaixo da média
    mr_exit_z: float = 0.0     # sai ao voltar à média
    er_window: int = 20        # janela do Efficiency Ratio (Kaufman)
    er_smooth: int = 5         # suavização do ER (reduz troca de regime por ruído)
    er_trend: float = 0.30     # ER >= 0,30: regime direcional
    er_lateral: float = 0.20   # ER <= 0,20: regime lateral
    regime_confirm_days: int = 3  # dias seguidos para confirmar troca de regime


# ---------------------------------------------------------------- dados
def load_csv(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    cols = {c.strip().lower(): c for c in df.columns}
    date_col = next((cols[c] for c in ("data", "date", "datetime") if c in cols), None)
    price_col = next(
        (cols[c] for c in ("adj close", "adj_close", "fechamento", "close", "preco", "preço")
         if c in cols),
        None,
    )
    if date_col is None or price_col is None:
        raise ValueError(
            f"CSV precisa de coluna de data e de fechamento; encontrei: {list(df.columns)}"
        )
    out = pd.DataFrame(
        {
            "date": pd.to_datetime(df[date_col], errors="coerce"),
            "close": pd.to_numeric(df[price_col], errors="coerce"),
        }
    ).dropna()
    out = out[out["close"] > 0].sort_values("date").drop_duplicates("date")
    if len(out) < 300:
        raise ValueError(f"Série curta demais para este desenho: {len(out)} pregões (mín. 300).")
    return out.set_index("date")


def load_yfinance(ticker: str, start: str = "2015-01-01") -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError as exc:
        raise SystemExit("Instale o yfinance (pip install yfinance) ou use --csv.") from exc
    raw = yf.download(ticker, start=start, auto_adjust=True, progress=False)
    if raw.empty:
        raise SystemExit(f"Nenhum dado retornado para {ticker}.")
    close = raw["Close"]
    if isinstance(close, pd.DataFrame):  # yfinance novo pode devolver MultiIndex
        close = close.iloc[:, 0]
    out = pd.DataFrame({"close": close}).dropna()
    out.index = pd.to_datetime(out.index).tz_localize(None)
    out.index.name = "date"
    return out


def synthetic_series(n: int = 252 * 8, seed: int = 42) -> pd.DataFrame:
    """
    Série SINTÉTICA com regimes alternados. Serve só para validar o encanamento
    (sinais, custos, métricas). Como os regimes foram construídos, um bom
    resultado aqui NÃO é evidência de que a estratégia funciona no mercado.
    """
    rng = np.random.default_rng(seed)
    returns = np.empty(n)
    i = 0
    price_anchor = 0.0  # log-preço em torno do qual o regime lateral oscila
    log_price = 0.0
    while i < n:
        regime = rng.choice(["trend_up", "trend_down", "lateral"])
        length = int(rng.integers(60, 180))
        for _ in range(length):
            if i >= n:
                break
            if regime == "trend_up":
                r = 0.0012 + rng.normal(0, 0.010)
            elif regime == "trend_down":
                r = -0.0010 + rng.normal(0, 0.014)
            else:  # Ornstein-Uhlenbeck discreto: puxa de volta ao anchor
                r = 0.08 * (price_anchor - log_price) + rng.normal(0, 0.008)
            returns[i] = r
            log_price += r
            i += 1
        price_anchor = log_price
    dates = pd.bdate_range("2018-01-02", periods=n)
    close = 100 * np.exp(np.cumsum(returns))
    return pd.DataFrame({"close": close}, index=dates.rename("date"))


# ---------------------------------------------------------------- sinais
def efficiency_ratio(close: pd.Series, window: int) -> pd.Series:
    """ER de Kaufman: deslocamento líquido / caminho total. Perto de 1 = tendência limpa."""
    direction = (close - close.shift(window)).abs()
    path = close.diff().abs().rolling(window).sum()
    return direction / path.replace(0, np.nan)


def trend_signal(close: pd.Series, p: Params) -> pd.Series:
    fast = close.rolling(p.trend_fast).mean()
    slow = close.rolling(p.trend_slow).mean()
    return (fast > slow).astype(float)


def mean_reversion_signal(close: pd.Series, p: Params) -> pd.Series:
    """Com hysteresis: entra em z <= entry, sai em z >= exit. Estado, não evento solto."""
    mean = close.rolling(p.mr_window).mean()
    std = close.rolling(p.mr_window).std()
    z = (close - mean) / std.replace(0, np.nan)
    pos = np.zeros(len(close))
    holding = False
    for i, zi in enumerate(z.to_numpy()):
        if np.isnan(zi):
            holding = False
        elif not holding and zi <= p.mr_entry_z:
            holding = True
        elif holding and zi >= p.mr_exit_z:
            holding = False
        pos[i] = 1.0 if holding else 0.0
    return pd.Series(pos, index=close.index)


def regime_series(close: pd.Series, p: Params) -> pd.Series:
    """
    Regime com persistência: ER suavizado + confirmação de N dias antes de
    trocar. Sem isso, o ruído diário do ER gera turnover absurdo e os custos
    comem qualquer vantagem (foi o que a primeira versão do demo mostrou).
    """
    er = efficiency_ratio(close, p.er_window).rolling(p.er_smooth).mean()
    raw = np.where(er >= p.er_trend, "tendencia",
                   np.where(er <= p.er_lateral, "lateral", "neutro"))
    regimes, current, candidate, streak = [], "neutro", None, 0
    for label in raw:
        if label == current:
            candidate, streak = None, 0
        elif label == candidate:
            streak += 1
            if streak >= p.regime_confirm_days:
                current, candidate, streak = label, None, 0
        else:
            candidate, streak = label, 1
        regimes.append(current)
    return pd.Series(regimes, index=close.index)


def combined_signal(close: pd.Series, p: Params) -> pd.Series:
    regime = regime_series(close, p)
    trend = trend_signal(close, p)
    mr = mean_reversion_signal(close, p)
    signal = pd.Series(0.0, index=close.index)
    signal[regime == "tendencia"] = trend[regime == "tendencia"]
    signal[regime == "lateral"] = mr[regime == "lateral"]
    return signal


STRATEGIES = {
    "buy_and_hold": lambda close, p: pd.Series(1.0, index=close.index),
    "tendencia": trend_signal,
    "reversao_media": mean_reversion_signal,
    "combinada_regime": combined_signal,
}


# ---------------------------------------------------------------- motor
def run_backtest(close: pd.Series, signal: pd.Series, cost_bps: float = 10.0,
                 cash_annual: float = 0.0) -> pd.DataFrame:
    """
    Posição decidida no fechamento de t é aplicada ao retorno de t+1.
    Custo cobrado sobre |mudança de posição| no dia em que ela passa a valer.
    Caixa rende `cash_annual` ao ano (constante ilustrativa; o ideal é a série
    diária do CDI). No Brasil, assumir caixa a 0% pune qualquer estratégia
    que fica fora do mercado, então rode também com cash_annual > 0.
    """
    asset_ret = close.pct_change()
    position = signal.shift(1).fillna(0.0)          # anti-lookahead
    turnover = position.diff().abs().fillna(position.abs())
    cost = turnover * (cost_bps / 10_000.0)
    cash_daily = (1.0 + cash_annual) ** (1.0 / TRADING_DAYS) - 1.0
    strategy_ret = position * asset_ret.fillna(0.0) + (1.0 - position) * cash_daily - cost
    return pd.DataFrame(
        {
            "close": close,
            "signal": signal,
            "position": position,
            "turnover": turnover,
            "ret": strategy_ret,
            "equity": (1.0 + strategy_ret).cumprod(),
        }
    )


def trade_returns(result: pd.DataFrame) -> list[float]:
    """Retorno composto de cada período contínuo comprado (já líquido de custos)."""
    trades, current = [], None
    for pos, ret in zip(result["position"], result["ret"]):
        if pos > 0:
            current = (1.0 if current is None else current) * (1.0 + ret)
        elif current is not None:
            trades.append(current - 1.0)
            current = None
    if current is not None:
        trades.append(current - 1.0)
    return trades


def metrics(result: pd.DataFrame, rf_annual: float = 0.0) -> dict:
    ret = result["ret"]
    equity = result["equity"]
    years = len(ret) / TRADING_DAYS
    total = equity.iloc[-1] - 1.0
    cagr = equity.iloc[-1] ** (1.0 / years) - 1.0 if years > 0 else np.nan
    vol = ret.std() * math.sqrt(TRADING_DAYS)
    rf_daily = (1.0 + rf_annual) ** (1.0 / TRADING_DAYS) - 1.0
    excess = ret - rf_daily  # Sharpe/Sortino sobre o caixa, não sobre zero
    sharpe = (excess.mean() * TRADING_DAYS) / vol if vol > 0 else np.nan
    downside = excess[excess < 0].std() * math.sqrt(TRADING_DAYS)
    sortino = (excess.mean() * TRADING_DAYS) / downside if downside > 0 else np.nan
    drawdown = equity / equity.cummax() - 1.0
    max_dd = drawdown.min()
    trades = trade_returns(result)
    return {
        "retorno_total_%": round(total * 100, 2),
        "cagr_%": round(cagr * 100, 2),
        "vol_anual_%": round(vol * 100, 2),
        "sharpe_sobre_caixa": round(sharpe, 3),
        "sortino_sobre_caixa": round(sortino, 3),
        "max_drawdown_%": round(max_dd * 100, 2),
        "calmar": round(cagr / abs(max_dd), 3) if max_dd < 0 else np.nan,
        "exposicao_%": round(result["position"].mean() * 100, 1),
        "turnover_anual": round(result["turnover"].sum() / years, 2),
        "n_trades": len(trades),
        "win_rate_trades_%": round(100 * np.mean([t > 0 for t in trades]), 1) if trades else np.nan,
        "trade_medio_%": round(100 * np.mean(trades), 2) if trades else np.nan,
    }


def evaluate_all(close: pd.Series, p: Params, cost_bps: float,
                 cash_annual: float = 0.0) -> pd.DataFrame:
    rows = {}
    for name, fn in STRATEGIES.items():
        # buy & hold também paga o custo de entrada, para a comparação ser justa
        rows[name] = metrics(run_backtest(close, fn(close, p), cost_bps, cash_annual), cash_annual)
    return pd.DataFrame(rows).T


# ------------------------------------------------------- walk-forward
def walk_forward(close: pd.Series, cost_bps: float = 10.0,
                 train_years: int = 3, test_years: int = 1,
                 cash_annual: float = 0.0) -> pd.DataFrame:
    """
    Escolhe parâmetros numa grade pequena usando SÓ o treino (Sharpe),
    aplica no período seguinte e registra o resultado fora da amostra.
    Se o desempenho desabar fora da amostra, era overfitting.
    """
    grid = [
        Params(trend_fast=f, trend_slow=s, mr_window=w, mr_entry_z=z)
        for f, s, w, z in itertools.product(
            (10, 20, 30), (60, 100, 150), (10, 20, 30), (-1.0, -1.5, -2.0)
        )
        if f < s
    ]
    train_n, test_n = train_years * TRADING_DAYS, test_years * TRADING_DAYS
    rows = []
    start = 0
    while start + train_n + test_n <= len(close):
        train = close.iloc[start:start + train_n]
        # aquecimento: o teste começa com histórico para as médias, mas o
        # retorno só é medido dentro da janela de teste
        warm = close.iloc[start + train_n - 200:start + train_n + test_n]
        best, best_sharpe = None, -np.inf
        for p in grid:
            m = metrics(run_backtest(train, combined_signal(train, p), cost_bps, cash_annual), cash_annual)
            if m["n_trades"] >= 5 and m["sharpe_sobre_caixa"] > best_sharpe:
                best, best_sharpe = p, m["sharpe_sobre_caixa"]
        if best is None:
            break
        test_result = run_backtest(warm, combined_signal(warm, best), cost_bps, cash_annual).iloc[200:]
        bh_result = run_backtest(warm, STRATEGIES["buy_and_hold"](warm, best), cost_bps, cash_annual).iloc[200:]
        # rebase das curvas na janela de teste
        for res in (test_result, bh_result):
            res["equity"] = (1.0 + res["ret"]).cumprod()
        m_test, m_bh = metrics(test_result, cash_annual), metrics(bh_result, cash_annual)
        rows.append(
            {
                "teste_inicio": test_result.index[0].date(),
                "teste_fim": test_result.index[-1].date(),
                "params_escolhidos": (
                    f"fast={best.trend_fast},slow={best.trend_slow},"
                    f"mr_w={best.mr_window},z={best.mr_entry_z}"
                ),
                "sharpe_treino": best_sharpe,
                "retorno_teste_%": m_test["retorno_total_%"],
                "sharpe_teste": m_test["sharpe_sobre_caixa"],
                "max_dd_teste_%": m_test["max_drawdown_%"],
                "retorno_buyhold_%": m_bh["retorno_total_%"],
                "sharpe_buyhold": m_bh["sharpe_sobre_caixa"],
            }
        )
        start += test_n
    return pd.DataFrame(rows)


def cost_sensitivity(close: pd.Series, p: Params, cash_annual: float = 0.0) -> pd.DataFrame:
    rows = {}
    signal = combined_signal(close, p)
    for bps in (0, 5, 10, 25, 50):
        m = metrics(run_backtest(close, signal, bps, cash_annual), cash_annual)
        rows[f"{bps} bps"] = {
            "retorno_total_%": m["retorno_total_%"],
            "sharpe_sobre_caixa": m["sharpe_sobre_caixa"],
            "max_drawdown_%": m["max_drawdown_%"],
        }
    return pd.DataFrame(rows).T


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo", action="store_true", help="série sintética (só valida o código)")
    ap.add_argument("--csv", help="CSV com data e fechamento ajustado")
    ap.add_argument("--ticker", help="ticker do Yahoo Finance, ex.: BOVA11.SA")
    ap.add_argument("--cost-bps", type=float, default=10.0,
                    help="custo por mudança de posição, em bps (padrão: 10)")
    ap.add_argument("--cash-annual", type=float, default=0.0,
                    help="rendimento anual do caixa, ex.: 0.10 = 10%% (padrão: 0)")
    ap.add_argument("--outdir", default="resultados")
    args = ap.parse_args()

    if args.csv:
        data, fonte = load_csv(args.csv), f"CSV {args.csv}"
    elif args.ticker:
        data, fonte = load_yfinance(args.ticker), f"Yahoo Finance {args.ticker} (ajustado)"
    else:
        data, fonte = synthetic_series(), "SINTÉTICA (demo — não é evidência de mercado)"

    close = data["close"]
    params = Params()
    summary = evaluate_all(close, params, args.cost_bps, args.cash_annual)
    wf = walk_forward(close, args.cost_bps, cash_annual=args.cash_annual)
    sens = cost_sensitivity(close, params, args.cash_annual)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    summary.to_csv(outdir / "resumo.csv")
    wf.to_csv(outdir / "walk_forward.csv", index=False)
    sens.to_csv(outdir / "sensibilidade_custos.csv")
    equity = pd.DataFrame(
        {name: run_backtest(close, fn(close, params), args.cost_bps, args.cash_annual)["equity"]
         for name, fn in STRATEGIES.items()}
    )
    equity.to_csv(outdir / "curvas_capital.csv")

    print(f"Fonte: {fonte}")
    print(f"Período: {close.index[0].date()} a {close.index[-1].date()} "
          f"({len(close)} pregões) | custo: {args.cost_bps:.0f} bps/mudança "
          f"| caixa: {args.cash_annual:.1%}/ano\n")
    print("=== Parâmetros fixos pré-registrados ===")
    print(summary.to_string())
    print("\n=== Sensibilidade a custos (combinada_regime) ===")
    print(sens.to_string())
    print("\n=== Walk-forward (escolha no passado, teste no ano seguinte) ===")
    print(wf.to_string(index=False) if not wf.empty else "série curta demais")
    print(f"\nArquivos em {outdir}/: resumo.csv, walk_forward.csv, "
          "sensibilidade_custos.csv, curvas_capital.csv")
    print("Lembrete: backtest bom é hipótese, não promessa. Sem dinheiro real "
          "até sobreviver fora da amostra e em paper trading.")


if __name__ == "__main__":
    main()
