"""Robustez da contribuição do crescimento ao valor intrínseco.

Pergunta (continuação de 16/12/2026): o ganho do Random Forest ao
adicionar crescimento exponencial de lucro/receita vem de qual
variável, de qual ano e de quantas trocas na carteira top 10?

Desenho:
1. Mesmo painel, mesmo walk-forward e mesmo custo do
   `valor_intrinseco_backtest.py`; só mudam as colunas de crescimento
   exponencial nas features do modelo log(EV).
2. Variantes: sem crescimento exponencial; só lucro; só receita;
   lucro+receita sem penalidade; lucro+receita com lambda=0,25;
   e as quatro colunas juntas (desenho atual do modelo principal,
   que inclui versão penalizada e não penalizada ao mesmo tempo).
3. Para cada variante: CAGR top 10/20, CAGR excluindo a carteira de
   2020, faixa de CAGR ao excluir um ano por vez (leave-one-year-out),
   excesso e alfa contra universo equiponderado e BOVA11, Spearman
   desconto-retorno, sobreposição média do top 10 com a variante sem
   crescimento e retornos anuais.

Limitações: seis carteiras anuais; excluir 2020 ou um ano qualquer é
diagnóstico de concentração, não validação independente. Escolher a
variante pelo melhor CAGR nesta amostra seria overfitting; o objetivo
é saber se o ganho depende de uma única peça frágil.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor
from crescimento_exponencial import adicionar_crescimentos

VARIANTES: dict[str, list[str]] = {
    "sem_crescimento_exp": [],
    "so_lucro_exp": ["cresc_lucro_exp"],
    "so_lucro_pen25": ["cresc_lucro_exp_pen25"],
    "so_receita_exp": ["cresc_receita_exp"],
    "so_receita_pen25": ["cresc_receita_exp_pen25"],
    "lucro_receita_exp": ["cresc_lucro_exp", "cresc_receita_exp"],
    "lucro_receita_pen25": ["cresc_lucro_exp_pen25",
                            "cresc_receita_exp_pen25"],
    "quatro_colunas_atual": ["cresc_receita_exp", "cresc_receita_exp_pen25",
                             "cresc_lucro_exp", "cresc_lucro_exp_pen25"],
}


def cagr(retornos: pd.Series) -> float:
    """CAGR de uma série de retornos anuais."""
    return float((1 + retornos).prod() ** (1 / len(retornos)) - 1)


def resumir(nome: str, previsoes: pd.DataFrame,
            universo: pd.Series, bova: pd.Series,
            carteiras_base: dict[int, list[str]] | None) -> dict:
    """Métricas da variante para o Random Forest log(EV)."""
    coluna = "desconto_ev_random_forest"
    ret10, carteiras = valor.retorno_carteira(previsoes, coluna, 10)
    ret20, _ = valor.retorno_carteira(previsoes, coluna, 20)
    m_universo = valor.metricas(ret10, universo)
    m_bova = valor.metricas(ret10, bova)
    rho = stats.spearmanr(previsoes[coluna], previsoes["retorno_12m"],
                          nan_policy="omit").statistic
    # Leave-one-year-out: quanto o CAGR depende de um único ano.
    loyo = [cagr(ret10.drop(ano)) for ano in ret10.index]
    if carteiras_base is None:
        sobreposicao = np.nan
    else:
        sobreposicao = float(np.mean([
            len(set(carteiras[ano]) & set(carteiras_base[ano]))
            for ano in carteiras]))
    return {
        "variante": nome,
        "cagr_top10": cagr(ret10),
        "cagr_top20": cagr(ret20),
        "cagr_top10_sem_2020": cagr(ret10.loc[ret10.index > 2020]),
        "cagr_loyo_min": min(loyo),
        "cagr_loyo_max": max(loyo),
        "excesso_universo_pp": cagr(ret10) - cagr(universo),
        "alfa_universo_pp": m_universo["alfa"],
        "beta_universo": m_universo["beta"],
        "excesso_bova11_pp": cagr(ret10) - cagr(bova),
        "alfa_bova11_pp": m_bova["alfa"],
        "beta_bova11": m_bova["beta"],
        "spearman_desconto_retorno": rho,
        "sobreposicao_top10_vs_sem": sobreposicao,
        "retornos_anuais": ";".join(
            f"{ano}:{ret:.3f}" for ano, ret in ret10.items()),
        "_carteiras": carteiras,
    }


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = adicionar_crescimentos(painel)
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])

    base_ev = [c for c in valor.FEATURES_EV if "_exp" not in c]
    linhas, carteiras_base = [], None
    universo = bova = None
    for nome, colunas in VARIANTES.items():
        valor.FEATURES_EV = base_ev + colunas
        previsoes = valor.gerar_previsoes(painel)
        if universo is None:
            universo = previsoes.groupby("ano")["retorno_12m"].mean()
            bova = previsoes.groupby("ano")["retorno_bova11"].first()
        linha = resumir(nome, previsoes, universo, bova, carteiras_base)
        if carteiras_base is None:
            carteiras_base = linha["_carteiras"]
            linha["sobreposicao_top10_vs_sem"] = 10.0
        linhas.append(linha)
        print(nome, "ok")

    resultado = pd.DataFrame(linhas).drop(columns="_carteiras")
    resultado.to_csv("robustez_crescimento_valor.csv", index=False)
    # Carteiras top 10 por variante/ano: permite auditar exatamente
    # quais trocas de papel produzem a diferença de CAGR.
    carteiras = pd.DataFrame([
        {"variante": linha["variante"], "ano": ano,
         "top10": ";".join(papeis)}
        for linha in linhas
        for ano, papeis in linha["_carteiras"].items()])
    carteiras.to_csv("robustez_crescimento_carteiras.csv", index=False)
    print(f"\nBenchmarks: universo {cagr(universo):.1%} | "
          f"BOVA11 {cagr(bova):.1%} | universo sem 2020 "
          f"{cagr(universo.loc[universo.index > 2020]):.1%} | "
          f"BOVA11 sem 2020 {cagr(bova.loc[bova.index > 2020]):.1%}")
    print(resultado.round(3).to_string(index=False))
