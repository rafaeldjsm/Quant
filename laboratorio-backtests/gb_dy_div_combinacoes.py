"""Alinhar o melhor fundamentalista aos critérios técnicos.

Fundamentalista: top 10 por desconto do Gradient Boosting
log(EV), rebalanceamento anual em abril, 2020-2025.
Técnicos testados como exposição diária de cada ação escolhida,
resto em caixa a 10%/ano, custo de 10 bps por mudança de exposição:

- classificação logística de entrada: maior CAGR/excesso na
  comparação técnica em régua comum (comparacao_mesma_regua.csv);
- aceleração sobreposta fracionária: maior Sharpe e menor
  drawdown na família mês a mês, testada depois da tabela de
  mesma régua (estrategia_mes_a_mes_v2_resultado.csv);
- EMA 9/21: referência simples de tendência.

"Melhor técnico" depende do critério; ver
placar_consolidado_2026-12-18.md. Ao rodar, salva o resultado em
gb_dy_div_combinacoes_resultado.csv, além de imprimir.
"""

import sys

import numpy as np
import pandas as pd
import yfinance as yf

sys.path.insert(0, "../notebooks-check")
from ema_alinhamento import CAIXA_DIA
from ema_crossover import portfolio_metrics
from estrategia_mes_a_mes_v2 import sinal_ema, sinal_sobreposto
import ml_classifier
from ml_classifier import hysteresis_signal, walk_forward_ml
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
# Só a logística interessa aqui; evita treinar RF/GB em cada ação.
from sklearn.ensemble import HistGradientBoostingClassifier
ml_classifier.make_models = lambda: {
    "logistica_C0.1": make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)),
    "grad_boosting": HistGradientBoostingClassifier(
        max_depth=2, learning_rate=0.05, max_iter=200, random_state=42)}

CUSTO = 0.0010

if __name__ == "__main__":
    previsoes = pd.read_csv(
        "/home/hatch/workspace/your_files/notebooks-check/gb_dy_liquidez_previsoes.csv")
    escolhas = {}
    for ano, corte in previsoes.groupby("ano"):
        if 2020 <= ano <= 2025:
            escolhas[ano] = corte.nlargest(
                10, "desconto_dy_div_patrimonio")["stock"].tolist()
    tickers = sorted({t for lista in escolhas.values() for t in lista})
    print("Escolhas:", escolhas)
    bruto = yf.download([f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
                        start="2015-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))

    def carteira(sinal_fn=None) -> pd.Series:
        series = []
        for ano, lista in escolhas.items():
            inicio = pd.Timestamp(f"{ano}-04-15")
            fim = pd.Timestamp(f"{ano + 1}-04-15")
            por_ativo = []
            for ticker in lista:
                close = fechamento[ticker].dropna()
                retorno = close.pct_change()
                if sinal_fn is None:
                    posicao = pd.Series(1.0, index=close.index)
                else:
                    posicao = sinal_fn(close)
                mudanca = posicao.diff().abs().fillna(0)
                serie = (posicao * retorno
                         + (1 - posicao) * CAIXA_DIA - mudanca * CUSTO)
                por_ativo.append(serie.loc[inicio:fim])
            series.append(pd.concat(por_ativo, axis=1).mean(axis=1))
        return pd.concat(series).sort_index()

    sinais_logistica, sinais_gb = {}, {}
    for ticker in tickers:
        close = fechamento[ticker].dropna()
        probs = walk_forward_ml(close, volume[ticker])["probs"]
        sinais_logistica[ticker] = hysteresis_signal(
            probs["logistica_C0.1"].dropna()).shift(1)
        sinais_gb[ticker] = hysteresis_signal(
            probs["grad_boosting"].dropna()).shift(1)
    # Cruzamento de EMA com inclinação positiva da média rápida.
    def sinal_cruzamento(close, rapida, lenta):
        ema_r = close.ewm(span=rapida, adjust=False).mean()
        ema_l = close.ewm(span=lenta, adjust=False).mean()
        return ((ema_r > ema_l) & (ema_r > ema_r.shift(5))).astype(float).shift(1)

    pares = [(r, l) for r in (3, 5, 9, 12, 21)
             for l in (21, 34, 50, 100, 200) if r < l]
    resultados_pares = {}
    for par in pares:
        sinais = {t: sinal_cruzamento(fechamento[t].dropna(), *par)
                  for t in tickers}
        serie = carteira(lambda c, sinais=sinais:
                         sinais[c.name].reindex(c.index).fillna(0.0))
        resultados_pares[par] = serie
    melhor_par = max(resultados_pares,
                     key=lambda par: portfolio_metrics(
                         resultados_pares[par].dropna())["sharpe_sobre_caixa"])
    print("Melhor par no período inteiro (otimização dentro da amostra):",
          melhor_par)
    for par in sorted(resultados_pares, key=lambda par: -portfolio_metrics(
            resultados_pares[par].dropna())["sharpe_sobre_caixa"])[:5]:
        m = portfolio_metrics(resultados_pares[par].dropna())
        print(f"par {par}: CAGR {m['cagr_%']:.1f}% Sharpe "
              f"{m['sharpe_sobre_caixa']:.2f} DD {m['max_drawdown_%']:.1f}%")
    # Walk-forward: a cada ano, escolhe o par pelo Sharpe dos anos
    # anteriores da própria carteira; primeiro ano usa EMA 9/21.
    series_wf = []
    for ano in sorted(escolhas):
        anteriores = [resultados_pares[par].loc[:"2020-04-14"]
                      if ano == 2020 else
                      resultados_pares[par].loc["2020-04-15":f"{ano}-04-14"]
                      for par in pares]
        if ano == 2020:
            par_ano = (9, 21)
        else:
            par_ano = max(pares, key=lambda par: portfolio_metrics(
                resultados_pares[par].loc[
                    "2020-04-15":f"{ano}-04-14"].dropna())["sharpe_sobre_caixa"])
        print(f"Ano {ano}: par walk-forward {par_ano}")
        series_wf.append(resultados_pares[par_ano].loc[
            f"{ano}-04-15":f"{ano + 1}-04-15"])
    serie_cruzamento_wf = pd.concat(series_wf).sort_index()
    bova = fechamento["BOVA11"].pct_change().loc["2020-04-15":"2026-04-15"]
    linhas = []
    for nome, serie in [
            ("fundamentalista_puro", carteira()),
            ("fundamentalista_aceleracao", carteira(
                lambda c: sinal_sobreposto(c, fracionario=True))),
            ("fundamentalista_ema", carteira(sinal_ema)),
            ("fundamentalista_logistica", carteira(
                lambda c: sinais_logistica[c.name].reindex(c.index)
                .fillna(0.0))),
            ("fundamentalista_gb_classificador", carteira(
                lambda c: sinais_gb[c.name].reindex(c.index).fillna(0.0))),
            ("fundamentalista_cruzamento_inclinacao_otimizado",
             resultados_pares[melhor_par]),
            ("fundamentalista_cruzamento_inclinacao_walkforward",
             serie_cruzamento_wf),
            ("fundamentalista_tendencia", carteira(
                lambda c: (c.rolling(20).mean()>c.rolling(100).mean()).astype(float).shift(1))),
            ("bova11", bova)]:
        m = portfolio_metrics(serie.dropna())
        sem_2020 = serie.loc["2021-04-15":].dropna()
        cagr_sem = (1 + sem_2020).prod() ** (252 / len(sem_2020)) - 1
        print(f"{nome}: CAGR {m['cagr_%']:.1f}% sem2020 {cagr_sem:.1%} "
              f"vol {m['vol_anual_%']:.1f}% Sharpe {m['sharpe_sobre_caixa']:.2f} "
              f"drawdown {m['max_drawdown_%']:.1f}%")
        # Persistir o resultado: número só no chat se perde entre
        # conversas, que foi justamente a queixa que gerou o placar.
        linhas.append({
            "carteira": nome,
            "cagr_%": m["cagr_%"],
            "cagr_sem_2020_%": cagr_sem * 100,
            "vol_anual_%": m["vol_anual_%"],
            "sharpe_sobre_caixa": m["sharpe_sobre_caixa"],
            "drawdown_%": m["max_drawdown_%"],
        })
    pd.DataFrame(linhas).to_csv(
        "gb_dy_div_combinacoes_resultado.csv", index=False)
