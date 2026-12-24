"""Curiosidade registrado: 5 pares mais descorrelacionados por ano.

Correlação dos retornos diários do ano anterior ao corte de abril,
pares disjuntos de menor correlação, compra das 10 empresas
equiponderadas por 12 meses. Não é estratégia, é curiosidade.
"""

import itertools

import numpy as np
import pandas as pd
import yfinance as yf

import valor_intrinseco_backtest as valor

if __name__ == "__main__":
    painel = pd.read_csv("dcf_previsoes.csv")
    tickers = sorted(painel["stock"].unique())
    bruto = yf.download([f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
                        start="2019-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    retornos_ano, linhas = {}, []
    for ano, grupo in painel.groupby("ano"):
        universo = [t for t in grupo["stock"] if t in fechamento]
        janela = fechamento[universo].loc[
            f"{ano - 1}-04-15":f"{ano}-04-15"].pct_change()
        janela = janela.dropna(axis=1, thresh=200)
        corr = janela.corr()
        pares = sorted(
            (corr.loc[a, b], a, b)
            for a, b in itertools.combinations(corr.columns, 2)
            if np.isfinite(corr.loc[a, b]))
        usados, selecao = set(), []
        for correlacao, a, b in pares:
            if a not in usados and b not in usados:
                selecao += [a, b]
                usados |= {a, b}
                linhas.append({"ano": ano, "par": f"{a}-{b}",
                               "correlacao": correlacao})
            if len(selecao) >= 10:
                break
        retornos_ano[ano] = grupo.set_index("stock")[
            "retorno_12m"].reindex(selecao).mean()
    retornos = (1 + pd.Series(retornos_ano)) * 0.9975 - 1
    bova = painel.groupby("ano")["retorno_bova11"].first()
    universo = painel.groupby("ano")["retorno_12m"].mean()
    m = valor.metricas(retornos, bova)
    sem = retornos.loc[2021:]
    print(pd.DataFrame(linhas).to_string(index=False))
    print(retornos)
    print(f"CAGR {m['cagr']:.1%} sem2020 "
          f"{(1 + sem).prod() ** (1 / len(sem)) - 1:.1%} "
          f"excesso BOVA {m['cagr'] - valor.metricas(bova, bova)['cagr']:+.1%} "
          f"excesso universo "
          f"{m['cagr'] - valor.metricas(universo, bova)['cagr']:+.1%} "
          f"beta {m['beta']:.2f} alfa {m['alfa']:.1%}")
    pd.DataFrame(linhas).to_csv("pares_descorrelacionados.csv", index=False)
    # Resumo salvo em CSV: o resultado da rodada não fica só no chat.
    pd.DataFrame([{
        "cagr_%": 100 * m["cagr"],
        "cagr_sem2020_%": 100 * ((1 + sem).prod() ** (1 / len(sem)) - 1),
        "excesso_bova_pp": 100 * (m["cagr"]
                                  - valor.metricas(bova, bova)["cagr"]),
        "excesso_universo_pp": 100 * (m["cagr"] - valor.metricas(
            universo, bova)["cagr"]),
        "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"],
        **{f"retorno_{ano}_%": 100 * r for ano, r in retornos.items()},
    }]).to_csv("pares_descorrelacionados_resultado.csv", index=False)
