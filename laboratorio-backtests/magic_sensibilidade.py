#!/usr/bin/env python3
"""
Sensibilidade da Fórmula Mágica (CVM point-in-time) ao tamanho da carteira.

Pergunta de robustez, não de otimização: o resultado com 20 nomes
(magic_backtest_cvm.py) depende desse N arbitrário? Testa N = 10..30
com exatamente o mesmo desenho — mesmo universo, ranking Greenblatt
(EBIT/EV + ROC), rebalanceamento anual em abril, custo de 25 bps
sobre o giro. Escolher o "melhor" N nesta mesma amostra seria
overfitting; o que interessa é se a curva é suave ou um pico isolado.

Uso:  python magic_sensibilidade.py   (na pasta do laboratório)
Saída: resultados_magic/sensibilidade_topn.csv
"""
from __future__ import annotations

import pandas as pd

import magic_backtest_cvm as mb
from ema_crossover import portfolio_metrics

TAMANHOS = [10, 15, 20, 25, 30]
SUBPERIODOS = {
    "2016_2019": ("2016-04-15", "2019-12-31"),
    "2020_2021": ("2020-01-01", "2021-12-31"),
    "2022_hoje": ("2022-01-01", None),
}


def serie_carteira(carteiras: dict[int, list[str]], retornos: pd.DataFrame,
                   datas: pd.DatetimeIndex, top_n: int) -> tuple[pd.Series, float]:
    serie = pd.Series(0.0, index=datas)
    anterior: set[str] = set()
    giros = []
    for ano, papeis in sorted(carteiras.items()):
        trecho = retornos.loc[pd.Timestamp(f"{ano}-04-15"):
                              pd.Timestamp(f"{ano + 1}-04-15"),
                              [p for p in papeis if p in retornos.columns]]
        if trecho.empty:
            continue
        diario = trecho.mean(axis=1).fillna(0.0)
        giro = (len(set(papeis) ^ anterior)
                / (len(papeis) + len(anterior))) if anterior else 1.0
        giros.append(giro)
        diario.iloc[0] -= giro * mb.CUSTO_BPS / 10_000
        serie.loc[diario.index] = diario
        anterior = set(papeis)
    return serie, float(pd.Series(giros[1:]).mean()) if len(giros) > 1 else 1.0


def main() -> None:
    mapa = mb.mapa_tickers()
    dfps = {ano: mb.extrair_dfp(ano) for ano in mb.ANOS_DFP}
    fechamento, ajustado, volume = mb.baixar_precos(sorted(mapa["stock"].unique()))
    retornos = ajustado.ffill().pct_change()  # mesmo tratamento do backtest original
    datas = retornos.loc["2016-04-15":].index

    universos = {}
    for ano in range(2016, 2027):
        if ano - 1 in dfps:
            universos[ano] = mb.montar_universo(
                pd.Timestamp(f"{ano}-04-15"), dfps[ano - 1], mapa,
                fechamento, volume)

    linhas = []
    series = {}
    for top_n in TAMANHOS:
        mb.TOP_N = top_n  # selecionar() lê o global do módulo
        # nos primeiros anos o universo elegível é menor que 30
        # (26 em 2016, 27 em 2017): a carteira é min(N, universo),
        # nunca ano excluído com retorno zero
        carteiras = {ano: mb.selecionar(u, mb.VARIANTES["greenblatt"])
                     for ano, u in universos.items()}
        serie, giro_medio = serie_carteira(carteiras, retornos, datas, top_n)
        series[f"top{top_n}"] = serie
        linha = {"carteira": f"greenblatt_top{top_n}",
                 "giro_medio_anual": round(giro_medio, 3),
                 **{k: round(v, 3) for k, v in portfolio_metrics(serie).items()}}
        for nome, (ini, fim) in SUBPERIODOS.items():
            trecho = serie.loc[ini:fim] if fim else serie.loc[ini:]
            linha[f"acum_{nome}_%"] = round(((1 + trecho).prod() - 1) * 100, 1)
        linhas.append(linha)

    bova = retornos.loc[datas, "BOVA11"].fillna(0.0)
    series["bova11"] = bova
    linha = {"carteira": "bova11", "giro_medio_anual": None,
             **{k: round(v, 3) for k, v in portfolio_metrics(bova).items()}}
    for nome, (ini, fim) in SUBPERIODOS.items():
        trecho = bova.loc[ini:fim] if fim else bova.loc[ini:]
        linha[f"acum_{nome}_%"] = round(((1 + trecho).prod() - 1) * 100, 1)
    linhas.append(linha)

    tabela = pd.DataFrame(linhas)
    print(tabela.to_string(index=False))
    tabela.to_csv("resultados_magic/sensibilidade_topn.csv", index=False)
    pd.DataFrame(series).to_csv("resultados_magic/sensibilidade_topn_diario.csv")

    # Diagnóstico por faixa de ranking (pós-hoc, só para checar
    # monotonicidade do sinal — NÃO é uma estratégia nova):
    # um fator real deveria render de forma aproximadamente
    # decrescente da faixa 1-10 para a 21-30.
    mb.TOP_N = 30
    top30 = {ano: mb.selecionar(u, mb.VARIANTES["greenblatt"])
             for ano, u in universos.items()}
    faixas = []
    for nome, ini, fim in [("ranks_1_10", 0, 10), ("ranks_11_20", 10, 20),
                           ("ranks_21_30", 20, 30)]:
        cart = {ano: papeis[ini:fim] for ano, papeis in top30.items()}
        serie, giro = serie_carteira(cart, retornos, datas, fim - ini)
        linha = {"faixa": nome, "giro_medio_anual": round(giro, 3),
                 **{k: round(v, 3)
                    for k, v in portfolio_metrics(serie).items()}}
        for rotulo, (ini_p, fim_p) in SUBPERIODOS.items():
            trecho = serie.loc[ini_p:fim_p] if fim_p else serie.loc[ini_p:]
            linha[f"acum_{rotulo}_%"] = round(((1 + trecho).prod() - 1) * 100, 1)
        faixas.append(linha)
    tabela_faixas = pd.DataFrame(faixas)
    print("\n", tabela_faixas.to_string(index=False))
    tabela_faixas.to_csv("resultados_magic/sensibilidade_faixas.csv",
                         index=False)


if __name__ == "__main__":
    main()
