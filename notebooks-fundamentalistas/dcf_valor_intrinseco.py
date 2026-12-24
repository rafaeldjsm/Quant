"""Valor intrínseco por DCF (fluxo de caixa descontado).

Pedido registrado (16/12/2026): estimar o crescimento do lucro pela
regressão exponencial (sem penalização), projetar o FCFF, descontar
pelo WACC, obter o valor intrínseco e investir nas ações de maior
desconto contra o valor de mercado.

Desenho, com premissas fixadas a priori e documentadas:

- NOPAT base = EBIT * (1 - 34%). O EBIT cresce à taxa estimada do
  lucro (cresc_lucro_exp), limitada a [-5%, +25%] ao ano, com fade
  linear até o crescimento terminal de 4% ao longo de 5 anos.
- FCFF pela identidade de Damodaran: FCFF = NOPAT * (1 - g/ROC).
  Crescer exige reinvestir; empresa com ROC baixo consome quase todo
  o NOPAT para crescer. ROC limitado a [5%, 40%] e g a no máximo
  80% do ROC, para o FCFF não ficar negativo por construção.
- WACC por empresa: Ke = 10% (livre de risco) + 1,0 * 5% (prêmio de
  risco) = 15%; Kd após impostos = 8%; pesos por valor de mercado do
  equity e dívida bruta contábil. Beta único é simplificação forte,
  declarada: o WACC varia aqui só pela alavancagem.
- Valor terminal de Gordon no ano 5 com g=4%.
- Equity intrínseco = EV do DCF - dívida líquida.
  Desconto = equity intrínseco / valor de mercado - 1.

Variantes: crescimento sem penalidade (pedido), com penalidade
lambda=0,25, crescimento zero (controle) e WACC +/- 2 p.p.
(sensibilidade). Backtest nos mesmos cortes de abril de 2020-2025,
top 10/20 equiponderado, custo de 25 bps sobre o giro, benchmarks
universo equiponderado e BOVA11, com excesso e alfa/beta.

Limitações: DCF com crescimento histórico extrapolado é sensível a
g e WACC; lucro crescendo não implica EBIT crescendo na mesma taxa;
beta único ignora risco setorial; premissas macro fixas não seguem
o ciclo de juros ano a ano. É um modelo de ranking, não uma
avaliação de empresa individual.
"""

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor
from crescimento_exponencial import adicionar_crescimentos

ALIQUOTA = 0.34
KE = 0.15
KD_APOS_IMPOSTOS = 0.08
G_TERMINAL = 0.04
ANOS_PROJECAO = 5


def wacc(valor_mercado: float, divida_bruta: float) -> float:
    """WACC com pesos a mercado; sem dívida, é o próprio Ke."""
    total = valor_mercado + max(divida_bruta, 0)
    if total <= 0:
        return KE
    peso_equity = valor_mercado / total
    return peso_equity * KE + (1 - peso_equity) * KD_APOS_IMPOSTOS


def valor_dcf(ebit: float, crescimento: float, roc: float,
              taxa_desconto: float) -> float:
    """EV pelo DCF de FCFF com fade de crescimento até o terminal."""
    if ebit <= 0 or not np.isfinite(crescimento):
        return np.nan
    roc = float(np.clip(roc, 0.05, 0.40)) if np.isfinite(roc) else 0.10
    g_inicial = float(np.clip(crescimento, -0.05, min(0.25, 0.8 * roc)))
    nopat = ebit * (1 - ALIQUOTA)
    valor_presente = 0.0
    for ano in range(1, ANOS_PROJECAO + 1):
        # Fade linear do crescimento inicial até o terminal.
        peso = (ano - 1) / ANOS_PROJECAO
        g = g_inicial * (1 - peso) + G_TERMINAL * peso
        nopat *= (1 + g)
        fcff = nopat * (1 - g / roc)
        valor_presente += fcff / (1 + taxa_desconto) ** ano
    fcff_terminal = nopat * (1 + G_TERMINAL) * (1 - G_TERMINAL / roc)
    valor_terminal = fcff_terminal / (taxa_desconto - G_TERMINAL)
    valor_presente += valor_terminal / (1 + taxa_desconto) ** ANOS_PROJECAO
    return valor_presente


def adicionar_descontos_dcf(painel: pd.DataFrame) -> pd.DataFrame:
    """Cria colunas desconto_dcf_* para cada variante de premissa."""
    saida = painel.copy()
    variantes = {
        "desconto_dcf": (saida["cresc_lucro_exp"], 0.0),
        "desconto_dcf_pen25": (saida["cresc_lucro_exp_pen"], 0.0),
        "desconto_dcf_g0": (pd.Series(0.0, index=saida.index), 0.0),
        "desconto_dcf_wacc_menos2": (saida["cresc_lucro_exp"], -0.02),
        "desconto_dcf_wacc_mais2": (saida["cresc_lucro_exp"], 0.02),
    }
    taxas = [wacc(vm, db) for vm, db in
             zip(saida["valor_mercado"], saida["divida_bruta"])]
    saida["wacc"] = taxas
    for coluna, (crescimento, ajuste_wacc) in variantes.items():
        ev = [valor_dcf(e, g, r, w + ajuste_wacc) for e, g, r, w in
              zip(saida["ebit"], crescimento, saida["roc"], taxas)]
        equity = np.array(ev) - saida["divida_liquida"].to_numpy()
        saida[coluna] = equity / saida["valor_mercado"].to_numpy() - 1
    return saida


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = adicionar_crescimentos(painel)
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    painel = adicionar_descontos_dcf(painel)
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    teste.to_csv("dcf_previsoes.csv", index=False)

    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    print(f"Universo CAGR {valor.metricas(universo, bova)['cagr']:.1%} | "
          f"BOVA11 CAGR {valor.metricas(bova, bova)['cagr']:.1%} | "
          f"WACC mediano {teste['wacc'].median():.1%}")

    linhas = []
    for coluna in [c for c in teste.columns if c.startswith("desconto_dcf")]:
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, carteiras = valor.retorno_carteira(teste, coluna, n)
            m_universo = valor.metricas(retornos, universo)
            m_bova = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            linhas.append({
                "estrategia": coluna.replace("desconto_", ""), "top_n": n,
                "spearman": rho, "cagr": m_universo["cagr"],
                "cagr_sem_2020": (1 + sem_2020).prod()
                ** (1 / len(sem_2020)) - 1,
                "vol_anual": m_universo["vol_anual"],
                "drawdown_anual": m_universo["drawdown_anual"],
                "excesso_universo": m_universo["cagr"]
                - valor.metricas(universo, universo)["cagr"],
                "alfa_universo": m_universo["alfa"],
                "beta_universo": m_universo["beta"],
                "excesso_bova11": m_bova["cagr"]
                - valor.metricas(bova, bova)["cagr"],
                "alfa_bova11": m_bova["alfa"], "beta_bova11": m_bova["beta"],
            })
            if coluna == "desconto_dcf" and n == 10:
                print("\nCarteiras DCF top 10:")
                for ano, tickers in carteiras.items():
                    print(ano, ", ".join(tickers))
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("dcf_resultado.csv", index=False)
    print("\n", resultado.round(3).to_string(index=False))
