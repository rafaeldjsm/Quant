#!/usr/bin/env python3
"""Teste nulo ajustado pela seleção da técnica de entrada (21/12/2026).

Pergunta: a evidência de timing da logística sobre o GB top 10
(teste_nulo_entradas.py, p=0,022 no CAGR e p=0,047 no Sharpe)
sobrevive quando o nulo também pode escolher, em cada repetição,
a melhor técnica entre as candidatas que foram comparadas no
laboratório? Quem escolhe o vencedor depois do fato infla
qualquer p-valor; este script cobra esse preço.

Candidatas confirmadas por Rafael em 21/12/2026, todas como
filtro de exposição diária sobre o mesmo GB top 10 anual
(cortes de abril 2020-2025, vaga de 10% por papel, caixa a
10%/ano, custo de 10 bps por mudança de exposição):

- logistica: classificação logística de entrada, hiperparâmetros
  fixos (C=0,1, hysteresis 0,55/0,45), como no teste original;
- tendencia_medias: média 20 > média 100 (backtest_lab);
- reversao_media: z-score 20, entra em -1,5, sai em 0;
- combinada_kaufman: regime por Efficiency Ratio de Kaufman
  alternando tendência e reversão (backtest_lab);
- meta_labeling: primário combinada_kaufman, meta-logística
  binária vetando trades (meta_labeling.py);
- cruzamento_emas: EMA 9 > EMA 21 (estrategia_mes_a_mes_v2);
- aceleracao: aceleração fracionária sobreposta de 21 pregões.

Desenho do nulo ajustado
------------------------
Em cada repetição, para CADA candidata, a série de exposição de
cada papel-ano é deslocada circularmente (uniforme 1..n-1,
independente por papel-ano e por técnica, seed fixa), como no
teste original. Isso preserva exatamente, por técnica, os dias
expostos de cada papel-ano (logo a exposição média da técnica;
a da logística é os 44,97% do teste original), a estrutura dos
blocos e o número de transições/custo. Depois do deslocamento,
a repetição registra a MELHOR candidata pelo critério do
Rafael, maior excesso, aqui maior CAGR no recorte completo
(excesso contra qualquer benchmark fixo ordena igual). O
p-valor ajustado é a fração de repetições em que essa melhor
candidata nula iguala ou supera o resultado real da logística.
Para Sharpe e drawdown, registra-se a métrica da candidata
escolhida pelo CAGR naquela repetição (a seleção é uma só,
como foi na prática).

Normalização de dose (auditoria da primeira execução): sem
normalizar, tendência/EMA venciam quase todas as repetições
nulas com CAGR mediano acima do buy & hold, porque a exposição
delas se concentra nos anos bons (69-72% em 2020 contra 34-41%
em 2024) e o deslocamento dentro do ano preserva essa dose
anual. Isso mistura dose com timing. Por isso cada candidata,
real e nula, é escalada fracionariamente em cada ano para a
mesma exposição anual da logística, com média total de 44,97%
como no teste original. É normalização estatística de mesma
régua, não carteira operável: em anos de baixa exposição
natural o fator pode passar de 1. A logística fica praticamente
inalterada (fator total 44,97/44,88).

Saídas: teste_nulo_selecao_resultado.csv (resumo por métrica,
com excesso vs BOVA11 e vs buy & hold do top 10, recorte
completo e sem 2020), teste_nulo_selecao_distribuicao.csv
(repetições) e teste_nulo_selecao_tecnicas_reais.csv (resultado
real de cada candidata na mesma régua).

Pesquisa sem dinheiro real; não é recomendação de investimento.
Uso: ~/workspace/.venv-ml/bin/python teste_nulo_selecao_tecnicas.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ml_classifier  # noqa: E402
from backtest_lab import (  # noqa: E402
    Params, combined_signal, mean_reversion_signal, trend_signal)
from estrategia_mes_a_mes_v2 import sinal_ema, sinal_sobreposto  # noqa: E402
from meta_labeling import (  # noqa: E402
    extract_trades, signal_from_trades, walk_forward_meta)
from ml_classifier import hysteresis_signal, walk_forward_ml  # noqa: E402
from teste_nulo_entradas import CAIXA_DIA, CUSTO, PREVISOES, metricas  # noqa: E402

ml_classifier.make_models = lambda: {  # noqa: E731
    "logistica_C0.1": make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}

# Só a meta-logística interessa; evita treinar a RF do meta em
# cada papel (mesma pipeline, mesmo resultado para o sinal usado).
import meta_labeling  # noqa: E402
meta_labeling.make_meta_models = lambda: {  # noqa: E731
    "meta_logistica": make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}

TECNICAS = ["logistica", "tendencia_medias", "reversao_media",
            "combinada_kaufman", "meta_labeling", "cruzamento_emas",
            "aceleracao"]


def sinais_por_tecnica(close: pd.Series,
                       volume: pd.Series) -> dict[str, pd.Series]:
    """Exposição diária de cada candidata para um papel.

    Convenção única: sinal de hoje rende amanhã (shift de 1 dia),
    como no desenho original. As funções do laboratório já
    devolvem posição aplicável ao retorno do dia seguinte nos
    casos de EMA/aceleração; nas demais o shift é aplicado aqui.
    """
    p = Params()
    probs = walk_forward_ml(close, volume)["probs"]
    primaria = combined_signal(close, p)
    trades = extract_trades(close, primaria, volume)
    feature_cols = [c for c in trades.columns if c not in (
        "entrada", "saida", "inicio_sinal", "fim_sinal", "dias",
        "retorno_liquido_%", "regime", "y")]
    wf = walk_forward_meta(close, trades, feature_cols)
    meta = signal_from_trades(
        close, wf["oos_trades"], "prob_meta_logistica", "binario")
    return {
        "logistica": hysteresis_signal(
            probs["logistica_C0.1"].dropna()).shift(1),
        "tendencia_medias": trend_signal(close, p).shift(1),
        "reversao_media": mean_reversion_signal(close, p).shift(1),
        "combinada_kaufman": primaria.shift(1),
        "meta_labeling": meta.shift(1),
        "cruzamento_emas": sinal_ema(close),
        "aceleracao": sinal_sobreposto(close, fracionario=True),
    }


def montar() -> tuple[dict[int, pd.DatetimeIndex], dict, pd.Series]:
    """Segmentos papel-ano com retorno e posição de cada técnica."""
    previsoes = pd.read_csv(PREVISOES)
    escolhas: dict[int, list[str]] = {}
    for ano, corte in previsoes.groupby("ano"):
        if 2020 <= ano <= 2025:
            escolhas[int(ano)] = corte.nlargest(
                10, "desconto_ev_gradient_boosting")["stock"].tolist()
    tickers = sorted({t for lista in escolhas.values() for t in lista})
    print("Escolhas:", escolhas)
    bruto = yf.download([f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
                        start="2015-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    sinais = {t: sinais_por_tecnica(fechamento[t].dropna(), volume[t])
              for t in tickers}

    indices_ano: dict[int, pd.DatetimeIndex] = {}
    # ano -> dict com matrizes (papéis x pregões da união)
    dados: dict[int, dict[str, np.ndarray]] = {}
    for ano, lista in sorted(escolhas.items()):
        inicio, fim = pd.Timestamp(f"{ano}-04-15"), pd.Timestamp(
            f"{ano + 1}-04-15")
        quadros = {}
        for ticker in lista:
            close = fechamento[ticker].dropna()
            quadro = pd.DataFrame({"retorno": close.pct_change()})
            for tecnica in TECNICAS:
                pos = sinais[ticker][tecnica].reindex(
                    close.index).fillna(0.0)
                quadro[tecnica] = pos
                quadro[f"mud_{tecnica}"] = pos.diff().abs().fillna(0.0)
            quadros[ticker] = quadro.loc[inicio:fim]
        uniao = quadros[lista[0]].index
        for quadro in quadros.values():
            uniao = uniao.union(quadro.index)
        indices_ano[ano] = uniao
        bloco: dict[str, np.ndarray] = {
            "retorno": np.full((len(lista), len(uniao)), np.nan)}
        for tecnica in TECNICAS:
            bloco[tecnica] = np.zeros((len(lista), len(uniao)))
            bloco[f"mud_{tecnica}"] = np.zeros((len(lista), len(uniao)))
            bloco[f"valido_{tecnica}"] = np.zeros(
                (len(lista), len(uniao)), dtype=bool)
        for i, ticker in enumerate(lista):
            quadro = quadros[ticker]
            posicoes = uniao.get_indexer(quadro.index)
            bloco["retorno"][i, posicoes] = quadro["retorno"].to_numpy()
            for tecnica in TECNICAS:
                bloco[tecnica][i, posicoes] = quadro[tecnica].to_numpy()
                bloco[f"mud_{tecnica}"][i, posicoes] = quadro[
                    f"mud_{tecnica}"].to_numpy()
                bloco[f"valido_{tecnica}"][i, posicoes] = True
        dados[ano] = bloco
    bova = fechamento["BOVA11"].pct_change().loc[
        "2020-04-15":"2026-04-15"].dropna()
    return indices_ano, dados, bova


def fator_dose(dados: dict, tecnica: str, ano: int) -> float:
    """Escala a técnica para a exposição anual da logística.

    Média total alvo de 44,97%, como no teste original; a
    proporção entre anos é a da logística.
    """
    bloco = dados[ano]
    exp_tecnica = bloco[tecnica][bloco[f"valido_{tecnica}"]].mean()
    exp_log_ano = bloco["logistica"][
        bloco["valido_logistica"]].mean()
    exp_log_total = exposicao(dados, "logistica")
    alvo_ano = exp_log_ano * (0.4497 / exp_log_total)
    return float(alvo_ano / exp_tecnica) if exp_tecnica > 0 else 0.0


def retorno_carteira(dados: dict, tecnica: str,
                     deslocamentos: dict[int, np.ndarray] | None = None,
                     anos: list[int] | None = None) -> np.ndarray:
    """Retorno diário da carteira para uma técnica.

    Sem deslocamentos: posições reais e mudanças reais. Com
    deslocamentos por ano (um por papel): posição deslocada
    circularmente dentro da janela do papel e mudança circular,
    preservando exposição e transições de cada papel-ano.
    """
    partes = []
    for ano in sorted(dados):
        if anos is not None and ano not in anos:
            continue
        bloco = dados[ano]
        fator = fator_dose(dados, tecnica, ano)
        pos = bloco[tecnica] * fator
        if deslocamentos is None:
            mud = bloco[f"mud_{tecnica}"] * fator
            serie_papel = (pos * bloco["retorno"]
                           + (1.0 - pos) * CAIXA_DIA - mud * CUSTO)
            serie_papel = np.where(
                bloco[f"valido_{tecnica}"], serie_papel, np.nan)
        else:
            n = pos.shape[1]
            cols = (np.arange(n)[None, :]
                    - deslocamentos[ano][:, None]) % n
            pos_d = np.take_along_axis(
                bloco[tecnica], cols, axis=1) * fator
            mud_d = np.abs(pos_d - np.roll(pos_d, 1, axis=1))
            serie_papel = (pos_d * bloco["retorno"]
                           + (1.0 - pos_d) * CAIXA_DIA - mud_d * CUSTO)
            serie_papel = np.where(
                bloco[f"valido_{tecnica}"], serie_papel, np.nan)
        partes.append(np.nanmean(serie_papel, axis=0))
    return np.concatenate(partes)


def exposicao(dados: dict, tecnica: str) -> float:
    """Exposição média da técnica nos dias válidos de cada papel."""
    total, conta = 0.0, 0
    for bloco in dados.values():
        valido = bloco[f"valido_{tecnica}"]
        total += bloco[tecnica][valido].sum()
        conta += int(valido.sum())
    return total / conta


def cagr(retorno: np.ndarray) -> float:
    capital = np.prod(1.0 + retorno)
    return float(capital ** (252 / len(retorno)) - 1.0) * 100


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeticoes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    _, dados, bova = montar()
    reais = {}
    for tecnica in TECNICAS:
        retorno = retorno_carteira(dados, tecnica)
        m = metricas(retorno)
        m["exposicao_media_%"] = 44.97
        m["exposicao_natural_%"] = exposicao(dados, tecnica) * 100
        m["cagr_sem_2020_%"] = cagr(retorno_carteira(
            dados, tecnica, anos=[2021, 2022, 2023, 2024, 2025]))
        reais[tecnica] = m
        print(f"{tecnica}: CAGR {m['cagr_%']:.2f}% "
              f"sem2020 {m['cagr_sem_2020_%']:.2f}% "
              f"Sharpe {m['sharpe_sobre_caixa']:.3f} "
              f"DD {m['drawdown_%']:.2f}% "
              f"exposição {m['exposicao_media_%']:.2f}%")
    real = reais["logistica"]
    bh = cagr(retorno_carteira(dados, "logistica") * 0
              + np.concatenate([
                  np.nanmean(dados[a]["retorno"], axis=0)
                  for a in sorted(dados)]))
    bh_sem = cagr(np.concatenate([
        np.nanmean(dados[a]["retorno"], axis=0)
        for a in sorted(dados) if a >= 2021]))
    bova_cagr = cagr(bova.to_numpy())
    bova_sem = cagr(bova.loc["2021-04-15":].to_numpy())
    print(f"B&H top10 CAGR {bh:.2f}% sem2020 {bh_sem:.2f}% | "
          f"BOVA11 {bova_cagr:.2f}% sem2020 {bova_sem:.2f}%")

    rng = np.random.default_rng(args.seed)
    linhas = []
    for _ in range(args.repeticoes):
        melhor = None
        for tecnica in TECNICAS:
            deslocamentos = {
                ano: rng.integers(1, dados[ano]["retorno"].shape[1],
                                  size=dados[ano]["retorno"].shape[0])
                for ano in sorted(dados)}
            retorno = retorno_carteira(dados, tecnica, deslocamentos)
            m = metricas(retorno)
            if melhor is None or m["cagr_%"] > melhor[1]["cagr_%"]:
                melhor = (tecnica, m)
        tecnica_vencedora, m = melhor
        m = dict(m)
        m["tecnica_vencedora"] = tecnica_vencedora
        m["exposicao_vencedora_%"] = reais[tecnica_vencedora][
            "exposicao_media_%"]
        linhas.append(m)
    nulo = pd.DataFrame(linhas)
    print(nulo["tecnica_vencedora"].value_counts().to_string())

    destino = Path(__file__).resolve().parent
    resumo = []
    for metrica in ["cagr_%", "sharpe_sobre_caixa", "drawdown_%"]:
        valores = nulo[metrica].to_numpy()
        resumo.append({
            "metrica": metrica, "real_logistica": real[metrica],
            "nulo_selecao_media": float(valores.mean()),
            "nulo_selecao_mediana": float(np.median(valores)),
            "nulo_selecao_p5": float(np.percentile(valores, 5)),
            "nulo_selecao_p95": float(np.percentile(valores, 95)),
            "percentil_real": float((valores < real[metrica]).mean() * 100),
            "p_valor_ajustado_selecao": float(
                (valores >= real[metrica]).mean()),
            "exposicao_logistica_%": real["exposicao_media_%"],
            "exposicao_vencedora_media_%": float(
                nulo["exposicao_vencedora_%"].mean()),
            "repeticoes": args.repeticoes, "seed": args.seed,
            "criterio_selecao": "maior CAGR (maior excesso) no recorte completo",
            "recorte": "cortes abril 2020-2025, GB top10, vaga 10%, caixa 10%/ano, custo 10bps",
            "excesso_real_vs_bova11_pp": real["cagr_%"] - bova_cagr,
            "excesso_real_vs_bh_top10_pp": real["cagr_%"] - bh,
            "cagr_real_sem_2020_%": real["cagr_sem_2020_%"],
            "excesso_sem_2020_vs_bova11_pp":
                real["cagr_sem_2020_%"] - bova_sem,
            "excesso_sem_2020_vs_bh_top10_pp":
                real["cagr_sem_2020_%"] - bh_sem,
        })
    resultado = pd.DataFrame(resumo)
    resultado.to_csv(destino / "teste_nulo_selecao_resultado.csv",
                     index=False)
    nulo.to_csv(destino / "teste_nulo_selecao_distribuicao.csv",
                index=False)
    pd.DataFrame(reais).T.to_csv(
        destino / "teste_nulo_selecao_tecnicas_reais.csv")
    pd.set_option("display.width", 250)
    print(resultado.to_string(index=False,
                                float_format=lambda v: f"{v:.4f}"))


if __name__ == "__main__":
    main()
