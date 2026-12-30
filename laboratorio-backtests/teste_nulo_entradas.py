#!/usr/bin/env python3
"""Teste nulo de entradas: o timing da logística bate o acaso?

Inspiração (19/12/2026): o conceito de ``nulls.random_trade_null``
da biblioteca ``overfit-audit`` 0.4.0, publicada em 18/12/2026 e
ainda em alpha (https://pypi.org/project/overfit-audit/). A ideia
é fixar as regras da operação e sortear só as entradas, para
separar *timing* de deriva de mercado: se entradas aleatórias
comparáveis rendem o mesmo, o ganho veio de estar exposto num
mercado que subiu, não de escolher os dias certos.

Este script NÃO usa a biblioteca (alpha, código ainda não
auditado aqui); implementa o mesmo conceito de forma própria e
auditável, sobre o desenho já existente em
``fundamentalista_tecnico.py``, sem inventar desenho novo:

- fundamentalista: top 10 anual por desconto do Gradient Boosting
  log(EV), cortes de abril de 2020 a 2025 (seis carteiras);
- técnico: exposição diária de cada papel modulada pela
  classificação logística de entrada (hysteresis 0,55/0,45,
  sinal de hoje rende amanhã), vaga de 10% por papel;
- resto em caixa a 10%/ano; custo de 10 bps por mudança de
  exposição. Resultado real de referência (18/12/2026):
  CAGR 25,3%, Sharpe sobre caixa 0,90, drawdown -17,0%.

Desenho do nulo (escolha documentada)
-------------------------------------
Para cada papel e cada janela anual (15/04 a 15/04 seguinte),
a série de exposição (0/1) é **deslocada circularmente** por um
número aleatório de pregões (uniforme entre 1 e n-1, sorteado
independentemente por papel-ano, seed fixa). Isso preserva, por
construção e exatamente:

- o número de dias expostos de cada papel em cada ano, logo a
  exposição média ("dose de mercado") idêntica à real;
- a duração e a ordem dos blocos de exposição (a estrutura de
  trades, só muda onde eles caem no calendário);
- o número de transições (entradas/saídas), logo o custo total
  de giro, calculado circularmente no nulo (a mudança do
  primeiro dia é medida contra o último dia da série deslocada).

O que o deslocamento quebra é apenas o alinhamento entre
exposição e retornos daquele papel. Limitação conhecida: como o
sorteio é independente por papel, o nulo também quebra a
sincronia de exposição entre papéis (o componente comum de
"estar fora do mercado nos dias ruins para todos"), então ele é
um pouco mais aleatório do que um nulo de timing puro com
deslocamento comum a todos os papéis no ano. Isso torna o teste
conservador num sentido (nulo mais disperso) e deve ser lembrado
na leitura.

Saídas
------
- ``teste_nulo_entradas_resultado.csv``: para CAGR, Sharpe sobre
  caixa, drawdown e exposição média, o valor real, média/mediana
  e percentis 5/95 da distribuição nula, o percentil do real
  (fração de nulos abaixo do real) e o p-valor unilateral
  (fração de nulos >= real; para drawdown, "melhor" é maior,
  isto é, menos negativo, mesma definição).
- ``teste_nulo_entradas_distribuicao.csv``: as repetições do
  nulo, uma por linha, para auditoria.

Pesquisa sem dinheiro real; não é recomendação de investimento.
Amostra pequena: seis carteiras anuais.

Uso:
    ~/workspace/.venv-ml/bin/python teste_nulo_entradas.py
    ~/workspace/.venv-ml/bin/python teste_nulo_entradas.py \
        --repeticoes 1000 --seed 42
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# ml_classifier mora ao lado deste script; garantir o import mesmo
# quando o script é chamado de outro diretório.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ml_classifier  # noqa: E402
from ml_classifier import hysteresis_signal, walk_forward_ml  # noqa: E402

# Só a logística interessa aqui; evita treinar RF/GB em cada ação.
# A pipeline é idêntica à de fundamentalista_tecnico.py, então as
# probabilidades (e o resultado real) são os mesmos.
ml_classifier.make_models = lambda: {  # noqa: E731
    "logistica_C0.1": make_pipeline(
        StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))}

CAIXA_DIA = 1.10 ** (1 / 252) - 1  # caixa a 10%/ano, como no desenho
CUSTO = 0.0010  # 10 bps por mudança de exposição
PREVISOES = Path(
    "/home/hatch/workspace/your_files/notebooks-check/"
    "valor_intrinseco_previsoes.csv")


@dataclass
class Segmento:
    """Um papel dentro de uma janela anual da carteira.

    ``indices`` são as posições dos pregões do papel no índice
    união da janela anual; ``retorno`` e ``posicao`` estão
    alinhados a esses pregões. Guardar os índices permite somar
    os papéis na média diária da carteira mesmo quando um papel
    não negociou em algum dia da janela.
    """

    ano: int
    ticker: str
    indices: np.ndarray
    retorno: np.ndarray
    posicao: np.ndarray
    mudanca_real: np.ndarray


def metricas(retorno_diario: np.ndarray) -> dict[str, float]:
    """CAGR, Sharpe sobre caixa e drawdown, na régua do laboratório.

    Mesmas fórmulas de ``backtest_lab.metrics``: CAGR com 252
    pregões/ano, Sharpe = excesso médio sobre o caixa anualizado
    dividido pela volatilidade anualizada, drawdown máximo da
    curva de capital.
    """
    capital = np.cumprod(1.0 + retorno_diario)
    anos = len(retorno_diario) / 252
    cagr = capital[-1] ** (1.0 / anos) - 1.0
    vol = retorno_diario.std(ddof=1) * np.sqrt(252)
    sharpe = ((retorno_diario - CAIXA_DIA).mean() * 252) / vol
    drawdown = (capital / np.maximum.accumulate(capital) - 1.0).min()
    return {"cagr_%": cagr * 100,
            "sharpe_sobre_caixa": sharpe,
            "drawdown_%": drawdown * 100}


def montar_segmentos() -> tuple[dict[int, pd.DatetimeIndex],
                                list[Segmento]]:
    """Replica a carteira GB top 10 + logística, por papel-ano.

    Mesmo caminho de ``fundamentalista_tecnico.carteira`` com o
    sinal logístico: escolhas anuais do CSV de previsões, preços
    ajustados do yfinance (2015 a 16/04/2026), probabilidade
    walk-forward, hysteresis e sinal deslocado um dia (sinal de
    hoje só rende amanhã).
    """
    previsoes = pd.read_csv(PREVISOES)
    escolhas: dict[int, list[str]] = {}
    for ano, corte in previsoes.groupby("ano"):
        if 2020 <= ano <= 2025:
            escolhas[int(ano)] = corte.nlargest(
                10, "desconto_ev_gradient_boosting")["stock"].tolist()
    tickers = sorted({t for lista in escolhas.values() for t in lista})
    print("Escolhas:", escolhas)
    bruto = yf.download([f"{t}.SA" for t in tickers],
                        start="2015-01-01", end="2026-04-16",
                        auto_adjust=True, progress=False, threads=True)
    fechamento = bruto["Close"].rename(
        columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))

    sinais: dict[str, pd.Series] = {}
    for ticker in tickers:
        close = fechamento[ticker].dropna()
        probs = walk_forward_ml(close, volume[ticker])["probs"]
        sinais[ticker] = hysteresis_signal(
            probs["logistica_C0.1"].dropna()).shift(1)

    indices_ano: dict[int, pd.DatetimeIndex] = {}
    segmentos: list[Segmento] = []
    for ano, lista in sorted(escolhas.items()):
        inicio = pd.Timestamp(f"{ano}-04-15")
        fim = pd.Timestamp(f"{ano + 1}-04-15")
        series_papel: dict[str, pd.DataFrame] = {}
        for ticker in lista:
            close = fechamento[ticker].dropna()
            posicao = sinais[ticker].reindex(close.index).fillna(0.0)
            quadro = pd.DataFrame({
                "retorno": close.pct_change(),
                "posicao": posicao,
                # Mudança calculada na série cheia, como no
                # desenho original, antes de recortar a janela.
                "mudanca": posicao.diff().abs().fillna(0.0),
            }).loc[inicio:fim]
            series_papel[ticker] = quadro
        uniao = series_papel[lista[0]].index
        for quadro in series_papel.values():
            uniao = uniao.union(quadro.index)
        indices_ano[ano] = uniao
        posicao_no_indice = {data: i for i, data in enumerate(uniao)}
        for ticker, quadro in series_papel.items():
            segmentos.append(Segmento(
                ano=ano,
                ticker=ticker,
                indices=np.array(
                    [posicao_no_indice[d] for d in quadro.index]),
                retorno=quadro["retorno"].to_numpy(dtype=float),
                posicao=quadro["posicao"].to_numpy(dtype=float),
                mudanca_real=quadro["mudanca"].to_numpy(dtype=float),
            ))
    return indices_ano, segmentos


def retorno_carteira(indices_ano: dict[int, pd.DatetimeIndex],
                     segmentos: list[Segmento],
                     posicoes: list[np.ndarray],
                     mudancas: list[np.ndarray]) -> np.ndarray:
    """Retorno diário da carteira: média dos papéis, vaga de 10%.

    Cada papel contribui ``posicao * retorno + (1-posicao) *
    caixa - mudanca * custo``; a média diária entre os papéis da
    janela é o retorno da carteira (10 papéis, logo 10% por
    vaga). Dias em que o retorno do papel é NaN (primeiro pregão
    da série) ficam fora da média daquele dia, como no
    ``concat(...).mean(axis=1)`` original. As janelas anuais são
    concatenadas em ordem, como no desenho original.
    """
    por_ano: dict[int, np.ndarray] = {}
    for ano, indice in sorted(indices_ano.items()):
        soma = np.zeros(len(indice))
        conta = np.zeros(len(indice))
        for seg, pos, mud in zip(segmentos, posicoes, mudancas):
            if seg.ano != ano:
                continue
            serie = (pos * seg.retorno
                     + (1.0 - pos) * CAIXA_DIA - mud * CUSTO)
            validos = ~np.isnan(serie)
            np.add.at(soma, seg.indices[validos], serie[validos])
            np.add.at(conta, seg.indices[validos], 1.0)
        por_ano[ano] = soma / conta
    return np.concatenate([por_ano[ano] for ano in sorted(por_ano)])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeticoes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    indices_ano, segmentos = montar_segmentos()
    posicoes_reais = [seg.posicao for seg in segmentos]
    mudancas_reais = [seg.mudanca_real for seg in segmentos]
    retorno_real = retorno_carteira(
        indices_ano, segmentos, posicoes_reais, mudancas_reais)
    real = metricas(retorno_real)
    exposicao_real = float(np.mean(
        np.concatenate(posicoes_reais)))
    print(f"Real: CAGR {real['cagr_%']:.2f}%  "
          f"Sharpe {real['sharpe_sobre_caixa']:.3f}  "
          f"DD {real['drawdown_%']:.2f}%  "
          f"exposição média {exposicao_real:.2%}  "
          f"({len(retorno_real)} pregões, "
          f"{len(segmentos)} papel-ano)")

    # Distribuição nula: deslocamento circular independente por
    # papel-ano. A mudança no nulo é circular (primeiro dia contra
    # o último da série deslocada), o que preserva exatamente o
    # número de transições e, portanto, o custo total de giro.
    rng = np.random.default_rng(args.seed)
    linhas_nulo: list[dict[str, float]] = []
    for _ in range(args.repeticoes):
        posicoes_nulo: list[np.ndarray] = []
        mudancas_nulo: list[np.ndarray] = []
        for seg in segmentos:
            n = len(seg.posicao)
            deslocamento = int(rng.integers(1, n)) if n > 1 else 0
            pos = np.roll(seg.posicao, deslocamento)
            mud = np.abs(pos - np.roll(pos, 1))
            posicoes_nulo.append(pos)
            mudancas_nulo.append(mud)
        retorno_nulo = retorno_carteira(
            indices_ano, segmentos, posicoes_nulo, mudancas_nulo)
        m = metricas(retorno_nulo)
        m["exposicao_media_%"] = float(
            np.mean(np.concatenate(posicoes_nulo))) * 100
        linhas_nulo.append(m)
    nulo = pd.DataFrame(linhas_nulo)

    real_com_exposicao = dict(real)
    real_com_exposicao["exposicao_media_%"] = exposicao_real * 100
    resumo: list[dict[str, float | str]] = []
    for metrica in ["cagr_%", "sharpe_sobre_caixa", "drawdown_%",
                    "exposicao_media_%"]:
        valores = nulo[metrica].to_numpy()
        valor_real = real_com_exposicao[metrica]
        resumo.append({
            "metrica": metrica,
            "real": valor_real,
            "nulo_media": float(valores.mean()),
            "nulo_mediana": float(np.median(valores)),
            "nulo_p5": float(np.percentile(valores, 5)),
            "nulo_p95": float(np.percentile(valores, 95)),
            # Percentil do real: fração dos nulos abaixo dele.
            "percentil_real": float((valores < valor_real).mean() * 100),
            # P-valor unilateral: fração dos nulos >= real.
            "p_valor_unilateral": float((valores >= valor_real).mean()),
            "repeticoes": args.repeticoes,
            "seed": args.seed,
        })
    resultado = pd.DataFrame(resumo)
    destino = Path(__file__).resolve().parent
    resultado.to_csv(destino / "teste_nulo_entradas_resultado.csv",
                     index=False)
    nulo.to_csv(destino / "teste_nulo_entradas_distribuicao.csv",
                index=False)
    pd.set_option("display.width", 200)
    print(resultado.to_string(index=False,
                                float_format=lambda v: f"{v:.4f}"))


if __name__ == "__main__":
    main()
