"""Crescimento médio por regressão exponencial, com penalidade por quedas.

Motivação (pedido registrado, 16/12/2026): o CAGR simples usa só os
extremos da série. Uma queda intermediária seguida de recuperação pode
inflar a leitura de crescimento, e o CAGR nem enxerga o caminho.

Desenho:

1. Regressão exponencial: ajusta log(y) contra o tempo por OLS.
   A inclinação beta vira taxa anual g = exp(beta) - 1. Todos os anos
   da janela participam, não só o primeiro e o último.
2. Penalidade por quedas: calcula a magnitude média das variações
   negativas de log(y) entre anos consecutivos,

       penalidade = média(|min(delta log y, 0)|),

   e usa beta_penalizado = beta - lambda * penalidade, com lambda=0,25
   como padrão: o teste de 16/12/2026 (teste_lambda_penalidade.py)
   mostrou que lambda=1 enfraquece o sinal e que 0,25 preserva
   quase todo ele, mantendo a punição conceitual à queda. Empresa que cresce de
   forma estável não é penalizada; empresa que cai e recupera tem a
   taxa reduzida, mesmo com os mesmos extremos.
3. Lucro pode ser negativo, onde log não existe. Nesse caso usa
   z = asinh(y / escala), com escala igual à mediana dos valores
   absolutos da janela. Para lucro bem acima da escala, asinh se
   comporta como log; perto de zero ou negativo, evita explosão.
   Receita positiva usa log diretamente.

Janela padrão: 5 DFPs anuais anteriores ao corte de abril, ou seja,
4 intervalos anuais. Só entram DFPs de exercícios já encerrados e
recebidos antes do corte, preservando o desenho point-in-time.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path.home() / "workspace/your_files/backtest-lab"
sys.path.insert(0, str(LAB))

COLUNAS_CRESCIMENTO = [
    "cresc_receita_exp", "cresc_receita_exp_pen",
    "cresc_lucro_exp", "cresc_lucro_exp_pen",
]


def taxa_exponencial(valores: np.ndarray,
                     lambda_penalidade: float = 1.0) -> tuple[float, float]:
    """Devolve (taxa exponencial, taxa penalizada por quedas).

    `valores` é a série anual em ordem cronológica. Séries com menos
    de 3 observações válidas devolvem NaN.
    """
    y = np.asarray(valores, dtype=float)
    y = y[np.isfinite(y)]
    if len(y) < 3:
        return np.nan, np.nan

    if np.all(y > 0):
        z = np.log(y)
    else:
        escala = np.median(np.abs(y))
        if escala <= 0:
            return np.nan, np.nan
        z = np.arcsinh(y / escala)

    tempo = np.arange(len(z), dtype=float)
    beta = np.polyfit(tempo, z, 1)[0]
    variacoes = np.diff(z)
    penalidade = np.mean(np.abs(np.minimum(variacoes, 0)))
    taxa = np.exp(beta) - 1
    taxa_penalizada = np.exp(beta - lambda_penalidade * penalidade) - 1
    # Taxas extremas são artefato de base pequena, não crescimento.
    return float(np.clip(taxa, -0.9, 2.0)), float(
        np.clip(taxa_penalizada, -0.9, 2.0))


def adicionar_crescimentos(painel: pd.DataFrame,
                           janela: int = 5) -> pd.DataFrame:
    """Acrescenta crescimento exponencial de receita e lucro ao painel.

    Para um corte em abril do ano Y, usa as DFPs dos exercícios
    Y-janela até Y-1. A extração reaproveita o cache do laboratório.
    """
    from magic_backtest_cvm import extrair_dfp

    anos_corte = sorted(painel["ano"].unique())
    anos_dfp = range(min(anos_corte) - janela, max(anos_corte))
    historico: dict[int, pd.DataFrame] = {}
    pasta_original = Path.cwd()
    try:
        os.chdir(LAB)  # cache de DFPs vive em backtest-lab/resultados_magic
        for ano in anos_dfp:
            quadro = extrair_dfp(ano).drop_duplicates("CD_CVM")
            historico[ano] = quadro.set_index("CD_CVM")
    finally:
        os.chdir(pasta_original)

    saida = painel.copy()
    for coluna in COLUNAS_CRESCIMENTO:
        saida[coluna] = np.nan
    for prefixo in ("cresc_receita", "cresc_lucro"):
        for rotulo in ("pen25", "pen50", "pen100"):
            saida[f"{prefixo}_exp_{rotulo}"] = np.nan

    for indice, linha in saida.iterrows():
        ano_corte = int(linha["ano"])
        codigo = str(linha["CD_CVM"]).zfill(6)
        for variavel, prefixo in [("receita", "cresc_receita"),
                                  ("lucro", "cresc_lucro")]:
            serie = []
            for ano_dfp in range(ano_corte - janela, ano_corte):
                quadro = historico.get(ano_dfp)
                if quadro is not None and codigo in quadro.index:
                    serie.append(quadro.loc[codigo, variavel])
                else:
                    serie.append(np.nan)
            serie = np.array(serie, dtype=float)
            taxa, taxa_pen = taxa_exponencial(serie, lambda_penalidade=0.25)
            saida.loc[indice, f"{prefixo}_exp"] = taxa
            saida.loc[indice, f"{prefixo}_exp_pen"] = taxa_pen
            # `_exp_pen` é o alias do padrão adotado (lambda=0,25).
            # As colunas explícitas evitam ambiguidade em reexecuções:
            # antes da adoção do padrão, `_exp_pen` significava lambda=1.
            for rotulo, lam in (("pen25", 0.25), ("pen50", 0.5),
                                ("pen100", 1.0)):
                saida.loc[indice, f"{prefixo}_exp_{rotulo}"] = (
                    taxa_exponencial(serie, lam)[1])
    return saida
