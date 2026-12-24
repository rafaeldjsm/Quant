#!/usr/bin/env python3
"""Teste nulo ajustado pela seleção sobre dados corrigidos (24/12/2026).

Reexecuta o desenho de teste_nulo_selecao_tecnicas.py (sete
técnicas, deslocamento circular por papel-ano, 1.000 repetições,
seed 42, dose anual normalizada) trocando apenas a seleção:
top 10 anual do GB base sobre o painel corrigido na auditoria
preço x ações de 21/12/2026 (coluna desconto_ev_gb de
valor_intrinseco_previsoes_corrigido.csv), cortes de abril
2020-2025, vaga de 10%, caixa a 10%/ano, custo de 10 bps,
hiperparâmetros da logística fixos.

Diferença declarada de régua: a dose alvo é a exposição natural
da logística na seleção corrigida (não os 44,97% da seleção
antiga, superseded), de modo que a logística real reproduz o
resultado corrigido já registrado. Cada candidata, real e nula,
é escalada em cada ano para a exposição anual da logística.

Critério de seleção no nulo: maior CAGR geométrico no recorte
completo (maior excesso contra benchmark fixo ordena igual).
Benchmarks: BOVA11 e buy & hold do próprio top 10 corrigido,
mesma régua, completo e sem 2020. Alfa de Jensen anualizado
por regressão diária do excesso sobre caixa contra o excesso
do benchmark sobre caixa, intercepto x 252.

Pesquisa sem dinheiro real; não é recomendação de investimento.
Uso: ~/workspace/.venv-ml/bin/python teste_nulo_selecao_corrigido.py
"""

from __future__ import annotations

import argparse
import warnings

warnings.filterwarnings("ignore")
from pathlib import Path

import numpy as np
import pandas as pd

import teste_nulo_selecao_tecnicas as base
from teste_nulo_entradas import CAIXA_DIA, metricas

AQUI = Path(__file__).resolve().parent
PREVISOES_CORRIGIDO = (Path.home() / "workspace/your_files"
                       / "notebooks-check"
                       / "valor_intrinseco_previsoes_corrigido.csv")
ANOS_SEM_2020 = [2021, 2022, 2023, 2024, 2025]


def fator_dose_corrigido(dados: dict, tecnica: str, ano: int) -> float:
    """Escala a técnica para a exposição anual da logística corrigida."""
    bloco = dados[ano]
    exp_tecnica = bloco[tecnica][bloco[f"valido_{tecnica}"]].mean()
    exp_log_ano = bloco["logistica"][
        bloco["valido_logistica"]].mean()
    return float(exp_log_ano / exp_tecnica) if exp_tecnica > 0 else 0.0


def alfa_anualizado(retorno: np.ndarray,
                    benchmark: np.ndarray) -> float:
    """Alfa de Jensen anualizado (%), regressão diária sobre caixa."""
    n = min(len(retorno), len(benchmark))
    mascara = np.isfinite(retorno[:n]) & np.isfinite(benchmark[:n])
    y = retorno[:n][mascara] - CAIXA_DIA
    x = benchmark[:n][mascara] - CAIXA_DIA
    beta = np.cov(x, y, ddof=1)[0, 1] / np.var(x, ddof=1)
    alfa_dia = y.mean() - beta * x.mean()
    return float(alfa_dia * 252 * 100)


def retorno_bh(dados: dict, anos: list[int] | None = None) -> np.ndarray:
    """Buy & hold equiponderado do top 10, sem custo nem caixa."""
    return np.concatenate([
        np.nanmean(dados[a]["retorno"], axis=0)
        for a in sorted(dados) if anos is None or a in anos])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeticoes", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    # Alias temporário: montar() lê desconto_ev_gradient_boosting.
    prev = pd.read_csv(PREVISOES_CORRIGIDO)
    alias = prev[["stock", "ano"]].copy()
    alias["desconto_ev_gradient_boosting"] = prev["desconto_ev_gb"]
    tmp = AQUI / "_previsoes_corrigido_alias.csv"
    alias.to_csv(tmp, index=False)
    base.PREVISOES = tmp
    base.fator_dose = fator_dose_corrigido
    try:
        indices_ano, dados, bova = base.montar()
    finally:
        tmp.unlink(missing_ok=True)

    exposicao_log = base.exposicao(dados, "logistica") * 100
    bh = retorno_bh(dados)
    bh_sem = retorno_bh(dados, ANOS_SEM_2020)
    datas = pd.DatetimeIndex(np.concatenate(
        [indices_ano[a].to_numpy() for a in sorted(indices_ano)]))
    bova_alinhado = bova.reindex(datas)
    bova_ret = bova_alinhado.to_numpy()
    datas_sem = pd.DatetimeIndex(np.concatenate(
        [indices_ano[a].to_numpy() for a in ANOS_SEM_2020]))
    bova_sem_ret = bova.reindex(datas_sem).to_numpy()
    benchmarks = {
        "bova11": (base.cagr(bova.to_numpy()),
                   base.cagr(bova.loc["2021-04-15":].to_numpy()),
                   bova_ret, bova_sem_ret),
        "bh_top10_corrigido": (base.cagr(bh), base.cagr(bh_sem),
                               bh, bh_sem),
    }

    reais: dict[str, dict] = {}
    retornos_reais: dict[str, np.ndarray] = {}
    for tecnica in base.TECNICAS:
        retorno = base.retorno_carteira(dados, tecnica)
        retorno_sem = base.retorno_carteira(
            dados, tecnica, anos=ANOS_SEM_2020)
        retornos_reais[tecnica] = retorno
        m = metricas(retorno)
        m["cagr_sem_2020_%"] = base.cagr(retorno_sem)
        m["exposicao_media_%"] = exposicao_log
        m["exposicao_natural_%"] = base.exposicao(dados, tecnica) * 100
        for nome, (cagr_b, cagr_b_sem, ret_b, ret_b_sem) in (
                benchmarks.items()):
            m[f"excesso_vs_{nome}_pp"] = m["cagr_%"] - cagr_b
            m[f"excesso_sem_2020_vs_{nome}_pp"] = (
                m["cagr_sem_2020_%"] - cagr_b_sem)
            m[f"alfa_vs_{nome}_%_ano"] = alfa_anualizado(retorno, ret_b)
            m[f"alfa_sem_2020_vs_{nome}_%_ano"] = alfa_anualizado(
                retorno_sem, ret_b_sem)
        reais[tecnica] = m
        print(f"{tecnica}: CAGR {m['cagr_%']:.2f}% "
              f"sem2020 {m['cagr_sem_2020_%']:.2f}% "
              f"Sharpe {m['sharpe_sobre_caixa']:.3f} "
              f"DD {m['drawdown_%']:.2f}% "
              f"exposição natural {m['exposicao_natural_%']:.2f}%")
    real = reais["logistica"]
    for nome, (cagr_b, cagr_b_sem, _, _) in benchmarks.items():
        print(f"{nome}: CAGR {cagr_b:.2f}% sem2020 {cagr_b_sem:.2f}%")
    print(f"Exposição logística corrigida: {exposicao_log:.2f}%")

    rng = np.random.default_rng(args.seed)
    linhas = []
    for _ in range(args.repeticoes):
        melhor = None
        for tecnica in base.TECNICAS:
            deslocamentos = {
                ano: rng.integers(1, dados[ano]["retorno"].shape[1],
                                  size=dados[ano]["retorno"].shape[0])
                for ano in sorted(dados)}
            retorno = base.retorno_carteira(dados, tecnica, deslocamentos)
            m = metricas(retorno)
            if melhor is None or m["cagr_%"] > melhor[1]["cagr_%"]:
                retorno_sem = base.retorno_carteira(
                    dados, tecnica, deslocamentos, anos=ANOS_SEM_2020)
                m["cagr_sem_2020_%"] = base.cagr(retorno_sem)
                melhor = (tecnica, m)
        tecnica_vencedora, m = melhor
        m = dict(m)
        m["tecnica_vencedora"] = tecnica_vencedora
        linhas.append(m)
    nulo = pd.DataFrame(linhas)
    print(nulo["tecnica_vencedora"].value_counts().to_string())

    resumo = []
    for metrica in ["cagr_%", "cagr_sem_2020_%", "sharpe_sobre_caixa",
                    "drawdown_%"]:
        valores = nulo[metrica].to_numpy()
        linha = {
            "metrica": metrica,
            "real_logistica": real[metrica],
            "nulo_selecao_media": float(valores.mean()),
            "nulo_selecao_mediana": float(np.median(valores)),
            "nulo_selecao_p5": float(np.percentile(valores, 5)),
            "nulo_selecao_p95": float(np.percentile(valores, 95)),
            "percentil_real": float((valores < real[metrica]).mean() * 100),
            "p_valor_ajustado_selecao": float(
                (valores >= real[metrica]).mean()),
            "exposicao_logistica_%": exposicao_log,
            "repeticoes": args.repeticoes, "seed": args.seed,
            "criterio_selecao": ("maior CAGR geométrico (maior excesso) "
                                 "no recorte completo"),
            "recorte": ("cortes abril 2020-2025, GB base top10 painel "
                        "corrigido 21/12/2026, vaga 10%, caixa 10%/ano, "
                        "custo 10bps, dose anual da logística corrigida"),
        }
        for nome in benchmarks:
            linha[f"excesso_real_vs_{nome}_pp"] = real[
                f"excesso_vs_{nome}_pp"]
            linha[f"excesso_sem_2020_vs_{nome}_pp"] = real[
                f"excesso_sem_2020_vs_{nome}_pp"]
            linha[f"alfa_real_vs_{nome}_%_ano"] = real[
                f"alfa_vs_{nome}_%_ano"]
            linha[f"alfa_sem_2020_vs_{nome}_%_ano"] = real[
                f"alfa_sem_2020_vs_{nome}_%_ano"]
            linha[f"cagr_{nome}_%"] = benchmarks[nome][0]
            linha[f"cagr_sem_2020_{nome}_%"] = benchmarks[nome][1]
        resumo.append(linha)
    resultado = pd.DataFrame(resumo)
    resultado.to_csv(
        AQUI / "teste_nulo_selecao_corrigido_resultado.csv", index=False)
    nulo.to_csv(
        AQUI / "teste_nulo_selecao_corrigido_distribuicao.csv",
        index=False)
    pd.DataFrame(reais).T.to_csv(
        AQUI / "teste_nulo_selecao_corrigido_tecnicas_reais.csv")
    pd.set_option("display.width", 250)
    print(resultado[["metrica", "real_logistica", "nulo_selecao_mediana",
                     "percentil_real", "p_valor_ajustado_selecao"]]
          .to_string(index=False, float_format=lambda v: f"{v:.4f}"))


if __name__ == "__main__":
    main()
