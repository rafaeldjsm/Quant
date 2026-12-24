"""Versão fiel simplificada do Valuation_FCFF4.ipynb (2021), corrigida.

Mantém a estrutura do notebook registrado:
- receita projetada por crescimento exponencial histórico, 10 anos;
- margem EBIT saneada (mediana dos anos anteriores, sem outliers);
- FCFF = NOPAT x (1 - g/ROC), reinvestimento implícito;
- WACC por empresa com pesos a valor de mercado;
- perpetuidade de 3% (PIB pelo Focus, como no original);
- equity = valor da firma + caixa - dívida bruta.

Correções dos pontos identificados na análise:
1. Crescimento com fade linear até a perpetuidade e teto de 15%
   (o original permitia 50% ao ano por 10 anos, sem fade).
2. Beta não mistura erro de estimação: Ke fixo de 15% e Kd
   pós-imposto de 8%, premissas declaradas num lugar só.
3. Escala monetária vem da base CVM corrigida, sem MULT fixo.
4. Backtest point-in-time com walk-forward de cortes, custo de
   25 bps, excesso e alfa/beta contra universo e BOVA11.

Variante "fiel_sem_correcao" reproduz o espírito original: sem
fade, teto de 50%, para medir o custo das correções.
"""

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor

PERPETUIDADE = 0.03
ANOS = 10
KE = 0.15
KD_POS_IMPOSTO = 0.08
ALIQUOTA = 0.34


def margem_saneada(painel: pd.DataFrame) -> pd.Series:
    """Mediana da margem EBIT dos anos até o corte, por empresa."""
    ordenado = painel.sort_values(["stock", "ano"])
    return ordenado.groupby("stock")["mrg_ebit"].transform(
        lambda s: s.expanding().median())


def valor_firma(linha: pd.Series, corrigido: bool = True) -> float:
    """Valor presente dos FCFF de 10 anos mais perpetuidade."""
    g_inicial = linha["cresc_receita_exp"]
    if not np.isfinite(g_inicial):
        return np.nan
    teto = 0.15 if corrigido else 0.50
    g_inicial = float(np.clip(g_inicial, -0.05, teto))
    margem = float(np.clip(linha["margem_saneada"], -0.2, 0.6))
    roc = float(np.clip(linha["roc"], 0.05, 0.40))
    divida = max(linha["divida_bruta"], 0.0)
    peso_divida = divida / (linha["valor_mercado"] + divida)
    wacc = KE * (1 - peso_divida) + KD_POS_IMPOSTO * peso_divida
    receita = linha["receita"]
    valor_presente = 0.0
    fcff = np.nan
    for ano in range(1, ANOS + 1):
        if corrigido:
            g = g_inicial + (PERPETUIDADE - g_inicial) * (ano - 1) / (ANOS - 1)
        else:
            g = g_inicial
        receita *= 1 + g
        nopat = receita * margem * (1 - ALIQUOTA)
        fcff = nopat * (1 - min(g, 0.8 * roc) / roc)
        valor_presente += fcff / (1 + wacc) ** ano
    terminal = fcff * (1 + PERPETUIDADE) / (wacc - PERPETUIDADE)
    return valor_presente + terminal / (1 + wacc) ** ANOS


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel["margem_saneada"] = margem_saneada(painel)
    teste = painel[painel.ano.between(2020, 2025)].dropna(
        subset=["retorno_12m", "retorno_bova11"]).copy()
    for nome, corrigido in [("fcff4_corrigido", True),
                            ("fcff4_fiel_sem_correcao", False)]:
        ev = teste.apply(lambda l: valor_firma(l, corrigido), axis=1)
        equity = ev + teste["caixa_total"] - teste["divida_bruta"]
        teste[f"desconto_{nome}"] = equity / teste["valor_mercado"] - 1
    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_universo = valor.metricas(universo, bova)["cagr"]
    cagr_bova = valor.metricas(bova, bova)["cagr"]
    linhas = []
    for nome in ("fcff4_corrigido", "fcff4_fiel_sem_correcao"):
        coluna = f"desconto_{nome}"
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, _ = valor.retorno_carteira(teste, coluna, n)
            m = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            linhas.append({
                "modelo": nome, "top_n": n, "spearman": round(rho, 3),
                "cagr_%": round(m["cagr"] * 100, 1),
                "cagr_sem_2020_%": round(
                    ((1 + sem_2020).prod() ** 0.2 - 1) * 100, 1),
                "excesso_universo_pp": round((m["cagr"] - cagr_universo) * 100, 1),
                "excesso_bova11_pp": round((m["cagr"] - cagr_bova) * 100, 1),
            })
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("valuation_fcff4_resultado.csv", index=False)
    print(resultado.to_string(index=False))
