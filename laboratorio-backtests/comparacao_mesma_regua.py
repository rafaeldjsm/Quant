#!/usr/bin/env python3
"""Comparação de todos os modelos do laboratório com a mesma régua.

Pedido registrado em (15/12/2026): sempre comparar contra o buy & hold da
própria carteira E contra o IBOV (aqui, BOVA11 como proxy negociável).

Régua única:
- Universo: as 10 ações do Trade RAF que ainda têm dados no Yahoo
  (7 das 17 originais sumiram ou começaram depois — viés de sobrevivência declarado, igual
  para todos os modelos).
- Período: 2019 até hoje, o período fora da amostra dos modelos com
  walk-forward. Modelos de regra fixa também são cortados aqui.
- Carteira equiponderada diária, custo de 10 bps por mudança de
  posição, caixa a 10%/ano ilustrativo, sinal de t rende em t+1.
- Métricas: CAGR, excesso de CAGR vs. B&H do universo e vs. BOVA11,
  alfa de Jensen e beta contra os dois benchmarks, Sharpe sobre caixa,
  drawdown máximo e exposição média.

Sobre alfa menor que o B&H com alfa positivo: alfa de Jensen não é
"retorno menos benchmark". É o retorno acima do que o beta explicaria:
alfa = (R - caixa) - beta·(benchmark - caixa). Uma estratégia com
beta 0,4 que rende quase o mesmo que o benchmark rendeu muito mais
que 40% do prêmio de risco que ela assumiu — o restante é alfa, e o
caixa rende nos dias fora. Quem quer só retorno absoluto deve olhar o
excesso de CAGR; quem quer eficiência por unidade de risco de mercado
olha o alfa. Os dois estão na tabela, sem esconder nenhum.

Exceção declarada: a Fórmula Mágica entra com a série já calculada
(universo CVM próprio, custo de 25 bps, rebalanceamento anual), porque
o universo dela é outro por construção. Período e benchmarks são os
mesmos; universo e custo, não.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf

from backtest_lab import Params, combined_signal, mean_reversion_signal, trend_signal
from ema_alinhamento import CAIXA_DIA, retorno_estrategia, sinais
from ema_crossover import TICKERS, portfolio_metrics, positions_matrix, sharpe_rows, strategy_returns
from ml_classifier import hysteresis_signal, walk_forward_ml

INICIO = "2019-01-01"


def alfa_beta(retorno: pd.Series, benchmark: pd.Series) -> tuple[float, float]:
    """Alfa de Jensen anualizado (% a.a.) e beta contra o benchmark."""
    dados = pd.concat([retorno, benchmark], axis=1).dropna()
    y = dados.iloc[:, 0] - CAIXA_DIA
    x = dados.iloc[:, 1] - CAIXA_DIA
    beta = np.cov(y, x)[0, 1] / np.var(x)
    alfa = (y.mean() - beta * x.mean()) * 252 * 100
    return round(alfa, 2), round(beta, 2)


def main() -> None:
    bruto = yf.download(TICKERS + ["BOVA11.SA"], start="2015-01-01",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    # universo: ações com histórico desde 2015 (as 12 sobreviventes)
    universo = [t.replace(".SA", "") for t in TICKERS
                if fechamento[t.replace(".SA", "")].first_valid_index()
                is not None
                and fechamento[t.replace(".SA", "")].first_valid_index()
                <= pd.Timestamp("2015-06-01")]
    print(f"Universo: {len(universo)} ações: {', '.join(universo)}")

    posicoes: dict[str, list[pd.Series]] = {}
    params = Params()
    for ativo in universo:
        close, vol = fechamento[ativo].dropna(), volume[ativo].dropna()
        s = sinais(close, vol)
        modelos = {
            "ema_fixo_9_21": s["base"],
            "ema_inclinacao_preco": s["preco_positivo"],
            "ema_alinhado_preco_volume": s["alinhado"],
            "tendencia_20_100": trend_signal(close, params),
            "reversao_media_z20": mean_reversion_signal(close, params),
            "regime_combinado": combined_signal(close, params),
        }
        # logística por ação, walk-forward com purga (desenho original)
        wf = walk_forward_ml(close, vol)
        modelos["logistica"] = hysteresis_signal(
            wf["probs"]["logistica_C0.1"].dropna()).reindex(close.index)
        for nome, posicao in modelos.items():
            posicoes.setdefault(nome, []).append(
                retorno_estrategia(close, posicao.fillna(0)))

    # EMA otimizado por ação em walk-forward (reaproveita ema_crossover)
    otimizado: dict[pd.Timestamp, list[float]] = {}
    for ativo in universo:
        close = fechamento[ativo].dropna()
        pairs, pos = positions_matrix(close)
        rets = strategy_returns(close, pos)
        for ano in range(2019, 2027):
            idx = close.index
            tr = slice(idx.searchsorted(pd.Timestamp(f"{ano}-01-01")
                                        - pd.DateOffset(years=3)),
                       idx.searchsorted(pd.Timestamp(f"{ano}-01-01")))
            te = slice(idx.searchsorted(pd.Timestamp(f"{ano}-01-01")),
                       idx.searchsorted(pd.Timestamp(f"{ano}-12-31"),
                                        side="right"))
            if te.stop - te.start < 100 or tr.stop - tr.start < 500:
                continue
            melhor = int(np.argmax(sharpe_rows(rets[:, tr])))
            for data, ret in zip(idx[te], rets[melhor, te]):
                otimizado.setdefault(data, []).append(ret)
    serie_otimizado = pd.Series(
        {d: np.mean(r) for d, r in otimizado.items()}).sort_index()

    series = {nome: pd.concat(rets, axis=1).mean(axis=1)
              for nome, rets in posicoes.items()}
    series["ema_otimizado_walkforward"] = serie_otimizado
    magic = pd.read_csv("resultados_magic/backtest_cvm_diario.csv",
                        index_col=0, parse_dates=True)
    series["formula_magica_composto5"] = magic["composto5"]

    bh_universo = fechamento[universo].pct_change().mean(axis=1)
    ibov = fechamento["BOVA11"].pct_change()
    series = {nome: serie.loc[INICIO:] for nome, serie in series.items()}
    bh_universo, ibov = bh_universo.loc[INICIO:], ibov.loc[INICIO:]

    linhas = {}
    for nome, serie in series.items():
        m = portfolio_metrics(serie.dropna())
        alfa_bh, beta_bh = alfa_beta(serie, bh_universo)
        alfa_ibov, beta_ibov = alfa_beta(serie, ibov)
        linhas[nome] = {
            **m,
            "excesso_vs_bh_pp": round(m["cagr_%"]
                                      - portfolio_metrics(bh_universo)["cagr_%"], 2),
            "excesso_vs_ibov_pp": round(m["cagr_%"]
                                        - portfolio_metrics(ibov)["cagr_%"], 2),
            "alfa_vs_bh_%aa": alfa_bh, "beta_bh": beta_bh,
            "alfa_vs_ibov_%aa": alfa_ibov, "beta_ibov": beta_ibov,
        }
    for nome, bench in [("BENCH_bh_universo", bh_universo), ("BENCH_ibov_bova11", ibov)]:
        linhas[nome] = {**portfolio_metrics(bench.dropna())}

    tabela = pd.DataFrame(linhas).T.sort_values("sharpe_sobre_caixa",
                                                ascending=False)
    pd.set_option("display.width", 250)
    print(f"\n=== Mesma régua: {INICIO} até hoje, custo 10 bps, caixa 10% a.a. ===")
    print(tabela.round(2).to_string())
    tabela.to_csv("comparacao_mesma_regua.csv")


if __name__ == "__main__":
    main()
