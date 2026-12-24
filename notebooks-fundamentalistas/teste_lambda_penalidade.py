"""Compara a força da penalidade por quedas (lambda) no crescimento.

Pedido registrado (16/12/2026): testar penalidade mais suave que a
original (lambda=1), especificamente 0,25 e 0,5.

Três leituras, todas na mesma base corrigida:
1. Spearman residualizado (ano e setor) com o excesso de retorno de
   12 meses — a variável prevê retorno?
2. Spearman residualizado com o earnings yield contemporâneo — a
   variável ajuda a explicar o múltiplo?
3. Ablação no valor intrínseco: CAGR top 10 do Random Forest log(EV)
   e do yield Ridge usando cada variante de crescimento.

Cuidado de leitura: escolher lambda pelo melhor resultado nesta
amostra é uma forma leve de overfitting. O objetivo é verificar se
a penalidade suave domina a forte de forma consistente nas três
leituras, não otimizar o terceiro decimal.
"""

import pandas as pd
from scipy import stats

from crescimento_exponencial import adicionar_crescimentos

VARIANTES = {
    "sem penalidade": ["cresc_receita_exp", "cresc_lucro_exp"],
    "lambda 0,25": ["cresc_receita_exp_pen25", "cresc_lucro_exp_pen25"],
    "lambda 0,5": ["cresc_receita_exp_pen50", "cresc_lucro_exp_pen50"],
    # Colunas explícitas: `_exp_pen` virou alias de lambda=0,25 após
    # a adoção do padrão, então não pode representar lambda=1 aqui.
    "lambda 1,0": ["cresc_receita_exp_pen100", "cresc_lucro_exp_pen100"],
}


def residualizar(painel: pd.DataFrame, coluna: str) -> pd.Series:
    """Remove médias de ano e de setor (efeitos fixos aditivos)."""
    serie = painel[coluna].astype(float)
    return (serie
            - painel.groupby("ano")[coluna].transform("mean")
            - painel.groupby("setor")[coluna].transform("mean")
            + serie.mean())


def spearman_residualizado(painel, candidata, alvo):
    x = residualizar(painel, candidata)
    y = residualizar(painel, alvo)
    valido = x.notna() & y.notna()
    return stats.spearmanr(x[valido], y[valido]).statistic


if __name__ == "__main__":
    retorno = adicionar_crescimentos(pd.read_csv("painel_cvm_retorno.csv"))
    multiplo = adicionar_crescimentos(pd.read_csv("painel_cvm_eleicao.csv"))

    print("Spearman residualizado por ano e setor:")
    linhas = []
    for rotulo, (col_receita, col_lucro) in VARIANTES.items():
        linhas.append({
            "variante": rotulo,
            "lucro_retorno": spearman_residualizado(
                retorno, col_lucro, "excesso_retorno_12m"),
            "receita_retorno": spearman_residualizado(
                retorno, col_receita, "excesso_retorno_12m"),
            "lucro_multiplo": spearman_residualizado(
                multiplo, col_lucro, "earnings_yield"),
            "receita_multiplo": spearman_residualizado(
                multiplo, col_receita, "earnings_yield"),
        })
    print(pd.DataFrame(linhas).round(3).to_string(index=False))

    # Ablação no valor intrínseco, mesmo painel e mesmo walk-forward.
    import valor_intrinseco_backtest as valor

    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = adicionar_crescimentos(painel)
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    base_ev = [c for c in valor.FEATURES_EV if "_exp" not in c]
    base_yield = [c for c in valor.FEATURES_YIELD if "_exp" not in c]

    def cagr_top10(previsoes, coluna):
        retornos, _ = valor.retorno_carteira(previsoes, coluna, 10)
        return (1 + retornos).prod() ** (1 / len(retornos)) - 1

    print("\nValor intrínseco top 10 (CAGR), por variante de crescimento:")
    for rotulo, colunas in [("sem crescimento", [])] + list(VARIANTES.items()):
        valor.FEATURES_EV = base_ev + colunas
        valor.FEATURES_YIELD = base_yield + colunas
        previsoes = valor.gerar_previsoes(painel)
        print(f"{rotulo:>16}: RF log(EV) "
              f"{cagr_top10(previsoes, 'desconto_ev_random_forest'):.1%} | "
              f"yield Ridge "
              f"{cagr_top10(previsoes, 'desconto_yield_ridge'):.1%} | "
              f"OLS {cagr_top10(previsoes, 'desconto_ev_ols'):.1%}")
