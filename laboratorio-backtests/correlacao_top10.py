"""Correlação entre os papéis da top 10 do descasamento (corte jan/2027).

Mesma janela da fronteira eficiente: preços ajustados yfinance de
03/07/2025 a 30/12/2026 (janela comum completa, limitada pela NATU3),
retornos log diários, correlação de Pearson amostral.

Saídas: correlacao_top10.csv (matriz), correlacao_top10_pares.csv
(pares ordenados), correlacao_top10.png (heatmap ordenado por
agrupamento hierárquico) e correlacao_top10.md (leitura).
Nada adotado; paper equiponderado intacto.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.cluster.hierarchy import linkage, leaves_list
from scipy.spatial.distance import squareform

TICKERS = "AXIA3 YDUQ3 MOTV3 HAPV3 RIAA3 DASA3 RAIL3 RADL3 NATU3 VULC3".split()
BASE = "/home/hatch/workspace/your_files/backtest-lab"


def main() -> None:
    # BOVA11 entra no download e no dropna só para reproduzir exatamente
    # a janela da fronteira eficiente (371 retornos).
    simbolos = [f"{t}.SA" for t in TICKERS + ["BOVA11"]]
    precos = yf.download(
        simbolos, start="2025-07-03", end="2027-01-01",
        auto_adjust=True, progress=False,
    )["Close"]
    precos.columns = [c.replace(".SA", "") for c in precos.columns]
    precos = precos.dropna()[TICKERS]
    retornos = np.log(precos / precos.shift(1)).dropna()
    print(f"Janela: {precos.index.min().date()} a {precos.index.max().date()}, "
          f"{len(retornos)} retornos diários")

    corr = retornos.corr(method="pearson")
    corr.to_csv(f"{BASE}/correlacao_top10.csv")

    pares = []
    for i, a in enumerate(TICKERS):
        for b in TICKERS[i + 1:]:
            pares.append({"par": f"{a}-{b}", "correlacao": corr.loc[a, b]})
    pares = pd.DataFrame(pares).sort_values("correlacao", ascending=False)
    pares.to_csv(f"{BASE}/correlacao_top10_pares.csv", index=False)
    print(pares.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(f"AXIA3-MOTV3: {corr.loc['AXIA3', 'MOTV3']:.3f}")
    print(f"Correlação média dos 45 pares: {pares['correlacao'].mean():.3f}; "
          f"mediana {pares['correlacao'].median():.3f}; "
          f"mínima {pares['correlacao'].min():.3f}; "
          f"máxima {pares['correlacao'].max():.3f}")

    # N efetivo de apostas da equiponderada: razão de participação dos
    # autovalores da matriz de correlação, (soma λ)^2 / soma λ^2.
    # Vale 10 se correlações forem zero e 1 se todos andarem juntos.
    autovalores = np.linalg.eigvalsh(corr.values)
    n_efetivo = float(autovalores.sum() ** 2 / np.sum(autovalores ** 2))
    print(f"N efetivo (autovalores): {n_efetivo:.2f}")
    print("Autovalores:", np.round(np.sort(autovalores)[::-1], 2))

    # Razão de diversificação: volatilidade média individual dividida
    # pela volatilidade da equiponderada, na mesma janela.
    vol_ind = retornos.std() * np.sqrt(252)
    vol_cart = retornos.mean(axis=1).std() * np.sqrt(252)
    print(f"Vol média individual: {vol_ind.mean():.1%}; "
          f"vol equiponderada: {vol_cart:.1%}; "
          f"razão de diversificação: {vol_ind.mean() / vol_cart:.2f}")

    # Heatmap com papéis ordenados por agrupamento hierárquico
    # (distância = sqrt((1-corr)/2)), para blocos aparecerem juntos.
    dist = np.sqrt(np.clip((1 - corr.values) / 2, 0, None))
    ordem = leaves_list(linkage(squareform(dist, checks=False), method="average"))
    rotulos = [TICKERS[i] for i in ordem]
    matriz = corr.values[np.ix_(ordem, ordem)]

    fig, ax = plt.subplots(figsize=(9, 7.5))
    imagem = ax.imshow(matriz, cmap="RdYlBu_r", vmin=-0.2, vmax=1.0)
    ax.set_xticks(range(len(rotulos)), rotulos, rotation=45, ha="left")
    ax.set_yticks(range(len(rotulos)), rotulos)
    for i in range(len(rotulos)):
        for j in range(len(rotulos)):
            valor = matriz[i, j]
            cor = "white" if valor > 0.62 else "black"
            ax.text(j, i, f"{valor:.2f}", ha="center", va="center",
                    fontsize=9, color=cor)
    ax.set_title("Correlação dos retornos diários — top 10 descasamento jan/2027\n"
                 f"janela comum {precos.index.min().date()} a "
                 f"{precos.index.max().date()}, {len(retornos)} pregões, "
                 "papéis agrupados por semelhança")
    fig.colorbar(imagem, ax=ax, shrink=0.85, label="Correlação de Pearson")
    fig.tight_layout()
    fig.savefig(f"{BASE}/correlacao_top10.png", dpi=160)
    print("Heatmap salvo.")


if __name__ == "__main__":
    main()
