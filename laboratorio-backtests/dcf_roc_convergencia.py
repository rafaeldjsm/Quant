"""DCF FCFF com ROC convergindo para o WACC — 26/12/2026.

Pedido de Rafael: convergência de retorno sobre capital (efeito de
escala) no FCFF, usando a estimativa de crescimento por regressão
exponencial do lucro (cresc_lucro_exp) já existente.

Base vigente (notebooks-check/dcf_valor_intrinseco.py): NOPAT =
EBIT*(1-34%); crescimento inicial = cresc_lucro_exp limitado a
[-5%, +25%] e a no máximo 80% do ROC; fade linear do crescimento
até o terminal de 4% em 5 anos; FCFF = NOPAT*(1 - g/ROC), ROC
limitado a [5%, 40%] e CONSTANTE na projeção e na perpetuidade;
valor terminal de Gordon no ano 5. O problema: ROC de 40% para
sempre superestima quem tem vantagem temporária, e ROC abaixo do
WACC destrói valor para sempre.

Variantes declaradas antes de rodar:
- ROC convergindo linearmente do valor atual (clip [5%,40%]) para o
  WACC da empresa ao longo da projeção: em 5 anos (projeção padrão,
  terminal no ano 5 já com ROC = WACC) e em 10 anos (projeção
  estendida para 10 anos; o fade de crescimento continua em 5 anos
  até 4% e fica em 4% dos anos 6 a 10; terminal no ano 10 com
  ROC = WACC).
- Cada convergência com WACC atual (Ke 15%, Kd 8%) e com WACC
  completo específico (Kd da despesa financeira + alíquota efetiva
  + beta Hamada, de dcf_wacc_empresa.py).
- Controles sem convergência reproduzidos nos dois WACCs.
- FCFF do ano t usa o ROC do ano t: FCFF = NOPAT_t*(1 - g_t/ROC_t).
  No terminal, ROC = WACC implica FCFF = NOPAT*(1 - g/WACC) e o
  valor terminal de Gordon vira NOPAT_{N+1}/WACC (crescimento sem
  criação de valor, como manda a teoria).

Teste na mesma régua: walk-forward cortes de abril 2020-2025,
top 10 equiponderado por desconto de equity, custo de 25 bps sobre
o giro, CAGR geométrico, excesso vs BOVA11 e universo, completo e
sem 2020, beta e Spearman. DCF puro nas 6 variantes; eleitas-60 +
log VPL do DCF (GB) com VPL atual sem convergência vs VPL completo
com convergência em 5 anos; referência GB evoluído vigente log(EV)
31,40% (+14,52 p.p.), 10,54% sem 2020 (-0,23 p.p.); DCF puro atual
19,35% / 7,44% sem 2020.

Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python dcf_roc_convergencia.py
Saídas: dcf_roc_convergencia.csv, dcf_roc_convergencia_previsoes.csv.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))

import gb_dy_liquidez as abl  # noqa: E402
import valor_intrinseco_backtest as valor  # noqa: E402
from dcf_valor_intrinseco import valor_dcf  # noqa: E402
from dcf_wacc_empresa import componentes_wacc  # noqa: E402
from eleicao_logev import avaliar, cagr  # noqa: E402
from reexecutar_cadeia_corrigida import ajustar_denso, carregar_corrigido  # noqa: E402

valor.ajustar_prever = ajustar_denso

ALIQUOTA = 0.34
G_TERMINAL = 0.04
ANOS_FADE_G = 5


def valor_dcf_roc_converge(ebit: float, crescimento: float, roc: float,
                           wacc: float, anos: int) -> float:
    """EV pelo FCFF com ROC convergindo linearmente para o WACC.

    Crescimento: fade linear em 5 anos até 4% (depois constante),
    caps vigentes. ROC_t interpola do ROC atual (clip [5%,40%]) no
    ano 0 até o WACC no ano `anos`; terminal de Gordon no ano
    `anos` com ROC = WACC.
    """
    if ebit <= 0 or not np.isfinite(crescimento) or not np.isfinite(wacc):
        return np.nan
    roc0 = float(np.clip(roc, 0.05, 0.40)) if np.isfinite(roc) else 0.10
    g_inicial = float(np.clip(crescimento, -0.05, min(0.25, 0.8 * roc0)))
    nopat = ebit * (1 - ALIQUOTA)
    valor_presente = 0.0
    for ano in range(1, anos + 1):
        peso_g = min((ano - 1) / ANOS_FADE_G, 1.0)
        g = g_inicial * (1 - peso_g) + G_TERMINAL * peso_g
        roc_t = roc0 + (wacc - roc0) * (ano / anos)
        nopat *= (1 + g)
        fcff = nopat * (1 - g / roc_t)
        valor_presente += fcff / (1 + wacc) ** ano
    # Terminal: ROC = WACC, crescimento 4%.
    fcff_terminal = nopat * (1 + G_TERMINAL) * (1 - G_TERMINAL / wacc)
    valor_terminal = fcff_terminal / (wacc - G_TERMINAL)
    valor_presente += valor_terminal / (1 + wacc) ** anos
    return valor_presente


def desconto(base: pd.DataFrame, coluna_wacc: str,
             anos_convergencia: int | None) -> tuple[pd.Series, np.ndarray]:
    """Desconto de equity e EV; anos None = controle sem convergência."""
    if anos_convergencia is None:
        ev = np.array([valor_dcf(e, g, r, w) for e, g, r, w in
                       zip(base["ebit"], base["cresc_lucro_exp"],
                           base["roc"], base[coluna_wacc])])
    else:
        ev = np.array([valor_dcf_roc_converge(e, g, r, w, anos_convergencia)
                       for e, g, r, w in
                       zip(base["ebit"], base["cresc_lucro_exp"],
                           base["roc"], base[coluna_wacc])])
    equity = ev - base["divida_liquida"].to_numpy()
    return (pd.Series(equity / base["valor_mercado"].to_numpy() - 1,
                      index=base.index), ev)


def main() -> int:
    base = componentes_wacc(abl.preparar(carregar_corrigido()))
    teste_mask = base["ano"].between(2020, 2025)
    print(f"Painel corrigido: {len(base)} empresa-ano, "
          f"{base['ano'].min()}-{base['ano'].max()}")
    roc_clip = base.loc[teste_mask, "roc"].clip(0.05, 0.40)
    print(f"ROC clip: mediana {roc_clip.median():.1%}, "
          f"acima do WACC completo em "
          f"{(roc_clip > base.loc[teste_mask, 'wacc_completo']).mean():.0%} "
          f"dos casos; WACC completo mediano "
          f"{base.loc[teste_mask, 'wacc_completo'].median():.1%}, "
          f"atual mediano {base.loc[teste_mask, 'wacc_atual'].median():.1%}")

    variantes = {
        "atual_sem": ("wacc_atual", None, "DCF puro WACC atual sem convergência (controle)"),
        "atual_conv5": ("wacc_atual", 5, "DCF puro WACC atual ROC→WACC 5a"),
        "atual_conv10": ("wacc_atual", 10, "DCF puro WACC atual ROC→WACC 10a"),
        "completo_sem": ("wacc_completo", None, "DCF puro WACC completo sem convergência"),
        "completo_conv5": ("wacc_completo", 5, "DCF puro WACC completo ROC→WACC 5a"),
        "completo_conv10": ("wacc_completo", 10, "DCF puro WACC completo ROC→WACC 10a"),
    }
    for nome, (coluna, anos, _) in variantes.items():
        desc, ev = desconto(base, coluna, anos)
        base[f"desc_dcf_{nome}"] = desc
        base[f"log_vpl_dcf_{nome}"] = np.where(
            ev > 0, np.log(np.clip(ev, 1, None)), np.nan)
        d = desc[teste_mask]
        print(f"desconto {nome}: n {d.notna().sum()}, "
              f"mediana {100 * d.median():.1f}%, máx {100 * d.max():.1f}%")

    retornos = pd.read_csv(
        NB / "valor_intrinseco_previsoes_corrigido.csv")[
        ["stock", "ano", "retorno_12m", "retorno_bova11",
         "desconto_gb_dy_divpat"]]
    eleitas = ["roe", "div_liq_ebit", "log_liquidez", "log_receita"]
    partes = []
    for ano in range(2020, 2026):
        treino = base[base["ano"] < ano]
        teste = base[base["ano"] == ano].copy()
        for nome in ("atual_sem", "completo_conv5"):
            features = eleitas + [f"log_vpl_dcf_{nome}"]
            Xtr, Xte = valor.preparar_X(treino, teste, features)
            log_ev = valor.ajustar_prever(
                "gradient_boosting", Xtr, treino["log_ev"], Xte)
            equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
            teste[f"desc_eleitas_dcf_{nome}_gb"] = (
                equity / teste["valor_mercado"].to_numpy() - 1)
        partes.append(teste)
    prev = pd.concat(partes, ignore_index=True).merge(
        retornos, on=["stock", "ano"], how="inner")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    prev["desc_ev_gb_evoluido"] = (prev["desconto_gb_dy_divpat"]
                                   * prev["valor_mercado"] / prev["ev"])

    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    print(f"\nBenchmarks CAGR: universo {100 * cagr(universo):.2f}% "
          f"(sem 2020 {100 * cagr(universo.loc[2021:]):.2f}%) | "
          f"BOVA11 {100 * cagr(bova):.2f}% "
          f"(sem 2020 {100 * cagr(bova.loc[2021:]):.2f}%)")

    linhas = [avaliar(prev, f"desc_dcf_{nome}", rotulo, universo, bova)
              for nome, (_, _, rotulo) in variantes.items()]
    linhas.append(avaliar(prev, "desc_eleitas_dcf_atual_sem_gb",
                          "Eleitas+DCF atual sem conv. GB", universo, bova))
    linhas.append(avaliar(prev, "desc_eleitas_dcf_completo_conv5_gb",
                          "Eleitas+DCF completo conv5 GB", universo, bova))
    linhas.append(avaliar(prev, "desc_ev_gb_evoluido",
                          "GB evoluído vigente log(EV)", universo, bova))
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "dcf_roc_convergencia.csv", index=False)

    colunas_prev = (["stock", "ano", "setor", "valor_mercado", "ev", "roc",
                     "wacc_atual", "wacc_completo"]
                    + [f"desc_dcf_{n}" for n in variantes]
                    + ["desc_eleitas_dcf_atual_sem_gb",
                       "desc_eleitas_dcf_completo_conv5_gb",
                       "desc_ev_gb_evoluido", "retorno_12m"])
    prev[colunas_prev].to_csv(
        AQUI / "dcf_roc_convergencia_previsoes.csv", index=False)

    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
