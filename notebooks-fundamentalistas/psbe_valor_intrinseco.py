"""PSBe: Preço Sugerido pelo Balanço, Exponencial no lucro.

Fórmula de fórum (Infomoney/Pense Rico), recuperada dos notebooks
PSBe.ipynb/PSBe2.ipynb (fev-mar/2021) e da planilha "Valuation /
PSBe" registrado:

    Valor PSBe = PL + RL + RNO
                 + (LL - RNO) * |ML|^(-k * |ML|)

onde PL é patrimônio líquido, RL receita líquida 12m, RNO resultado
não operacional, LL lucro líquido 12m, ML = LL/RL margem líquida e
k uma constante (7,65 na fórmula original; 7 na planilha original).

Leitura econômica do termo exponencial: |ML|^(-k|ML|) =
exp(-k|ML| ln|ML|) funciona como um múltiplo P/L implícito sobre o
lucro operacional (LL-RNO). Para k=7,65 ele vale ~5,8x com margem
de 10%, ~11,7x com 20%, atinge o máximo de ~16,6x em margem de
1/e = 36,8% e volta a 1x com margem de 100%. Ou seja: a fórmula
paga múltiplo maior por lucro de margem intermediária e múltiplo
menor nos extremos. Somam-se ainda 1x o patrimônio e 1x a receita.

Nos notebooks, k era otimizado maximizando a correlação entre o
valor PSBe e o valor de mercado contemporâneo. Isso calibra a
fórmula para reproduzir o preço de hoje, não para prever retorno;
aqui k é fixado a priori (7,65 e 7) e também estimado em
walk-forward (correlação log nos cortes anteriores) para separar
calibração de previsão.

Teste: mesmo painel point-in-time CVM dos demais modelos, cortes
de abril de 2020-2025, desconto = Valor PSBe/valor de mercado - 1,
top 10/20 equiponderado, custo de 25 bps, benchmarks universo
equiponderado e BOVA11 (proxy do IBOV), excesso e alfa/beta.
RNO aproximado por LL/(1-25,64%) - EBIT, como no notebook original;
variante sem RNO reproduz a planilha (coluna vazia = 0).
"""

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor

ETR = 0.2564


def multiplicador(margem: float, k: float = 7.65) -> float:
    """Múltiplo implícito exp(-k|m| ln|m|), simétrico no sinal."""
    m = abs(margem)
    if m == 0 or not np.isfinite(m):
        return 1.0
    return float(np.exp(-k * m * np.log(m)))


def valor_psbe(patrimonio, receita, lucro, rno=0.0, k=7.65):
    """Valor do equity pela fórmula PSBe."""
    margem = lucro / receita if receita else np.nan
    return (patrimonio + receita + rno
            + (lucro - rno) * multiplicador(margem, k))


def adicionar_psbe(painel: pd.DataFrame) -> pd.DataFrame:
    """Colunas de desconto PSBe para as variantes de k e de RNO."""
    saida = painel.copy()
    rno = saida["lucro"] / (1 - ETR) - saida["ebit"]
    variantes = {
        "desconto_psbe_k765": (rno, 7.65),
        "desconto_psbe_k7": (rno, 7.0),
        "desconto_psbe_sem_rno": (pd.Series(0.0, index=saida.index), 7.65),
    }
    for coluna, (r, k) in variantes.items():
        valores = [valor_psbe(pl, rl, ll, rno_i, k) for pl, rl, ll, rno_i
                   in zip(saida["patrimonio"], saida["receita"],
                          saida["lucro"], r)]
        saida[coluna] = np.array(valores) / saida["valor_mercado"] - 1
    return saida


def k_walk_forward(painel: pd.DataFrame) -> pd.DataFrame:
    """k calibrado só nos cortes anteriores, por correlação em log.

    Reproduz o critério dos notebooks (máxima correlação com o valor
    de mercado), mas sem olhar o ano do teste.
    """
    saida = painel.copy()
    saida["desconto_psbe_k_wf"] = np.nan
    saida["k_wf"] = np.nan
    rno = saida["lucro"] / (1 - ETR) - saida["ebit"]
    for ano in sorted(saida["ano"].unique()):
        treino = saida[saida["ano"] < ano]
        if len(treino) < 50:
            continue
        melhor_k, melhor_corr = 7.65, -np.inf
        for k in np.arange(2.0, 14.01, 0.25):
            valores = np.array([valor_psbe(pl, rl, ll, r, k)
                                for pl, rl, ll, r in zip(
                                    treino["patrimonio"], treino["receita"],
                                    treino["lucro"],
                                    rno[treino.index])])
            valido = valores > 0
            corr = np.corrcoef(np.log(valores[valido]),
                               np.log(treino["valor_mercado"][valido]))[0, 1]
            if corr > melhor_corr:
                melhor_k, melhor_corr = k, corr
        teste = saida["ano"] == ano
        valores = np.array([valor_psbe(pl, rl, ll, r, melhor_k)
                            for pl, rl, ll, r in zip(
                                saida.loc[teste, "patrimonio"],
                                saida.loc[teste, "receita"],
                                saida.loc[teste, "lucro"], rno[teste])])
        saida.loc[teste, "desconto_psbe_k_wf"] = (
            valores / saida.loc[teste, "valor_mercado"] - 1)
        saida.loc[teste, "k_wf"] = melhor_k
    return saida


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    painel = k_walk_forward(adicionar_psbe(painel))
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    teste.to_csv("psbe_previsoes.csv", index=False)
    print("k walk-forward por ano:",
          teste.groupby("ano")["k_wf"].first().to_dict())

    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_universo = valor.metricas(universo, universo)["cagr"]
    cagr_bova = valor.metricas(bova, bova)["cagr"]
    print(f"Universo CAGR {cagr_universo:.1%} | BOVA11 CAGR {cagr_bova:.1%}")

    linhas = []
    for coluna in [c for c in teste.columns
                   if c.startswith("desconto_psbe")]:
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, carteiras = valor.retorno_carteira(teste, coluna, n)
            m_u = valor.metricas(retornos, universo)
            m_b = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            linhas.append({
                "estrategia": coluna.replace("desconto_", ""), "top_n": n,
                "spearman": rho, "cagr": m_u["cagr"],
                "cagr_sem_2020": (1 + sem_2020).prod()
                ** (1 / len(sem_2020)) - 1,
                "vol_anual": m_u["vol_anual"],
                "drawdown_anual": m_u["drawdown_anual"],
                "excesso_universo": m_u["cagr"] - cagr_universo,
                "alfa_universo": m_u["alfa"], "beta_universo": m_u["beta"],
                "excesso_bova11": m_b["cagr"] - cagr_bova,
                "alfa_bova11": m_b["alfa"], "beta_bova11": m_b["beta"],
            })
            if coluna == "desconto_psbe_k765" and n == 10:
                print("\nCarteiras PSBe k=7,65 top 10:")
                for ano, tickers in carteiras.items():
                    print(ano, ", ".join(tickers))
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("psbe_resultado.csv", index=False)
    print("\n", resultado.round(3).to_string(index=False))
