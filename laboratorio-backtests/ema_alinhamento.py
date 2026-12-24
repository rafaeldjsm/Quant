#!/usr/bin/env python3
"""Cruzamento de médias com filtro de alinhamento preço × volume.

Ideia registrada em (15/12/2026): só aceitar o sinal do cruzamento de
médias quando a tendência do preço e a tendência do volume estão
alinhadas, medindo tendência pela inclinação da reta de regressão
(mínimos quadrados) sobre uma janela móvel.

Como a inclinação é medida (documentação para ajustes futuros):
- Preço: regressão de log(preço) contra o tempo na janela. O log torna
  a inclinação comparável entre ativos e épocas: inclinação de 0,001
  significa ~0,1% ao dia, qualquer que seja o nível do preço.
- Volume: regressão de log(volume + 1) contra o tempo, mesma janela.
  Volume bruto é dominado por dias extremos; o log amansa isso.
- Força: além do sinal da inclinação, calculamos a estatística t da
  regressão (via correlação: t = r·sqrt((n-2)/(1-r²))). Inclinação
  positiva com t pequeno é ruído com sinal positivo; o filtro pode
  exigir t acima de um limiar.
- Janela padrão de 20 pregões, alinhada à média lenta do cruzamento
  (EMA 9/21, o par fixo já usado no laboratório). Parâmetros fixos,
  sem otimização: janela e limiares são hipóteses, não botões de ajuste.

Variantes comparadas (carteira equiponderada, sinal de t rende em t+1,
custo de 10 bps por mudança de posição, caixa a 10%/ano ilustrativo):
  base            cruzamento EMA 9/21 puro
  preco_positivo  só entra com inclinação de preço > 0
  alinhado        preço > 0 E volume > 0 (a hipótese registrada)
  alinhado_forte  alinhado com t_preço > 1 e t_volume > 0
  volume_positivo só volume > 0 (controle: isola o efeito do volume)
  desalinhado     preço > 0 e volume < 0 (controle contrário: se a
                  hipótese está certa, esta deve ir pior que a base)

Segunda parte: o alinhamento como FEATURE de classificação.
Mesmo desenho do ml_classifier.py (logística C=0,1 fixa, walk-forward
expansivo com purga, rótulo retorno de 5 dias > +0,20%), comparando
features originais vs. originais + inclinações/alinhamento. Se o
alinhamento carrega informação, a AUC fora da amostra sobe; se é
redundante com retorno de 20 dias e distância das médias, não sobe.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ema_crossover import portfolio_metrics
from ml_classifier import build_features

ATIVOS = ["BOVA11", "PETR4", "ITUB4", "VALE3", "IVVB11"]
JANELA = 20
CUSTO = 10 / 10_000
CAIXA_DIA = 1.10 ** (1 / 252) - 1


def inclinacao_e_t(serie_log: pd.Series, janela: int = JANELA):
    """Inclinação da regressão contra o tempo e sua estatística t.

    Fórmula fechada vetorizada: inclinação = cov(t, y)/var(t), com t
    fixo de 0..janela-1, então var(t) é constante e só a covariância
    móvel muda. Sem loop, sem polyfit janela a janela.
    """
    t = np.arange(janela, dtype=float)
    t_centrado = t - t.mean()
    var_t = (t_centrado ** 2).sum()
    # cov móvel: média de (t - t̄)(y - ȳ) = média((t - t̄)·y), pois
    # soma(t - t̄) = 0; basta a convolução com os pesos centrados
    pesos = t_centrado[::-1] / var_t
    validas = np.convolve(serie_log.fillna(0).to_numpy(), pesos,
                          mode="valid")  # uma por janela completa
    inclinacao = pd.Series(
        np.concatenate([np.full(janela - 1, np.nan), validas]),
        index=serie_log.index)
    # t via correlação móvel entre tempo e série
    media = serie_log.rolling(janela).mean()
    desvio = serie_log.rolling(janela).std(ddof=0)
    r = inclinacao * np.sqrt(var_t / janela) / desvio.replace(0, np.nan)
    t_stat = r * np.sqrt((janela - 2) / (1 - r ** 2).clip(lower=1e-9))
    return inclinacao, t_stat


def sinais(fechamento: pd.Series, volume: pd.Series) -> dict[str, pd.Series]:
    """Posição-alvo (0/1) de cada variante para um ativo."""
    ema9 = fechamento.ewm(span=9, adjust=False).mean()
    ema21 = fechamento.ewm(span=21, adjust=False).mean()
    base = (ema9 > ema21).astype(float)
    inc_preco, t_preco = inclinacao_e_t(np.log(fechamento))
    inc_volume, t_volume = inclinacao_e_t(np.log1p(volume))
    preco_pos = inc_preco > 0
    volume_pos = inc_volume > 0
    return {
        "base": base,
        "preco_positivo": base * preco_pos,
        "alinhado": base * preco_pos * volume_pos,
        "alinhado_forte": base * (t_preco > 1) * (t_volume > 0),
        "volume_positivo": base * volume_pos,
        "desalinhado": base * preco_pos * ~volume_pos,
        "_inc_preco": inc_preco, "_t_preco": t_preco,
        "_inc_volume": inc_volume, "_t_volume": t_volume,
    }


def retorno_estrategia(fechamento: pd.Series, posicao: pd.Series) -> pd.Series:
    """Retorno diário: posição de t rende em t+1, custo na mudança."""
    retorno = fechamento.pct_change()
    posicao = posicao.shift(1).fillna(0)
    giro = posicao.diff().abs().fillna(0)
    return posicao * retorno + (1 - posicao) * CAIXA_DIA - giro * CUSTO


def baixar() -> tuple[pd.DataFrame, pd.DataFrame]:
    bruto = yf.download([f"{a}.SA" for a in ATIVOS], start="2015-01-01",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    return fechamento, volume


def parte_regra(fechamento, volume) -> pd.DataFrame:
    """Carteira equiponderada das variantes + buy & hold equiponderado."""
    variantes = ["base", "preco_positivo", "alinhado", "alinhado_forte",
                 "volume_positivo", "desalinhado"]
    retornos = {v: [] for v in variantes}
    exposicao = {v: [] for v in variantes}
    for ativo in ATIVOS:
        s = sinais(fechamento[ativo].dropna(), volume[ativo].dropna())
        for v in variantes:
            retornos[v].append(retorno_estrategia(fechamento[ativo], s[v]))
            exposicao[v].append(s[v].shift(1).mean())
    tabela = {}
    for v in variantes:
        carteira = pd.concat(retornos[v], axis=1).mean(axis=1).loc["2016":]
        tabela[v] = {**portfolio_metrics(carteira),
                     "exposicao_%": round(100 * np.mean(exposicao[v]), 1)}
    bh = fechamento.pct_change().mean(axis=1).loc["2016":]
    tabela["buy_hold"] = {**portfolio_metrics(bh), "exposicao_%": 100.0}
    return pd.DataFrame(tabela).T


def parte_classificacao(fechamento, volume) -> pd.DataFrame:
    """Logística com e sem features de alinhamento, AUC fora da amostra."""
    linhas = []
    for ativo in ATIVOS:
        close, vol = fechamento[ativo].dropna(), volume[ativo].dropna()
        feats = build_features(close, vol)
        s = sinais(close, vol)
        extras = pd.DataFrame({
            "inc_preco_20": s["_inc_preco"] * 100,      # % ao dia
            "t_preco_20": s["_t_preco"],
            "inc_volume_20": s["_inc_volume"] * 100,
            "t_volume_20": s["_t_volume"],
            "alinhamento": np.sign(s["_inc_preco"]) * np.sign(s["_inc_volume"]),
            "alinhado_alta": ((s["_inc_preco"] > 0)
                              & (s["_inc_volume"] > 0)).astype(float),
        }, index=close.index)
        futuro = close.shift(-5) / close - 1
        dados = feats.join(extras)
        dados["y"] = (futuro > 0.002).astype(float)
        dados = dados.dropna()
        resultado = {"ativo": ativo}
        for nome, colunas in [("sem_alinhamento", list(feats.columns)),
                              ("com_alinhamento", list(dados.columns[:-1]))]:
            probs = pd.Series(np.nan, index=dados.index)
            inicio = 3 * 252
            while inicio < len(dados):
                treino, teste = dados.iloc[:inicio - 5], dados.iloc[inicio:inicio + 252]
                if len(teste) < 60:
                    break
                modelo = make_pipeline(StandardScaler(),
                                       LogisticRegression(C=0.1, max_iter=1000))
                modelo.fit(treino[colunas], treino["y"])
                probs.iloc[inicio:inicio + 252] = modelo.predict_proba(
                    teste[colunas])[:, 1]
                inicio += 252
            oos = dados.loc[probs.dropna().index]
            resultado[f"auc_{nome}"] = round(
                roc_auc_score(oos["y"], probs.dropna()), 3)
        linhas.append(resultado)
    return pd.DataFrame(linhas).set_index("ativo")


if __name__ == "__main__":
    fechamento, volume = baixar()
    print("=== Regra: cruzamento EMA 9/21 com filtros (2016-hoje) ===")
    print(parte_regra(fechamento, volume).round(3).to_string())
    print("\n=== Classificação: AUC fora da amostra, com/sem alinhamento ===")
    print(parte_classificacao(fechamento, volume).to_string())
