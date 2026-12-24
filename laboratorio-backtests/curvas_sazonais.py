"""Curvas das estratégias sazonais contra o BOVA11, mesma origem.

Sugestão registrada em 24/12/2026: plotar a curva da estratégia e a
do IBOV (aqui o BOVA11, mesmo benchmark dos testes) partindo da
mesma origem, base 100, com os custos dentro da plotagem. É a
verificação visual que a tabela de CAGR não dá: dá para ver onde a
estratégia ganha, onde só fica em caixa e quanto o giro cobra.

Régua, igual à dos testes originais (`sazonalidades.py` e
`varejo_festivo.py`), com um acréscimo declarado, o custo:

- Sazonalidades no BOVA11, 2009 a abr/2026. Varejo festivo na
  cesta equiponderada de oito varejistas, jan/2015 a abr/2026.
- Fora do mercado, caixa a 10%/ano. Retornos em CAGR geométrico.
- Custo de 10 bps por entrada e por saída sobre a posição total,
  cobrado no dia da troca. O buy & hold do BOVA11 paga a entrada
  inicial na mesma regra, para a origem ser a mesma de verdade.
- Na cesta de varejo, o custo é sobre a posição total na entrada e
  na saída do mês; o rebalanceamento diário implícito da cesta
  equiponderada segue sem custo, limitação declarada.
- Posição pelo calendário do próprio dia, como no teste original:
  a regra é conhecida antes, não há lookahead.

Saídas: `curvas_sazonalidades_bova11.png`,
`curvas_varejo_festivo.png` (e `.svg` para o GitHub) e
`curvas_sazonais_resultado.csv`,
com CAGR bruto e líquido lado a lado para o arrasto do custo ficar
explícito. Pesquisa sem dinheiro real, sem recomendação.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

AQUI = Path(__file__).resolve().parent
CAIXA_DIARIO = 1.10 ** (1 / 252) - 1
CUSTO = 10 / 10_000  # 10 bps por entrada ou saída
TICKERS_VAREJO = ["MGLU3", "LREN3", "CEAB3", "VIVA3",
                  "LJQQ3", "SBFG3", "ALPA4", "AMER3"]


def baixar_retornos(tickers: list[str], inicio: str) -> pd.DataFrame:
    """Retornos diários ajustados, mesmo recorte dos testes."""
    precos = yf.download(
        [f"{t}.SA" for t in tickers], start=inicio, end="2026-04-16",
        auto_adjust=True, progress=False)["Close"]
    precos.columns = [c.replace(".SA", "") for c in precos.columns]
    return precos.pct_change()


def curva(retorno_ativo: pd.Series, dentro: pd.Series,
          custo: float = CUSTO) -> pd.Series:
    """Patrimônio base 100 da estratégia, líquido de custos.

    Dentro rende o ativo, fora rende o caixa, e cada troca de
    posição paga `custo` sobre o patrimônio no dia da troca. A
    primeira entrada também paga, igual ao buy & hold.
    """
    pos = dentro.astype(float)
    giro = pos.diff().abs().fillna(pos.iloc[0])
    diario = pos * retorno_ativo + (1 - pos) * CAIXA_DIARIO \
        - giro * custo
    return 100 * (1 + diario).cumprod()


def cagr(curva_patrimonio: pd.Series) -> float:
    """CAGR geométrico em %, 252 pregões por ano."""
    anos = len(curva_patrimonio) / 252
    return 100 * ((curva_patrimonio.iloc[-1] / 100) ** (1 / anos) - 1)


def drawdown(curva_patrimonio: pd.Series) -> float:
    """Maior queda do pico, em %."""
    return 100 * (curva_patrimonio / curva_patrimonio.cummax() - 1).min()


def estrategias_bova11(ret: pd.Series) -> dict[str, pd.Series]:
    """Posições das regras sazonais no BOVA11, como no original."""
    mes, dia, semana = ret.index.month, ret.index.day, ret.index.dayofweek
    return {
        "Sell in May (nov–abr)": pd.Series(
            mes.isin([11, 12, 1, 2, 3, 4]), index=ret.index),
        "Efeito janeiro": pd.Series(mes == 1, index=ret.index),
        "Santa rally (dezembro)": pd.Series(mes == 12, index=ret.index),
        "Turn of month (dias 28–31 e 1–3)": pd.Series(
            dia.isin([1, 2, 3, 28, 29, 30, 31]), index=ret.index),
        "Fora às segundas": pd.Series(semana != 0, index=ret.index),
        "Fora em outubro": pd.Series(mes != 10, index=ret.index),
    }


def estrategias_varejo(indice: pd.DatetimeIndex) -> dict[str, pd.Series]:
    """Posições da cesta de varejo nos meses festivos."""
    mes = indice.month
    return {
        "Cesta só em maio": pd.Series(mes == 5, index=indice),
        "Cesta em novembro–dezembro": pd.Series(
            mes.isin([11, 12]), index=indice),
        "Cesta só em dezembro": pd.Series(mes == 12, index=indice),
        "Cesta em maio + dezembro": pd.Series(
            mes.isin([5, 12]), index=indice),
    }


def plotar(ret_ativo: pd.Series, ret_bova: pd.Series,
           estrategias: dict[str, pd.Series], titulo: str,
           arquivo: Path, rotulo_ativo: str) -> list[dict]:
    """Painéis estratégia líquida × BOVA11, base 100, escala log.

    Devolve as linhas do CSV de resultados, com o CAGR bruto ao
    lado do líquido para o custo aparecer em número, não só na
    curva.
    """
    bench = curva(ret_bova, pd.Series(True, index=ret_bova.index))
    n = len(estrategias)
    colunas = 2
    linhas = int(np.ceil(n / colunas))
    fig, eixos = plt.subplots(linhas, colunas, figsize=(11, 3.1 * linhas),
                              sharex=True, sharey=True)
    fig.suptitle(titulo, fontsize=13)
    registros = []
    for eixo, (nome, dentro) in zip(np.ravel(eixos), estrategias.items()):
        liq = curva(ret_ativo, dentro)
        bruto = curva(ret_ativo, dentro, custo=0.0)
        trocas_ano = float(dentro.astype(float).diff().abs().sum()
                           / (len(dentro) / 252))
        eixo.plot(bench.index, bench, color="0.55", lw=1.2,
                  label=f"BOVA11 buy & hold ({cagr(bench):.1f}% a.a.)")
        eixo.plot(liq.index, liq, color="#14532d", lw=1.6,
                  label=f"{rotulo_ativo} ({cagr(liq):.1f}% a.a.)")
        eixo.set_yscale("log")
        eixo.set_title(f"{nome} — exposição {dentro.mean():.0%}, "
                       f"{trocas_ano:.0f} trocas/ano", fontsize=10)
        eixo.grid(True, which="major", alpha=0.25)
        eixo.legend(fontsize=8, loc="upper left")
        registros.append({
            "estrategia": nome,
            "cagr_liquido_pct": round(cagr(liq), 2),
            "cagr_bruto_pct": round(cagr(bruto), 2),
            "arrasto_custo_pp": round(cagr(bruto) - cagr(liq), 2),
            "cagr_bova11_pct": round(cagr(bench), 2),
            "excesso_pp": round(cagr(liq) - cagr(bench), 2),
            "drawdown_liquido_pct": round(drawdown(liq), 1),
            "exposicao_pct": round(100 * float(dentro.mean()), 1),
            "trocas_por_ano": round(trocas_ano, 1),
            "valor_final_base100": round(float(liq.iloc[-1]), 1),
            "bova11_final_base100": round(float(bench.iloc[-1]), 1),
        })
    fig.text(0.01, 0.005,
             "Base 100 na mesma origem, escala log. Caixa a 10%/ano fora "
             "do mercado; custo de 10 bps por entrada e por saída, "
             "inclusive na entrada inicial do BOVA11.",
             fontsize=8, color="0.35")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    fig.savefig(arquivo, dpi=150)
    fig.savefig(arquivo.with_suffix(".svg"))  # SVG é o que o GitHub renderiza no post
    plt.close(fig)
    return registros


def main() -> None:
    """Gera os dois gráficos e o CSV, imprimindo a leitura."""
    ret_bova = baixar_retornos(["BOVA11"], "2009-01-01")["BOVA11"].dropna()
    registros = plotar(
        ret_bova, ret_bova, estrategias_bova11(ret_bova),
        "Sazonalidades no BOVA11 × buy & hold, líquido de custos",
        AQUI / "curvas_sazonalidades_bova11.png", "Estratégia líquida")

    dados = baixar_retornos(TICKERS_VAREJO + ["BOVA11"], "2015-01-01")
    cesta = dados[TICKERS_VAREJO].mean(axis=1, skipna=True)
    quadro = pd.DataFrame({"cesta": cesta,
                           "bova": dados["BOVA11"]}).dropna()
    registros += plotar(
        quadro["cesta"], quadro["bova"],
        estrategias_varejo(quadro.index),
        "Varejo festivo × BOVA11, líquido de custos",
        AQUI / "curvas_varejo_festivo.png", "Cesta líquida")

    resultado = pd.DataFrame(registros)
    resultado.to_csv(AQUI / "curvas_sazonais_resultado.csv", index=False)
    print(resultado.to_string(index=False))


if __name__ == "__main__":
    main()
