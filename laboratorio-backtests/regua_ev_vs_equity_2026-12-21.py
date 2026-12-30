"""Régua de ranking: desconto de EV x desconto de equity (21/12/2026).

Pergunta (proposta de Rafael): ordenar o top 10 por
Desconto % = (EV estimado - EV real) / EV real, em vez da régua
histórica do backtest/paper, desconto de equity =
equity estimado / valor de mercado - 1, muda o resultado?

Desenho: MESMA régua histórica da cadeia corrigida
(reexecutar_cadeia_corrigida.py / campeao_sem2020.py):
walk-forward, cortes de abril 2020-2025, treino só em cortes
anteriores, top 10 equiponderado, custo de 25 bps sobre o giro
(soma das mudanças de peso), CAGR geométrico (nunca média
aritmética de retorno), excesso contra BOVA11 e contra universo
equiponderado, recorte completo (6 carteiras) e sem 2020
(5 carteiras). Treino continua log(EV), hiperparâmetros fixos
(valor_intrinseco_backtest.modelo), sem otimização.

Fonte das previsões: valor_intrinseco_previsoes_corrigido.csv
(notebooks-check), saída walk-forward salva por
reexecutar_cadeia_corrigida.py sobre o painel corrigido
preço x ações. Não retreina: o EV estimado é recuperado por
identidade algébrica exata a partir do desconto de equity gravado:

    equity estimado = (1 + desconto_equity) * valor_mercado
    EV estimado     = equity estimado + dívida líquida
    desconto_EV     = EV estimado / EV real - 1
                    = desconto_equity * valor_mercado / EV real

(EV real = valor_mercado + dívida líquida, conferido linha a
linha; EV real > 0 em todas as 305 linhas, logo o sinal do
desconto não inverte e não há denominador quebrado. Equity
estimado <= 0 ocorre em poucas linhas de cauda inferior,
desconto_equity < -100%; ficam no fundo do ranking nas duas
réguas, sem tratamento especial, só sinalizadas.)

Modelos: GB log(EV) base (15 variáveis + setor) e GB evoluído
(base + DY + dívida bruta/patrimônio, o do paper/painel) como
principais; OLS e Random Forest log(EV) como sensibilidade,
mesmas variáveis do GB base. Para cada modelo, as duas réguas
de ranking sobre a MESMA previsão.

VALIDAÇÃO (porta obrigatória): antes de apresentar a régua EV,
reproduz os números equity publicados no painel corrigido
(GB base 25,25% completo / 6,05% sem 2020; evoluído 26,54% /
7,35%; excesso vs BOVA11 completo +8,37 / +9,66 p.p.; BOVA11
16,88% completo e 10,82% sem 2020; universo 14,70% / 2,64%).
Se qualquer um desviar mais de 0,05 p.p. do publicado
(arredondado a 2 casas), o script para sem gravar resultado EV.
Achado da validação: o BOVA11 sem 2020 recalculado da série
anual das previsões é 10,78%, não os 10,82% publicados
(desvio -0,04 p.p., dentro da tolerância; campeao_sem2020.py
fixava 10,82 como constante). Os excessos sem 2020 aqui usam
10,78%, a série consistente com as carteiras; contra 10,82%
todos seriam 0,04 p.p. menores.

retorno_carteira e metricas replicam linha a linha
valor_intrinseco_backtest.py (CUSTO=25 bps, CAIXA=10% no
alfa/beta de Jensen; o alfa usa média aritmética dentro da
regressão de Jensen, como no original, não é média de retorno
reportada). Réplica em vez de import para não disparar a
carga do cache de preços (precos.pkl) via baixar_precos: os
retornos de 12 meses e do BOVA11 já estão nas previsões salvas.

Saída: regua_ev_vs_equity_2026-12-21.csv (uma linha por
modelo x régua) e tabelas no terminal. Nota de leitura em
regua_ev_vs_equity_2026-12-21.md. Pesquisa, sem dinheiro real;
não altera paper, ADVFN, painel, site nem GitHub.

Uso: ~/workspace/.venv-ml/bin/python regua_ev_vs_equity_2026-12-21.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
PREVISOES = NB / "valor_intrinseco_previsoes_corrigido.csv"
SAIDA = AQUI / "regua_ev_vs_equity_2026-12-21.csv"

CUSTO = 0.0025  # 25 bps sobre o giro, como no original
CAIXA = 0.10    # caixa ilustrativo do alfa/beta, como no original
TOP_N = 10
TOLERANCIA_PP = 0.05  # porta de validação contra o publicado

# modelo -> (rótulo, coluna de desconto de equity nas previsões)
MODELOS = {
    "gb_base": ("GB log(EV) base", "desconto_ev_gb"),
    "gb_evoluido": ("GB+DY+div/patrimônio (evoluído)",
                    "desconto_gb_dy_divpat"),
    "ols": ("OLS log(EV) [sensibilidade]", "desconto_ev_ols"),
    "rf": ("Random Forest log(EV) [sensibilidade]", "desconto_ev_rf"),
}

# Números equity publicados (painel corrigido, 21/12/2026):
# placar_consolidado_2026-12-18.md e campeao_sem2020_2026-12-21.md.
PUBLICADO = {
    "gb_base_cagr_%": 25.25,
    "gb_base_cagr_sem2020_%": 6.05,
    "gb_base_excesso_bova_pp": 8.37,
    "gb_evoluido_cagr_%": 26.54,
    "gb_evoluido_cagr_sem2020_%": 7.35,
    "gb_evoluido_excesso_bova_pp": 9.66,
    "bova11_cagr_%": 16.88,
    "bova11_cagr_sem2020_%": 10.82,
    "universo_cagr_%": 14.70,
    "universo_cagr_sem2020_%": 2.64,
}


def retorno_carteira(previsoes: pd.DataFrame, coluna: str,
                     n: int) -> tuple[pd.Series, dict, pd.Series]:
    """Réplica de valor_intrinseco_backtest.retorno_carteira.

    Retorno anual top-n equiponderado, líquido de custo de giro;
    devolve também o giro de cada ano (soma |mudança de peso|,
    escala 0-2; no primeiro ano é a compra inicial, giro=1).
    """
    retornos, carteiras, giros = {}, {}, {}
    pesos_anteriores: dict[str, float] = {}
    for ano, grupo in previsoes.groupby("ano"):
        escolhidas = (grupo.dropna(subset=[coluna, "retorno_12m"])
                      .nlargest(n, coluna))
        pesos = {ticker: 1 / len(escolhidas)
                 for ticker in escolhidas["stock"]}
        giro = sum(abs(pesos.get(t, 0) - pesos_anteriores.get(t, 0))
                   for t in set(pesos) | set(pesos_anteriores))
        bruto = escolhidas["retorno_12m"].mean()
        retornos[ano] = (1 + bruto) * (1 - CUSTO * giro) - 1
        carteiras[ano] = list(escolhidas["stock"])
        giros[ano] = giro
        pesos_anteriores = pesos
    return pd.Series(retornos), carteiras, pd.Series(giros)


def metricas(retornos: pd.Series, benchmark: pd.Series) -> dict:
    """Réplica de valor_intrinseco_backtest.metricas (CAGR geométrico)."""
    anos = len(retornos)
    cagr = (1 + retornos).prod() ** (1 / anos) - 1
    curva = (1 + retornos).cumprod()
    drawdown = (curva / curva.cummax() - 1).min()
    excesso = retornos - CAIXA
    excesso_bench = benchmark - CAIXA
    beta = np.cov(excesso, excesso_bench, ddof=1)[0, 1] / np.var(
        excesso_bench, ddof=1)
    alfa = excesso.mean() - beta * excesso_bench.mean()
    return {"cagr": cagr, "vol_anual": retornos.std(ddof=1),
            "drawdown_anual": drawdown, "beta": beta, "alfa": alfa}


def cagr(retornos: pd.Series) -> float:
    """CAGR geométrico de uma série de retornos anuais."""
    return float((1 + retornos).prod() ** (1 / len(retornos)) - 1)


def preparar() -> pd.DataFrame:
    """Previsões corrigidas + desconto de EV por identidade exata."""
    prev = pd.read_csv(PREVISOES)
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    # Conferências de denominador, sinalizadas e não corrigidas:
    erro_ev = ((prev["ev"] - (prev["valor_mercado"]
                              + prev["divida_liquida"]))
               / prev["ev"]).abs().max()
    print(f"linhas {len(prev)} | anos "
          f"{prev['ano'].value_counts().sort_index().to_dict()}")
    print(f"EV real = VM + dívida líquida: erro relativo máx. {erro_ev:.2e}")
    print(f"EV real <= 0: {(prev['ev'] <= 0).sum()} | "
          f"VM <= 0: {(prev['valor_mercado'] <= 0).sum()} | "
          f"dívida líquida < 0 (caixa líquido): "
          f"{(prev['divida_liquida'] < 0).sum()}")
    for nome, (_, coluna) in MODELOS.items():
        equity_est = (1 + prev[coluna]) * prev["valor_mercado"]
        ev_est = equity_est + prev["divida_liquida"]
        # Fórmula de Rafael, sem atalho:
        prev[f"desc_ev_{nome}"] = ev_est / prev["ev"] - 1
        prev[f"desc_eq_{nome}"] = prev[coluna]
        print(f"{nome}: equity estimado <= 0 em "
              f"{(equity_est <= 0).sum()} linhas | "
              f"EV estimado <= 0 em {(ev_est <= 0).sum()} | "
              f"desconto equity [{prev[coluna].min():.2%}, "
              f"{prev[coluna].max():.2%}] | desconto EV "
              f"[{prev[f'desc_ev_{nome}'].min():.2%}, "
              f"{prev[f'desc_ev_{nome}'].max():.2%}]")
    return prev


def avaliar(prev: pd.DataFrame, coluna: str, universo: pd.Series,
            bova: pd.Series) -> dict:
    """Métricas completas de uma régua (modelo x desconto)."""
    retornos, carteiras, giros = retorno_carteira(prev, coluna, TOP_N)
    sem = retornos.loc[2021:]
    m = metricas(retornos, bova)
    return {
        "retornos": retornos, "carteiras": carteiras, "giros": giros,
        "cagr_%": 100 * cagr(retornos),
        "cagr_sem2020_%": 100 * cagr(sem),
        "excesso_bova_pp": 100 * (cagr(retornos) - cagr(bova)),
        "excesso_bova_sem2020_pp": 100 * (cagr(sem)
                                          - cagr(bova.loc[2021:])),
        "excesso_universo_pp": 100 * (cagr(retornos) - cagr(universo)),
        "excesso_universo_sem2020_pp": 100 * (
            cagr(sem) - cagr(universo.loc[2021:])),
        "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"],
        "vol_anual_%": 100 * m["vol_anual"],
        "drawdown_anual_%": 100 * m["drawdown_anual"],
        "giro_medio": giros.mean(),
        "giro_medio_rebalanceamentos": giros.loc[2021:].mean(),
        "spearman_desconto_retorno": stats.spearmanr(
            prev[coluna], prev["retorno_12m"]).statistic,
    }


def validar(resultados: dict, universo: pd.Series,
            bova: pd.Series) -> bool:
    """Porta: reproduz o equity publicado antes de olhar a régua EV."""
    obtido = {
        "gb_base_cagr_%": resultados[("gb_base", "equity")]["cagr_%"],
        "gb_base_cagr_sem2020_%":
            resultados[("gb_base", "equity")]["cagr_sem2020_%"],
        "gb_base_excesso_bova_pp":
            resultados[("gb_base", "equity")]["excesso_bova_pp"],
        "gb_evoluido_cagr_%":
            resultados[("gb_evoluido", "equity")]["cagr_%"],
        "gb_evoluido_cagr_sem2020_%":
            resultados[("gb_evoluido", "equity")]["cagr_sem2020_%"],
        "gb_evoluido_excesso_bova_pp":
            resultados[("gb_evoluido", "equity")]["excesso_bova_pp"],
        "bova11_cagr_%": 100 * cagr(bova),
        "bova11_cagr_sem2020_%": 100 * cagr(bova.loc[2021:]),
        "universo_cagr_%": 100 * cagr(universo),
        "universo_cagr_sem2020_%": 100 * cagr(universo.loc[2021:]),
    }
    print("\nVALIDAÇÃO contra o publicado (tolerância "
          f"{TOLERANCIA_PP} p.p.):")
    ok = True
    for chave, publicado in PUBLICADO.items():
        desvio = obtido[chave] - publicado
        marca = "ok" if abs(desvio) <= TOLERANCIA_PP else "FALHOU"
        ok &= marca == "ok"
        print(f"  {chave:38s} obtido {obtido[chave]:7.2f} | "
              f"publicado {publicado:7.2f} | desvio {desvio:+.3f} {marca}")
    return ok


def main() -> int:
    prev = preparar()
    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    print("\nretornos anuais benchmarks (%):")
    print(pd.DataFrame({"universo": 100 * universo,
                        "bova11": 100 * bova}).round(2).to_string())

    resultados = {}
    for nome in MODELOS:
        for regua in ("equity", "ev"):
            coluna = f"desc_{'eq' if regua == 'equity' else 'ev'}_{nome}"
            resultados[(nome, regua)] = avaliar(prev, coluna,
                                                universo, bova)

    if not validar(resultados, universo, bova):
        print("\nValidação falhou: régua EV NÃO é comparável; "
              "nada gravado.", file=sys.stderr)
        return 1

    linhas = []
    for nome, (rotulo, _) in MODELOS.items():
        for regua in ("equity", "ev"):
            r = resultados[(nome, regua)]
            linhas.append({
                "modelo": rotulo, "regua": regua, "top_n": TOP_N,
                **{k: r[k] for k in (
                    "cagr_%", "cagr_sem2020_%", "excesso_bova_pp",
                    "excesso_bova_sem2020_pp", "excesso_universo_pp",
                    "excesso_universo_sem2020_pp", "beta_bova",
                    "alfa_bova_%", "vol_anual_%", "drawdown_anual_%",
                    "giro_medio", "giro_medio_rebalanceamentos",
                    "spearman_desconto_retorno")},
                "retornos_anuais_%": " | ".join(
                    f"{ano}:{100 * ret:.2f}"
                    for ano, ret in r["retornos"].items()),
                "giros_anuais": " | ".join(
                    f"{ano}:{giro:.3f}"
                    for ano, giro in r["giros"].items()),
                "top10_por_ano": " | ".join(
                    f"{ano}:" + ",".join(r["carteiras"][ano])
                    for ano in sorted(r["carteiras"])),
            })
    tabela = pd.DataFrame(linhas)
    tabela.to_csv(SAIDA, index=False)
    print(f"\ngravado {SAIDA}")
    print(tabela.drop(columns=["retornos_anuais_%", "giros_anuais",
                               "top10_por_ano"])
          .round(2).to_string(index=False))

    # Diferença EV - equity e trocas de composição, ano a ano.
    for nome, (rotulo, _) in MODELOS.items():
        eq, ev = resultados[(nome, "equity")], resultados[(nome, "ev")]
        rho_anos = {ano: stats.spearmanr(
            g[f"desc_eq_{nome}"], g[f"desc_ev_{nome}"]).statistic
            for ano, g in prev.groupby("ano")}
        print(f"\n{rotulo}: EV - equity | CAGR completo "
              f"{ev['cagr_%'] - eq['cagr_%']:+.2f} p.p. | sem 2020 "
              f"{ev['cagr_sem2020_%'] - eq['cagr_sem2020_%']:+.2f} p.p. | "
              f"beta {eq['beta_bova']:.2f} -> {ev['beta_bova']:.2f}")
        total_trocas = 0
        for ano in sorted(eq["carteiras"]):
            entram = [t for t in ev["carteiras"][ano]
                      if t not in eq["carteiras"][ano]]
            saem = [t for t in eq["carteiras"][ano]
                    if t not in ev["carteiras"][ano]]
            total_trocas += len(entram)
            print(f"  {ano}: {len(entram)} troca(s) | entram "
                  f"{','.join(entram) or '-'} | saem "
                  f"{','.join(saem) or '-'} | retorno equity "
                  f"{100 * eq['retornos'][ano]:.2f}% -> EV "
                  f"{100 * ev['retornos'][ano]:.2f}% "
                  f"({100 * (ev['retornos'][ano] - eq['retornos'][ano]):+.2f} p.p.)"
                  f" | Spearman entre réguas {rho_anos[ano]:.3f}")
        print(f"  total de vagas trocadas em 6 carteiras: {total_trocas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
