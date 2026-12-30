"""Cauda de canguru de Elder nas escolhas do Gradient Boosting.

Definição operacional (proxy, não a figura completa de Elder):
barra com amplitude pelo menos 2x a mediana de 20 dias, pavio
inferior de pelo menos metade da amplitude e fechamento no terço
superior. Não exige faixa prévia apertada nem barras vizinhas
normais, elementos do contexto descrito por Elder.

Timing corrigido em 18/12/2026: o sinal é conhecido no fechamento
do dia i, a entrada é no fechamento do dia i+1 e a posição só
rende a partir do dia i+2. A versão entregue antes incluía o
retorno do próprio dia da entrada e contava trades de todo o
histórico, inclusive fora das janelas anuais da carteira.

Stop no meio do pavio; se a abertura já estiver abaixo do stop,
a saída usa a abertura (gap). Saída por prazo de 3, 5 ou 10
pregões de retorno após a entrada. Vaga de 10% por papel, resto
em caixa a 10%/ano, custo de 10 bps por mudança de exposição.
Variante com divergência de alta do histograma do MACD.

Ao rodar, salva ``cauda_canguru_resultado.csv`` ao lado do script.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

from ema_crossover import portfolio_metrics

CAIXA_DIA = 1.10 ** (1 / 252) - 1
CUSTO = 0.0010


def caudas(ohlc: pd.DataFrame) -> pd.Series:
    """Sinal diário da cauda para baixo (proxy operacional)."""
    amplitude = ohlc["High"] - ohlc["Low"]
    corpo_baixo = ohlc[["Open", "Close"]].min(axis=1)
    pavio = corpo_baixo - ohlc["Low"]
    mediana = amplitude.rolling(20).median()
    return ((amplitude >= 2 * mediana) & (pavio >= 0.5 * amplitude)
            & (ohlc["Close"] >= ohlc["Low"] + 2 / 3 * amplitude))


def divergencia_macd(close: pd.Series) -> pd.Series:
    """Preço na mínima de 20 dias com histograma acima da mínima."""
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    hist = macd - macd.ewm(span=9, adjust=False).mean()
    preco_min = close == close.rolling(20).min()
    hist_acima = hist > hist.rolling(20).min()
    return preco_min & hist_acima


def serie_papel(
    ohlc: pd.DataFrame,
    prazo: int,
    exigir_divergencia: bool,
    inicio_janela: pd.Timestamp,
    fim_janela: pd.Timestamp,
) -> tuple[pd.Series, pd.Series, list[float]]:
    """Retorno diário da vaga, exposição e retornos dos trades.

    Só entram nas estatísticas os trades cuja entrada (fechamento
    de i+1) cai dentro da janela anual em que o papel estava no
    top 10. A série de retorno é gerada para todo o histórico e
    recortada depois, como nas demais combinações do laboratório.
    """
    sinal = caudas(ohlc)
    if exigir_divergencia:
        sinal &= divergencia_macd(ohlc["Close"])
    retorno = ohlc["Close"].pct_change().copy()
    posicao = pd.Series(0.0, index=ohlc.index)
    retornos_trade: list[float] = []
    i = 0
    while i < len(ohlc) - 2:
        if not sinal.iloc[i]:
            i += 1
            continue
        entrada = i + 1  # compra no fechamento de i+1
        corpo_baixo = min(ohlc["Open"].iloc[i], ohlc["Close"].iloc[i])
        stop = ohlc["Low"].iloc[i] + (corpo_baixo - ohlc["Low"].iloc[i]) / 2
        primeiro_retorno = entrada + 1
        fim = min(entrada + prazo, len(ohlc) - 1)
        preco_saida = ohlc["Close"].iloc[fim]
        for j in range(primeiro_retorno, fim + 1):
            posicao.iloc[j] = 1.0
            if ohlc["Low"].iloc[j] < stop:
                # Stop atingido; em gap de baixa, sai na abertura.
                preco_saida = min(stop, ohlc["Open"].iloc[j])
                retorno.iloc[j] = preco_saida / ohlc["Close"].iloc[j - 1] - 1
                fim = j
                break
        if inicio_janela <= ohlc.index[entrada] <= fim_janela:
            preco_entrada = ohlc["Close"].iloc[entrada]
            retornos_trade.append(
                preco_saida / preco_entrada - 1 - 2 * CUSTO)
        i = fim + 1
    mudanca = posicao.diff().abs().fillna(0)
    serie = posicao * retorno + (1 - posicao) * CAIXA_DIA - mudanca * CUSTO
    return serie, posicao, retornos_trade


def cagr(serie: pd.Series) -> float:
    """CAGR de uma série de retornos diários, em fração."""
    serie = serie.dropna()
    return (1 + serie).prod() ** (252 / len(serie)) - 1


if __name__ == "__main__":
    previsoes = pd.read_csv(
        "/home/hatch/workspace/your_files/notebooks-check/"
        "valor_intrinseco_previsoes.csv")
    escolhas = {ano: corte.nlargest(10, "desconto_ev_gradient_boosting")
                ["stock"].tolist()
                for ano, corte in previsoes.groupby("ano")
                if 2020 <= ano <= 2025}
    tickers = sorted({t for lista in escolhas.values() for t in lista})
    bruto = yf.download([f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
                        start="2019-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True,
                        group_by="ticker")
    bova = (bruto["BOVA11.SA"]["Close"].pct_change()
            .loc["2020-04-15":"2026-04-15"].dropna())
    bova_cagr = cagr(bova)
    bova_sem2020 = cagr(bova.loc["2021-04-15":])

    linhas = []
    for prazo in (3, 5, 10):
        for divergencia in (False, True):
            series, exposicoes, todos_retornos = [], [], []
            for ano, lista in escolhas.items():
                inicio = pd.Timestamp(f"{ano}-04-15")
                fim_janela = pd.Timestamp(f"{ano + 1}-04-15")
                por_papel, posicoes = [], []
                for ticker in lista:
                    ohlc = bruto[f"{ticker}.SA"].dropna()
                    serie, posicao, rets = serie_papel(
                        ohlc, prazo, divergencia, inicio, fim_janela)
                    todos_retornos += rets
                    por_papel.append(serie.loc[inicio:fim_janela])
                    posicoes.append(posicao.loc[inicio:fim_janela])
                series.append(pd.concat(por_papel, axis=1).mean(axis=1))
                exposicoes.append(pd.concat(posicoes, axis=1).mean(axis=1))
            total = pd.concat(series).sort_index().dropna()
            exposicao = pd.concat(exposicoes).sort_index()
            exposicao = exposicao.loc[total.index]
            m = portfolio_metrics(total)
            cagr_sem = cagr(total.loc["2021-04-15":])
            rets = np.array(todos_retornos)
            linha = {
                "prazo_dias": prazo,
                "divergencia_macd": divergencia,
                "cagr_%": m["cagr_%"],
                "cagr_sem_2020_%": cagr_sem * 100,
                "excesso_bova11_pp": m["cagr_%"] - bova_cagr * 100,
                "excesso_bova11_sem_2020_pp": (cagr_sem - bova_sem2020) * 100,
                "vol_anual_%": m["vol_anual_%"],
                "sharpe_sobre_caixa": m["sharpe_sobre_caixa"],
                "drawdown_%": m["max_drawdown_%"],
                "exposicao_media_%": exposicao.mean() * 100,
                "trades": len(rets),
                "retorno_medio_trade_%": rets.mean() * 100 if len(rets) else np.nan,
                "win_rate_%": (rets > 0).mean() * 100 if len(rets) else np.nan,
            }
            linhas.append(linha)
            print(
                f"prazo {prazo}d divergencia={divergencia}: "
                f"CAGR {linha['cagr_%']:.1f}% "
                f"sem2020 {linha['cagr_sem_2020_%']:.1f}% "
                f"excesso_bova {linha['excesso_bova11_pp']:+.1f}pp "
                f"vol {linha['vol_anual_%']:.1f}% "
                f"Sharpe {linha['sharpe_sobre_caixa']:.2f} "
                f"DD {linha['drawdown_%']:.1f}% "
                f"exposicao {linha['exposicao_media_%']:.1f}% "
                f"trades {linha['trades']} "
                f"retorno_medio_trade {linha['retorno_medio_trade_%']:.2f}% "
                f"win_rate {linha['win_rate_%']:.0f}%")
    print(f"bova11: CAGR {bova_cagr:.1%} sem2020 {bova_sem2020:.1%}")
    destino = Path(__file__).with_name("cauda_canguru_resultado.csv")
    pd.DataFrame(linhas).to_csv(destino, index=False)
    print(f"Resultado salvo em {destino}")
