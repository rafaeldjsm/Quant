#!/usr/bin/env python3
"""
Fórmula Mágica com EBIT suavizado por média móvel de 3 e 5 anos.

Hipótese registrada em 14/12/2026): usar a média de 3+ anos do lucro
operacional no numerador reduz a seleção de cíclicas no pico do lucro,
que aparecem baratas (EBIT/EV alto) e rentáveis (ROC alto) justamente
antes de reverter. É a lógica do CAPE de Shiller aplicada ao ranking.

Desenho: idêntico ao magic_backtest_cvm.py (DFP versão 1 point-in-time,
rebalanceamento anual em abril, top 20 equiponderado, custo 25 bps),
mudando só o numerador:
- ebit_1ano: EBIT do último exercício (replica o original);
- ebit_media3: média dos 3 últimos exercícios;
- ebit_media5: média dos 5 últimos exercícios.
Denominadores (EV, capital investido) continuam os atuais.
Exige histórico completo da janela; para isolar o efeito da suavização
do efeito de encolher o universo, o ebit_1ano também é rodado restrito
ao universo com 5 anos de histórico (ebit_1ano_universo5).

Ressalvas: média nominal sem correção inflacionária subestima o lucro
recente; empresas em crescimento estrutural são penalizadas; quebras
estruturais (M&A, mudança de negócio) contaminam a média.
"""

from __future__ import annotations

import pandas as pd

from ema_crossover import portfolio_metrics
from magic_backtest_cvm import (CUSTO_BPS, TOP_N, baixar_precos, extrair_dfp,
                                mapa_tickers, montar_universo, selecionar)

JANELAS = {"ebit_1ano": 1, "ebit_media3": 3, "ebit_media5": 5}


def ebit_medio(dfps: dict[int, pd.DataFrame], ano_dfp: int,
               janela: int) -> pd.Series:
    """Média do EBIT dos `janela` exercícios até ano_dfp, por CD_CVM.

    Só entram empresas com EBIT presente em todos os anos da janela.
    """
    series = []
    for ano in range(ano_dfp - janela + 1, ano_dfp + 1):
        dfp = dfps.get(ano)
        if dfp is None:
            return pd.Series(dtype=float)
        serie = dfp.set_index("CD_CVM")["ebit"]
        series.append(serie[~serie.index.duplicated()])
    tabela = pd.concat(series, axis=1)
    # exige ao menos janela-1 anos presentes: histórico completo
    # encolheria demais o universo nos primeiros anos
    return tabela.mean(axis=1).where(tabela.notna().sum(axis=1) >= janela - 1)


def main() -> None:
    mapa = mapa_tickers()
    # DFPs desde 2011 para a média de 5 anos já existir em 2016
    dfps = {ano: extrair_dfp(ano) for ano in range(2011, 2026)}
    fechamento, ajustado, volume = baixar_precos(sorted(mapa["stock"].unique()))
    retornos = ajustado.pct_change()

    variantes = list(JANELAS) + ["ebit_1ano_universo5"]
    carteiras: dict[str, dict[int, list[str]]] = {v: {} for v in variantes}
    for ano in range(2016, 2027):
        data_reb = pd.Timestamp(f"{ano}-04-15")
        universo = montar_universo(data_reb, dfps[ano - 1], mapa,
                                   fechamento, volume)
        if len(universo) < TOP_N:
            continue
        medias = {nome: ebit_medio(dfps, ano - 1, janela)
                  for nome, janela in JANELAS.items()}
        for nome, media in medias.items():
            u = universo.copy()
            u["ebit_usado"] = u["CD_CVM"].map(media)
            u = u[u["ebit_usado"] > 0].copy()
            u["earnings_yield"] = u["ebit_usado"] / u["ev"]
            u["roc"] = u["ebit_usado"] / u["capital_investido"]
            carteiras[nome][ano] = selecionar(
                u, {"earnings_yield": False, "roc": False})
            print(f"{ano} {nome}: universo {len(u)}")
        # controle: EBIT de 1 ano, mas só no universo com 5 anos de histórico
        u = universo[universo["CD_CVM"].isin(
            medias["ebit_media5"].dropna().index)].copy()
        carteiras["ebit_1ano_universo5"][ano] = selecionar(
            u, {"earnings_yield": False, "roc": False})

    datas = retornos.loc["2016-04-15":].index
    resultado = {}
    for variante, por_ano in carteiras.items():
        serie = pd.Series(0.0, index=datas)
        anterior: set[str] = set()
        giros = []
        for ano, papeis in sorted(por_ano.items()):
            inicio = pd.Timestamp(f"{ano}-04-15")
            fim = pd.Timestamp(f"{ano + 1}-04-15")
            trecho = retornos.loc[inicio:fim,
                                  [p for p in papeis if p in retornos.columns]]
            if trecho.empty:
                continue
            diario = trecho.mean(axis=1).fillna(0.0)
            giro = len(set(papeis) ^ anterior) / (2 * TOP_N) if anterior else 1.0
            giros.append(giro)
            diario.iloc[0] -= giro * CUSTO_BPS / 10_000
            serie.loc[diario.index] = diario
            anterior = set(papeis)
        resultado[variante] = serie
        print(f"{variante}: giro médio anual {sum(giros)/len(giros):.1%}")
    resultado["bova11"] = retornos.loc[datas, "BOVA11"].fillna(0.0)

    tabela = pd.DataFrame({nome: portfolio_metrics(serie)
                           for nome, serie in resultado.items()}).T
    print("\n=== Abril/2016 até hoje, top 20, custo 25 bps ===")
    print(tabela.to_string())

    print("\n=== Subperíodos (acumulado) ===")
    for rotulo, ini, fim in [("2016-2019", "2016-04-15", "2019-12-31"),
                             ("2020-2021", "2020-01-01", "2021-12-31"),
                             ("2022-hoje", "2022-01-01", "2026-12-31")]:
        linha = {nome: (1 + serie.loc[ini:fim]).prod() - 1
                 for nome, serie in resultado.items()}
        print(rotulo, {k: f"{v:.1%}" for k, v in linha.items()})

    pd.DataFrame(resultado).to_csv("resultados_magic/media_movel_diario.csv")
    tabela.to_csv("resultados_magic/media_movel_resumo.csv")
    for variante, por_ano in carteiras.items():
        print(variante, {ano: papeis for ano, papeis in sorted(por_ano.items())
                         if ano >= 2025})


if __name__ == "__main__":
    main()
