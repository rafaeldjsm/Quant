"""Eleição do retorno futuro de 12 meses sobre a mesma base CVM.

Pergunta: as variáveis que explicam o preço (eleição do múltiplo,
eleicao_multiplo_cvm.py) também PREVEEM retorno? São perguntas
diferentes: explicar preço é contemporâneo; prever retorno exige que
o mercado não tenha incorporado a informação.

Desenho (pré-registrado, sem otimização):
- Base: painel_cvm_eleicao.csv (cortes de 15 de abril, DFP versão 1
  recebida antes do corte, financeiras fora, uma classe por empresa).
  Só cortes de 2019 a 2025, para o retorno de 12 meses estar completo
  (o corte de 2026 ainda não tem 12 meses decorridos).
- Alvo: retorno total (preço ajustado por dividendos/splits, Yahoo)
  de 15 de abril do ano do corte a 15 de abril do ano seguinte,
  MENOS o retorno do BOVA11 na mesma janela (excesso de retorno).
  Janelas anuais não se sobrepõem.
- Candidatas: as mesmas 9 da eleição do múltiplo MAIS o próprio
  earnings_yield (EBIT/EV) — aqui ele é legítimo, porque o alvo é
  retorno futuro, não preço: é o fator valor clássico.
- Residualização por ano e por setor, igual à eleição do múltiplo,
  para a eleição enxergar variação dentro do setor no mesmo ano.
- Leitura econômica complementar: correlação de Spearman de cada
  candidata com o excesso de retorno (residualizados) e spread de
  quintis dentro do ano para earnings_yield e roc.

Limitações: universo da lista atual de papéis (sobrevivência
residual — empresa que quebrou/saiu não entra, o que infla retornos
e pode inflar o prêmio de valor); setor da brapi é grosseiro;
empresa-ano repetida não é observação independente; a eleição é
descritiva sobre o período inteiro, NÃO validação fora da amostra —
para isso, eleger só com cortes antigos e testar nos recentes.
Sem dinheiro real: laboratório de pesquisa.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf
from scipy import stats

from exemplo_valor_acao import eleger

AQUI = Path(__file__).parent
from crescimento_exponencial import COLUNAS_CRESCIMENTO

CANDIDATAS = ["earnings_yield", "roc", "roe", "mrg_ebit", "mrg_liq",
              "div_liq_ebit", "cresc_receita", "log_receita",
              "log_liquidez", "patrimonio_ativo_circ"] + COLUNAS_CRESCIMENTO
ALVO = "excesso_retorno_12m"


def preco_em(serie: pd.Series, data: pd.Timestamp) -> float:
    """Último preço ajustado disponível até a data (as-of)."""
    trecho = serie.loc[:data].dropna()
    return float(trecho.iloc[-1]) if len(trecho) else np.nan


def montar_retornos(painel: pd.DataFrame) -> pd.DataFrame:
    """Anexa retorno de 12 meses e excesso vs. BOVA11 a cada corte."""
    tickers = sorted(painel["stock"].unique())
    simbolos = [f"{t}.SA" for t in tickers] + ["BOVA11.SA"]
    bruto = yf.download(simbolos, start="2019-01-01", auto_adjust=False,
                        progress=False, threads=True)
    ajustado = bruto["Adj Close"].rename(
        columns=lambda c: c.replace(".SA", ""))

    linhas = []
    for _, linha in painel.iterrows():
        inicio = pd.Timestamp(f"{int(linha['ano'])}-04-15")
        fim = pd.Timestamp(f"{int(linha['ano']) + 1}-04-15")
        p0 = preco_em(ajustado[linha["stock"]], inicio)
        p1 = preco_em(ajustado[linha["stock"]], fim)
        b0 = preco_em(ajustado["BOVA11"], inicio)
        b1 = preco_em(ajustado["BOVA11"], fim)
        linha = linha.copy()
        linha["retorno_12m"] = p1 / p0 - 1 if p0 and p1 else np.nan
        linha[ALVO] = linha["retorno_12m"] - (b1 / b0 - 1)
        linhas.append(linha)
    return pd.DataFrame(linhas)


def residualizar(df: pd.DataFrame, colunas: list[str],
                 grupo: str) -> pd.DataFrame:
    """Remove a média do grupo de cada coluna (transformação within)."""
    saida = df.copy()
    for coluna in colunas:
        saida[coluna] = df[coluna] - df.groupby(grupo)[coluna].transform("mean")
    return saida


if __name__ == "__main__":
    painel = pd.read_csv(AQUI / "painel_cvm_eleicao.csv")
    painel = painel[painel["ano"] <= 2025]  # 2026 sem 12 meses completos
    painel = montar_retornos(painel)
    painel = painel.dropna(subset=[ALVO] + CANDIDATAS)
    # winsoriza o alvo: retorno de 12 meses tem cauda brutal
    painel[ALVO] = painel[ALVO].clip(
        lower=painel[ALVO].quantile(0.01),
        upper=painel[ALVO].quantile(0.99))
    print(f"Painel: {len(painel)} empresa-ano, "
          f"{painel['CD_CVM'].nunique()} empresas, "
          f"cortes {sorted(painel['ano'].unique())}")
    print(painel.groupby("ano")[ALVO].agg(["count", "median"]).round(3))

    # correlação de Spearman residualizada (ano e setor), período
    # inteiro e subperíodos — leitura de sinal e estabilidade temporal
    resid = residualizar(residualizar(painel, [ALVO] + CANDIDATAS, "ano"),
                         [ALVO] + CANDIDATAS, "setor")
    print("\nSpearman com excesso de retorno (residualizado):")
    for coluna in CANDIDATAS:
        rho, _ = stats.spearmanr(resid[coluna], resid[ALVO])
        antes = resid[painel["ano"] <= 2021]
        depois = resid[painel["ano"] >= 2022]
        rho_a, _ = stats.spearmanr(antes[coluna], antes[ALVO])
        rho_d, _ = stats.spearmanr(depois[coluna], depois[ALVO])
        print(f"  {coluna:26s} total {rho:+.3f}  "
              f"2019-21 {rho_a:+.3f}  2022-25 {rho_d:+.3f}")

    # spread de quintis dentro do ano: topo menos base da candidata
    print("\nSpread de quintis (excesso médio, topo - base, dentro do ano):")
    for coluna in ["earnings_yield", "roc"]:
        painel["quintil"] = painel.groupby("ano")[coluna].transform(
            lambda s: pd.qcut(s, 5, labels=False, duplicates="drop"))
        medias = painel.groupby("quintil")[ALVO].mean()
        print(f"  {coluna}: " +
              " ".join(f"Q{int(q)+1} {v:+.1%}" for q, v in medias.items()) +
              f"  spread {medias.iloc[-1] - medias.iloc[0]:+.1%}")

    # eleição completa, mesmo protocolo da eleição do múltiplo
    painel_ano = residualizar(painel, [ALVO] + CANDIDATAS, "ano")
    tabela = eleger(painel_ano, ALVO, CANDIDATAS, k=5)
    print("\nEleição dentro do setor e do ano (alvo: excesso 12m):")
    print(tabela[["votos", "consenso", "escore", "estabilidade"]].round(2))
    tabela.to_csv(AQUI / "eleicao_retorno_resultado.csv")
    painel.to_csv(AQUI / "painel_cvm_retorno.csv", index=False)
