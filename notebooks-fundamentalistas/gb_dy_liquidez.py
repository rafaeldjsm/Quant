"""DY e PSBe como variáveis do GB log(EV): ablação na mesma régua.

Pedido registrado em 21/12/2026, a partir de duas observações: no
ranking do cadu/PenseRico o DY isolado foi o ingrediente mais forte,
e o desconto do PSBe nunca entrou como variável do gradient
boosting (foi testado como seletor isolado e o DCF entrou como
variável, o PSBe não).

Variantes, todas walk-forward nos cortes de abril de 2020-2025,
treino só nos cortes anteriores, hiperparâmetros fixos do GB,
top 10/20 equiponderado, custo de 25 bps, benchmarks universo
equiponderado e BOVA11, retornos em CAGR geométrico:
- base: as 15 variáveis + setor (GB log(EV) de referência, 28,8%).
- +dy: DY trailing aproximado (retorno total menos retorno de
  preço nos 12 meses anteriores ao corte), conhecido no corte.
- +psbe_desconto: log(PSBe/valor de mercado). Ressalva: o
  denominador é o próprio preço e o alvo log(EV) contém o valor de
  mercado, relação mecânica parecida com a do desconto DCF, que
  ficou fora do placar de melhores por possível vazamento.
- +psbe_nivel: log do valor PSBe em reais, sem preço no numerador
  nem denominador, a versão limpa da mesma informação.
- +dy+psbe_desconto e +dy+psbe_nivel: as duas juntas.

Também reporta quantas vagas do top 10 mudam contra a base, para
separar ganho de sinal de ganho de poucas trocas.
"""

import numpy as np
import pandas as pd
from scipy import stats

import psbe_valor_intrinseco as psbe
import ranking_cadu_greenblatt as cadu
import valor_intrinseco_backtest as valor


def preparar(painel: pd.DataFrame) -> pd.DataFrame:
    """Colunas novas: DY, desconto PSBe em log e nível PSBe em log."""
    painel = cadu.adicionar_dy(painel)
    rno = painel["lucro"] / (1 - psbe.ETR) - painel["ebit"]
    base = np.array([psbe.valor_psbe(pl, rl, ll, r, 7.65)
                     for pl, rl, ll, r in zip(painel["patrimonio"],
                                              painel["receita"],
                                              painel["lucro"], rno)])
    painel["psbe_desconto_log"] = np.where(
        base > 0, np.log(base / painel["valor_mercado"]), np.nan)
    painel["psbe_nivel_log"] = np.where(base > 0, np.log(base), np.nan)
    painel["liquidez_corrente"] = painel["ativo_circ"] / painel["passivo_circ"]
    painel["div_bruta_patrimonio"] = painel["divida_bruta"] / painel["patrimonio"]
    return painel


VARIANTES = {
    "base_dy": ["dy"],
    "dy_liquidez": ["dy", "liquidez_corrente"],
    "dy_div_patrimonio": ["dy", "div_bruta_patrimonio"],
    "dy_ambas": ["dy", "liquidez_corrente", "div_bruta_patrimonio"],
}


def gerar(painel: pd.DataFrame) -> pd.DataFrame:
    """Desconto estimado do GB para cada variante, walk-forward."""
    resultados = []
    for ano in range(2020, 2026):
        treino = painel[painel["ano"] < ano]
        teste = painel[painel["ano"] == ano].copy()
        for nome, extras in VARIANTES.items():
            features = valor.FEATURES_EV + extras
            Xtr, Xte = valor.preparar_X(treino, teste, features)
            log_ev = valor.ajustar_prever(
                "gradient_boosting", Xtr, treino["log_ev"], Xte)
            equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
            teste[f"desconto_{nome}"] = (
                equity / teste["valor_mercado"].to_numpy() - 1)
        resultados.append(teste)
    return pd.concat(resultados, ignore_index=True)


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    teste = gerar(preparar(painel))
    teste.to_csv("gb_dy_liquidez_previsoes.csv", index=False)

    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_u = valor.metricas(universo, universo)["cagr"]
    cagr_b = valor.metricas(bova, bova)["cagr"]
    print(f"Universo CAGR {cagr_u:.1%} | BOVA11 CAGR {cagr_b:.1%}")

    _, carteiras_base = valor.retorno_carteira(teste, "desconto_base_dy", 10)
    linhas = []
    for nome in VARIANTES:
        coluna = f"desconto_{nome}"
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, carteiras = valor.retorno_carteira(teste, coluna, n)
            m_u = valor.metricas(retornos, universo)
            m_b = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            trocas = (sum(len(set(carteiras[a])
                              - set(carteiras_base[a]))
                          for a in carteiras) if n == 10 else np.nan)
            linhas.append({
                "variante": nome, "top_n": n, "spearman": rho,
                "cagr": m_u["cagr"],
                "cagr_sem_2020": (1 + sem_2020).prod()
                ** (1 / len(sem_2020)) - 1,
                "vol_anual": m_u["vol_anual"],
                "drawdown_anual": m_u["drawdown_anual"],
                "excesso_universo": m_u["cagr"] - cagr_u,
                "excesso_bova11": m_b["cagr"] - cagr_b,
                "beta_bova11": m_b["beta"],
                "vagas_trocadas_top10": trocas,
            })
            if n == 10:
                print(f"\n{nome} top10 retornos anuais:",
                      retornos.round(3).to_dict())
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("gb_dy_liquidez_resultado.csv", index=False)
    print("\n", resultado.round(3).to_string(index=False))
