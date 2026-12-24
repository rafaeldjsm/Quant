"""Versão corrigida de 'backtest Previsao simulacao de preco de acoes'.

O notebook original (mar/2021, TIMS3) simulava 22 dias à frente
por Monte Carlo (GBM) e bootstrap, a partir de ~35 pregões, e
comparava com o realizado escolhendo a simulação de menor MAE
entre 1.000. Correções:
1. Amostra de estimação de 252 pregões, não 3 meses: drift de
   35 dias é quase só ruído.
2. Alinhamento: a simulação começa no último preço conhecido e
   projeta exatamente o horizonte; o realizado comparado é o
   preço após o horizonte.
3. Avaliação da distribuição, não da melhor trajetória: cobertura
   dos intervalos de 80% e 95%, PIT (posição do realizado na
   distribuição simulada) e erro da mediana. Escolher a melhor
   de 1.000 simulações é mineração, sempre haverá uma perto.
4. Semente fixa, VaR como perda percentual, sem teste de
   normalidade sobre preços simulados lognormais.
5. Muitas origens walk-forward (a cada 22 pregões, 2019-hoje),
   TIMS3 e BOVA11, em vez de uma única janela.
"""

import numpy as np
import pandas as pd
import yfinance as yf

HORIZONTE = 22
JANELA = 252
SIMULACOES = 2000
rng = np.random.default_rng(42)


def simular_gbm(log_retornos: np.ndarray, preco: float) -> np.ndarray:
    """Preços finais simulados por movimento browniano geométrico."""
    mu, sigma = log_retornos.mean(), log_retornos.std(ddof=1)
    choques = rng.normal(mu, sigma, (HORIZONTE, SIMULACOES))
    return preco * np.exp(choques.sum(axis=0))


def simular_bootstrap(log_retornos: np.ndarray, preco: float,
                      bloco: int = 5) -> np.ndarray:
    """Bootstrap em blocos, preservando agrupamento de volatilidade."""
    n_blocos = int(np.ceil(HORIZONTE / bloco))
    inicios = rng.integers(0, len(log_retornos) - bloco,
                           (n_blocos, SIMULACOES))
    trechos = np.stack([log_retornos[inicios + i]
                        for i in range(bloco)], axis=1)
    trechos = trechos.reshape(-1, SIMULACOES)[:HORIZONTE]
    return preco * np.exp(trechos.sum(axis=0))


def avaliar(ticker: str) -> pd.DataFrame:
    bruto = yf.download(ticker, start="2018-01-01", auto_adjust=True,
                        progress=False)["Close"].dropna()
    precos = bruto.iloc[:, 0] if isinstance(bruto, pd.DataFrame) else bruto
    log_ret = np.log(precos / precos.shift(1)).dropna()
    linhas = []
    for origem in range(JANELA, len(log_ret) - HORIZONTE, HORIZONTE):
        treino = log_ret.iloc[origem - JANELA:origem].to_numpy()
        preco = precos.iloc[origem]
        realizado = precos.iloc[origem + HORIZONTE]
        for metodo, finais in [("gbm", simular_gbm(treino, preco)),
                               ("bootstrap_blocos",
                                simular_bootstrap(treino, preco))]:
            linhas.append({
                "ticker": ticker, "metodo": metodo,
                "data": log_ret.index[origem],
                "pit": (finais < realizado).mean(),
                "cobre_80": np.percentile(finais, 10) <= realizado
                            <= np.percentile(finais, 90),
                "cobre_95": np.percentile(finais, 2.5) <= realizado
                            <= np.percentile(finais, 97.5),
                "erro_mediana_%": (np.median(finais) / realizado - 1) * 100,
                "largura_80_%": (np.percentile(finais, 90)
                                 / np.percentile(finais, 10) - 1) * 100,
            })
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    resultado = pd.concat([avaliar("TIMS3.SA"), avaliar("BOVA11.SA")])
    resumo = resultado.groupby(["ticker", "metodo"]).agg(
        origens=("pit", "size"), pit_medio=("pit", "mean"),
        cobertura_80=("cobre_80", "mean"), cobertura_95=("cobre_95", "mean"),
        erro_mediana_medio=("erro_mediana_%", "mean"),
        largura_80_media=("largura_80_%", "mean")).round(3)
    resumo.to_csv("previsao_simulacao_resultado.csv")
    print(resumo.to_string())
