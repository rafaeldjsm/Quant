"""Escolhas GB top 10 com posição de 20% por sinal positivo.

Regra pedida por Rafael: a cada sinal positivo, comprar 20% da
carteira no papel enquanto houver saldo; sem saldo, esperar até
liberar caixa. Prioridade pela ordem do ranking fundamentalista.
Sinal negativo vende a posição. Na troca anual das escolhas, só
permanece quem continua no top 10 com sinal positivo.
Caixa rende 10%/ano, custo de 10 bps por operação.
"""

import sys

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, "../notebooks-check")
import ml_classifier
from backtest_lab import Params, combined_signal, mean_reversion_signal, trend_signal
from ema_crossover import portfolio_metrics
from estrategia_mes_a_mes_v2 import sinal_ema, sinal_sobreposto
from ml_classifier import hysteresis_signal, walk_forward_ml

ml_classifier.make_models = lambda: {
    "logistica_C0.1": make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=1000)),
    "grad_boosting": HistGradientBoostingClassifier(
        max_depth=2, learning_rate=0.05, max_iter=200, random_state=42)}

CAIXA_DIA = 1.10 ** (1 / 252) - 1
CUSTO = 0.0010
PESO = 0.20


def sinal_cruzamento(close: pd.Series) -> pd.Series:
    ema_r = close.ewm(span=9, adjust=False).mean()
    ema_l = close.ewm(span=50, adjust=False).mean()
    return ((ema_r > ema_l) & (ema_r > ema_r.shift(5))).astype(float)


def simular(fechamento: pd.DataFrame, escolhas: dict,
            sinais: dict) -> tuple[pd.Series, float, float]:
    """Conta caixa e ações; devolve retornos diários, exposição
    média e número médio de posições."""
    datas = fechamento.loc["2020-04-15":"2026-04-15"].index
    caixa = 1.0
    posicoes: dict[str, float] = {}  # ticker -> quantidade
    valores, exposicoes, n_posicoes = [], [], []
    anterior = 1.0
    for data in datas:
        ano = data.year if data >= pd.Timestamp(f"{data.year}-04-15") \
            else data.year - 1
        ranking = escolhas.get(ano, [])
        precos = fechamento.loc[data]
        patrimonio = caixa + sum(q * precos[t] for t, q in posicoes.items()
                                 if not np.isnan(precos[t]))
        # Vendas: sinal negativo ou fora das escolhas do ano.
        for ticker in list(posicoes):
            sinal = sinais[ticker].get(data, 0.0)
            if ticker not in ranking or sinal <= 0 or np.isnan(precos[ticker]):
                caixa += posicoes.pop(ticker) * precos[ticker] * (1 - CUSTO)
        patrimonio = caixa + sum(q * precos[t] for t, q in posicoes.items())
        # Compras na ordem do ranking, 20% do patrimônio por sinal.
        for ticker in ranking:
            if ticker in posicoes or np.isnan(precos[ticker]):
                continue
            sinal = sinais[ticker].get(data, 0.0)
            alvo = PESO * patrimonio * min(sinal, 1.0)
            if sinal > 0 and caixa >= alvo > 0:
                caixa -= alvo
                posicoes[ticker] = alvo * (1 - CUSTO) / precos[ticker]
        patrimonio = caixa + sum(q * precos[t] for t, q in posicoes.items())
        valores.append(patrimonio / anterior - 1)
        anterior = patrimonio
        exposicoes.append(1 - caixa / patrimonio if patrimonio else 0)
        n_posicoes.append(len(posicoes))
        caixa *= 1 + CAIXA_DIA
    return (pd.Series(valores, index=datas), float(np.mean(exposicoes)),
            float(np.mean(n_posicoes)))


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
                        start="2015-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    params = Params()

    tecnicas: dict[str, dict] = {nome: {} for nome in [
        "pura_top5", "logistica", "gb_classificador", "ema_9_21",
        "cruzamento_inclinacao_9_50", "aceleracao_frac", "aceleracao_binaria",
        "reversao_z20", "tendencia_20_100", "regime_combinado"]}
    for ticker in tickers:
        close = fechamento[ticker].dropna()
        probs = walk_forward_ml(close, volume[ticker])["probs"]
        sinais = {
            "pura_top5": pd.Series(1.0, index=close.index),
            "logistica": hysteresis_signal(probs["logistica_C0.1"].dropna()),
            "gb_classificador": hysteresis_signal(
                probs["grad_boosting"].dropna()),
            "ema_9_21": sinal_ema(close),
            "cruzamento_inclinacao_9_50": sinal_cruzamento(close),
            "aceleracao_frac": sinal_sobreposto(close, fracionario=True),
            "aceleracao_binaria": (
                sinal_sobreposto(close, fracionario=True) > 0).astype(float),
            "reversao_z20": mean_reversion_signal(close, params),
            "tendencia_20_100": trend_signal(close, params),
            "regime_combinado": combined_signal(close, params),
        }
        for nome, sinal in sinais.items():
            tecnicas[nome][ticker] = sinal.shift(1).reindex(
                fechamento.index).fillna(0.0)

    linhas = []
    for nome, sinais in tecnicas.items():
        serie, exposicao, n_pos = simular(fechamento, escolhas, sinais)
        m = portfolio_metrics(serie.dropna())
        sem = serie.loc["2021-04-15":].dropna()
        cagr_sem = (1 + sem).prod() ** (252 / len(sem)) - 1
        linhas.append({"tecnica": nome, "cagr_%": m["cagr_%"],
                       "cagr_sem2020_%": 100 * cagr_sem,
                       "vol_%": m["vol_anual_%"],
                       "sharpe": m["sharpe_sobre_caixa"],
                       "drawdown_%": m["max_drawdown_%"],
                       "exposicao_media_%": 100 * exposicao,
                       "posicoes_medias": n_pos})
        print(linhas[-1])
    bova = fechamento["BOVA11"].pct_change().loc["2020-04-15":"2026-04-15"]
    m = portfolio_metrics(bova.dropna())
    print({"tecnica": "bova11", "cagr_%": m["cagr_%"],
           "sharpe": m["sharpe_sobre_caixa"],
           "drawdown_%": m["max_drawdown_%"]})
    pd.DataFrame(linhas).to_csv(
        "fundamentalista_tecnico_20pct.csv", index=False)
