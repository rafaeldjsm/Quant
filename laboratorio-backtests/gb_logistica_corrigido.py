"""GB top10 + logística com painel corrigido (21/12/2026).

Mesma régua do teste nulo: cortes abril 2020-2025, vaga de 10%,
caixa a 10%/ano, custo 10 bps, hiperparâmetros da logística fixos.
Reusa montar_segmentos/retorno_carteira de teste_nulo_entradas.py
trocando só o CSV de previsões pelo corrigido. Reporta completo e
sem 2020, excesso contra BOVA11 e buy & hold do próprio top10.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

import teste_nulo_entradas as tn

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"


def serie_carteira(indices, segmentos, posicoes):
    """Retorno diário + datas, a partir dos segmentos."""
    mudancas = []
    for seg, pos in zip(segmentos, posicoes):
        mud = np.abs(np.diff(pos, prepend=pos[0]))
        mud[0] = seg.mudanca_real[0]
        mudancas.append(mud)
    retorno = tn.retorno_carteira(indices, segmentos, posicoes, mudancas)
    datas = pd.DatetimeIndex(np.concatenate(
        [indices[a].to_numpy() for a in sorted(indices)]))
    return pd.Series(retorno, index=datas)


if __name__ == "__main__":
    tn.PREVISOES = NB / "valor_intrinseco_previsoes_corrigido.csv"
    # montar_segmentos lê desconto_ev_gradient_boosting; o CSV
    # corrigido usa desconto_ev_gb. Alias em arquivo temporário.
    prev = pd.read_csv(tn.PREVISOES)
    prev["desconto_ev_gradient_boosting"] = prev["desconto_ev_gb"]
    tmp = AQUI / "_previsoes_corrigido_alias.csv"
    prev.to_csv(tmp, index=False)
    tn.PREVISOES = tmp
    indices, segmentos = tn.montar_segmentos()
    pos_real = [s.posicao for s in segmentos]
    pos_bh = [np.ones_like(s.posicao) for s in segmentos]
    logistica = serie_carteira(indices, segmentos, pos_real)
    buy_hold = serie_carteira(indices, segmentos, pos_bh)
    bruto = yf.download(["BOVA11.SA"], start="2020-04-15",
                        end="2026-04-16", auto_adjust=True,
                        progress=False)
    bova = bruto["Close"].iloc[:, 0].pct_change().dropna()
    linhas = []
    for rotulo, serie in [("gb_logistica_corrigido", logistica),
                          ("buy_hold_top10_corrigido", buy_hold),
                          ("bova11", bova)]:
        m = tn.metricas(serie.dropna().to_numpy())
        sem = serie.loc["2021-04-15":].dropna()
        cagr_sem = (1 + sem).prod() ** (252 / len(sem)) - 1
        linhas.append({"carteira": rotulo, **m,
                       "cagr_sem2020_%": 100 * cagr_sem,
                       "exposicao_media_%": 100 * np.mean(
                           np.concatenate(pos_real))
                       if rotulo.startswith("gb") else 100.0})
        print(rotulo, {k: round(v, 2) for k, v in linhas[-1].items()
                       if isinstance(v, float)})
    resultado = pd.DataFrame(linhas)
    base = resultado.set_index("carteira")
    for coluna in ("cagr_%", "cagr_sem2020_%"):
        resultado[f"excesso_bova_{coluna}"] = (
            resultado[coluna] - base.loc["bova11", coluna])
        resultado[f"excesso_buyhold_{coluna}"] = (
            resultado[coluna] - base.loc["buy_hold_top10_corrigido", coluna])
    resultado.to_csv(AQUI / "gb_logistica_corrigido_resultado.csv",
                     index=False)
    print(resultado.round(2).to_string(index=False))
    tmp.unlink()
