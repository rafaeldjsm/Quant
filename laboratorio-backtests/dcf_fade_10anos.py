"""DCF com fade de dez anos (anos 6-15) — 27/12/2026.

Pedido de Rafael a partir de nota sobre fade period: crescimento e
ROIC caindo em linha reta dos anos 6 a 15, reportando a fatia do
valor terminal, na mesma régua top10 com e sem 2020.

Desenho declarado antes de rodar (fonte do desenho: MoatScope,
"How to Model a Fade Period as Returns Normalize", acessado
27/12/2026; exemplo ilustrativo de lá: terminal cai de ~81% para
~46% do valor com fade de g 8%->3% e ROIC 25%->9% nos anos 6-15):

- Explícito anos 1-5: crescimento inicial (cresc_lucro_exp, caps
  vigentes [-5%, +25%] e <= 80% do ROC) e ROC atual (clip [5%,40%])
  CONSTANTES, como no exemplo da fonte. Isto difere do controle
  vigente, que já faz fade do crescimento nos anos 1-5.
- Fade anos 6-15: g em linha reta do inicial até 4% (terminal
  vigente) e ROC em linha reta do atual até o ROIC terminal.
  No ano 15, g = 4% e ROC = ROIC terminal; ano 6 é o primeiro
  passo (1/10 do caminho).
- Terminal ano 16 em diante: Gordon com g = 4% e ROIC terminal.
  Variantes de ROIC terminal: = WACC (conservador, crescimento
  terminal sem criação de valor) e = WACC + 3 p.p. (meio-termo da
  fonte, prêmio modesto).
- WACC atual (Ke 15%, Kd 8% pós-imposto, pesos a mercado) e WACC
  completo específico (dcf_wacc_empresa.py), como na rodada de
  convergência ROC->WACC.
- Controles reproduzidos: DCF vigente sem convergência (fade de g
  anos 1-5, ROC constante, terminal ano 5) e ROC->WACC em 10 anos
  (fade de g anos 1-5, ROC convergindo anos 1-10, terminal ano 10),
  ambos com WACC atual, para isolar o efeito do fade 6-15.
- Fatia do valor terminal = VP do terminal / EV total, por
  empresa-ano (só EV > 0); reportada mediana no universo elegível
  e mediana nas top10 selecionadas de cada variante.

Régua (a mesma das rodadas DCF anteriores): walk-forward cortes de
abril 2020-2025, top10 equiponderado por desconto de equity
(equity intrínseco/valor de mercado - 1), exposição total sem
caixa (caixa 0%; nenhum rendimento de caixa entra), custo de
25 bps sobre o giro, sem IR, CAGR geométrico, excesso vs BOVA11 e
vs universo equiponderado, completo e sem 2020, beta/alfa/vol/
drawdown anual e Spearman. Referência: GB evoluído vigente
log(EV) 31,40% (+14,52 p.p.), 10,54% sem 2020 (-0,23 p.p.).

Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python dcf_fade_10anos.py
Saídas: dcf_fade_10anos.csv, dcf_fade_10anos_previsoes.csv,
dcf_fade_10anos.png e relatório .md gerado à parte.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))

import gb_dy_liquidez as abl  # noqa: E402
from dcf_wacc_empresa import componentes_wacc  # noqa: E402
from eleicao_logev import avaliar, cagr, retorno_carteira  # noqa: E402
from reexecutar_cadeia_corrigida import carregar_corrigido  # noqa: E402

ALIQUOTA = 0.34
G_TERMINAL = 0.04


def _base(ebit: float, crescimento: float, roc: float) -> tuple | None:
    if ebit <= 0 or not np.isfinite(crescimento):
        return None
    roc0 = float(np.clip(roc, 0.05, 0.40)) if np.isfinite(roc) else 0.10
    g_inicial = float(np.clip(crescimento, -0.05, min(0.25, 0.8 * roc0)))
    return ebit * (1 - ALIQUOTA), g_inicial, roc0


def _fechar(nopat: float, ano: int, roc_terminal: float,
            wacc: float, vp_explicito: float) -> tuple[float, float]:
    fcff_terminal = nopat * (1 + G_TERMINAL) * (1 - G_TERMINAL / roc_terminal)
    vp_terminal = (fcff_terminal / (wacc - G_TERMINAL)) / (1 + wacc) ** ano
    return vp_explicito + vp_terminal, vp_terminal


def dcf_controle(ebit, crescimento, roc, wacc):
    """Vigente: fade de g anos 1-5, ROC constante, terminal ano 5."""
    b = _base(ebit, crescimento, roc)
    if b is None or not np.isfinite(wacc):
        return np.nan, np.nan
    nopat, g0, roc0 = b
    vp = 0.0
    for ano in range(1, 6):
        peso = (ano - 1) / 5
        g = g0 * (1 - peso) + G_TERMINAL * peso
        nopat *= (1 + g)
        vp += nopat * (1 - g / roc0) / (1 + wacc) ** ano
    return _fechar(nopat, 5, roc0, wacc, vp)


def dcf_conv10(ebit, crescimento, roc, wacc):
    """Rodada anterior: fade de g 1-5, ROC->WACC anos 1-10."""
    b = _base(ebit, crescimento, roc)
    if b is None or not np.isfinite(wacc):
        return np.nan, np.nan
    nopat, g0, roc0 = b
    vp = 0.0
    for ano in range(1, 11):
        peso = min((ano - 1) / 5, 1.0)
        g = g0 * (1 - peso) + G_TERMINAL * peso
        roc_t = roc0 + (wacc - roc0) * (ano / 10)
        nopat *= (1 + g)
        vp += nopat * (1 - g / roc_t) / (1 + wacc) ** ano
    return _fechar(nopat, 10, wacc, wacc, vp)


def dcf_fade(ebit, crescimento, roc, wacc, premio_roic_terminal=0.0):
    """Fade 6-15: anos 1-5 g e ROC constantes; 6-15 linha reta até
    g=4% e ROC = WACC + prêmio; terminal Gordon no ano 15."""
    b = _base(ebit, crescimento, roc)
    if b is None or not np.isfinite(wacc):
        return np.nan, np.nan
    nopat, g0, roc0 = b
    roc_terminal = wacc + premio_roic_terminal
    vp = 0.0
    for ano in range(1, 16):
        if ano <= 5:
            g, roc_t = g0, roc0
        else:
            peso = (ano - 5) / 10  # ano 6: 1/10 ... ano 15: 10/10
            g = g0 * (1 - peso) + G_TERMINAL * peso
            roc_t = roc0 * (1 - peso) + roc_terminal * peso
        nopat *= (1 + g)
        vp += nopat * (1 - g / roc_t) / (1 + wacc) ** ano
    return _fechar(nopat, 15, roc_terminal, wacc, vp)


def dcf_ablacao(ebit, crescimento, roc, wacc, modo):
    """Ablações (WACC atual) para isolar de onde vem o efeito:
    cliff: g e ROC constantes anos 1-5, terminal ano 5 ROC constante;
    so_g: fade só do crescimento 6-15, ROC constante para sempre;
    so_roc: g constante 1-5 e 4% de 6 em diante, fade só do ROC 6-15."""
    b = _base(ebit, crescimento, roc)
    if b is None or not np.isfinite(wacc):
        return np.nan, np.nan
    nopat, g0, roc0 = b
    vp = 0.0
    ultimo = 5 if modo == "cliff" else 15
    for ano in range(1, ultimo + 1):
        if ano <= 5:
            g, roc_t = g0, roc0
        else:
            peso = (ano - 5) / 10
            g = (g0 * (1 - peso) + G_TERMINAL * peso
                 if modo == "so_g" else G_TERMINAL)
            roc_t = (roc0 if modo == "so_g"
                     else roc0 * (1 - peso) + wacc * peso)
        nopat *= (1 + g)
        vp += nopat * (1 - g / roc_t) / (1 + wacc) ** ano
    roc_terminal = roc0 if modo in ("cliff", "so_g") else wacc
    return _fechar(nopat, ultimo, roc_terminal, wacc, vp)


def main() -> int:
    base = componentes_wacc(abl.preparar(carregar_corrigido()))
    teste_mask = base["ano"].between(2020, 2025)

    variantes = {
        "controle": ("wacc_atual", lambda e, g, r, w: dcf_controle(e, g, r, w),
                     "DCF vigente sem convergência (controle)"),
        "conv10": ("wacc_atual", lambda e, g, r, w: dcf_conv10(e, g, r, w),
                   "DCF ROC→WACC 10a (rodada anterior)"),
        "fade_atual": ("wacc_atual", lambda e, g, r, w: dcf_fade(e, g, r, w, 0.0),
                       "DCF fade 6-15 WACC atual ROICterm=WACC"),
        "fade_atual_p3": ("wacc_atual",
                          lambda e, g, r, w: dcf_fade(e, g, r, w, 0.03),
                          "DCF fade 6-15 WACC atual ROICterm=WACC+3pp"),
        "fade_completo": ("wacc_completo",
                          lambda e, g, r, w: dcf_fade(e, g, r, w, 0.0),
                          "DCF fade 6-15 WACC completo ROICterm=WACC"),
        "fade_completo_p3": ("wacc_completo",
                             lambda e, g, r, w: dcf_fade(e, g, r, w, 0.03),
                             "DCF fade 6-15 WACC completo ROICterm=WACC+3pp"),
        "cliff": ("wacc_atual",
                  lambda e, g, r, w: dcf_ablacao(e, g, r, w, "cliff"),
                  "Ablação cliff: g/ROC constantes 1-5, terminal ano 5"),
        "so_g": ("wacc_atual",
                 lambda e, g, r, w: dcf_ablacao(e, g, r, w, "so_g"),
                 "Ablação fade só g 6-15, ROC constante"),
        "so_roc": ("wacc_atual",
                   lambda e, g, r, w: dcf_ablacao(e, g, r, w, "so_roc"),
                   "Ablação fade só ROC 6-15, g cai a 4% no ano 6"),
    }
    for nome, (coluna, funcao, _) in variantes.items():
        pares = [funcao(e, g, r, w) for e, g, r, w in
                 zip(base["ebit"], base["cresc_lucro_exp"], base["roc"],
                     base[coluna])]
        ev = np.array([p[0] for p in pares], dtype=float)
        vp_term = np.array([p[1] for p in pares], dtype=float)
        equity = ev - base["divida_liquida"].to_numpy()
        base[f"desc_{nome}"] = equity / base["valor_mercado"].to_numpy() - 1
        base[f"fatia_terminal_{nome}"] = np.where(ev > 0, vp_term / ev, np.nan)

    retornos = pd.read_csv(
        NB / "valor_intrinseco_previsoes_corrigido.csv")[
        ["stock", "ano", "retorno_12m", "retorno_bova11",
         "desconto_gb_dy_divpat"]]
    prev = base[teste_mask].merge(retornos, on=["stock", "ano"], how="inner")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    prev["desc_ev_gb_evoluido"] = (prev["desconto_gb_dy_divpat"]
                                   * prev["valor_mercado"] / prev["ev"])
    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    print(f"Benchmarks CAGR: universo {100 * cagr(universo):.2f}% "
          f"(sem 2020 {100 * cagr(universo.loc[2021:]):.2f}%) | "
          f"BOVA11 {100 * cagr(bova):.2f}% "
          f"(sem 2020 {100 * cagr(bova.loc[2021:]):.2f}%) | "
          f"n por ano: {prev.groupby('ano').size().to_dict()}")

    linhas = []
    for nome, (_, _, rotulo) in variantes.items():
        linha = avaliar(prev, f"desc_{nome}", rotulo, universo, bova)
        fatia = prev[f"fatia_terminal_{nome}"]
        # Mediana da fatia nas top10 efetivamente selecionadas.
        fatias_top10 = []
        for ano, grupo in prev.groupby("ano"):
            top = grupo.dropna(subset=[f"desc_{nome}"]).nlargest(10, f"desc_{nome}")
            fatias_top10.extend(top[f"fatia_terminal_{nome}"].dropna())
        linha["fatia_terminal_mediana_universo_%"] = 100 * fatia.median()
        linha["fatia_terminal_p25_%"] = 100 * fatia.quantile(0.25)
        linha["fatia_terminal_p75_%"] = 100 * fatia.quantile(0.75)
        linha["fatia_terminal_mediana_top10_%"] = 100 * float(
            np.median(fatias_top10))
        linha["desconto_mediano_%"] = 100 * prev[f"desc_{nome}"].median()
        ret_carteira, carteiras = retorno_carteira(prev, f"desc_{nome}")
        giros, ant = [], set()
        for ano in sorted(carteiras):
            atual = set(carteiras[ano])
            giros.append(len(atual ^ ant) / 10 if ant else 1.0)
            ant = atual
        linha["giro_medio_anual"] = float(np.mean(giros[1:]))
        linha["sharpe_caixa10_anual"] = float(
            (ret_carteira.mean() - 0.10) / ret_carteira.std(ddof=1))
        linhas.append(linha)
    linha_gb = avaliar(prev, "desc_ev_gb_evoluido",
                       "GB evoluído vigente log(EV)", universo, bova)
    for chave in ("fatia_terminal_mediana_universo_%", "fatia_terminal_p25_%",
                  "fatia_terminal_p75_%", "fatia_terminal_mediana_top10_%",
                  "desconto_mediano_%"):
        linha_gb[chave] = np.nan
    ret_gb, cart_gb = retorno_carteira(prev, "desc_ev_gb_evoluido")
    giros, ant = [], set()
    for ano in sorted(cart_gb):
        atual = set(cart_gb[ano]); giros.append(len(atual ^ ant) / 10 if ant else 1.0); ant = atual
    linha_gb["giro_medio_anual"] = float(np.mean(giros[1:]))
    linha_gb["sharpe_caixa10_anual"] = float((ret_gb.mean() - 0.10) / ret_gb.std(ddof=1))
    for chave in ():
        linha_gb[chave] = np.nan
    linhas.append(linha_gb)
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "dcf_fade_10anos.csv", index=False)

    colunas_prev = (["stock", "ano", "setor", "valor_mercado", "ev", "roc",
                     "cresc_lucro_exp", "wacc_atual", "wacc_completo"]
                    + [f"desc_{n}" for n in variantes]
                    + [f"fatia_terminal_{n}" for n in variantes]
                    + ["desc_ev_gb_evoluido", "retorno_12m"])
    prev[colunas_prev].to_csv(AQUI / "dcf_fade_10anos_previsoes.csv",
                              index=False)

    # Gráfico: curvas base 100 (log) + fatia terminal mediana.
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5),
                                   gridspec_kw={"width_ratios": [1.6, 1]})
    series = {}
    for nome, rotulo in [("controle", "Controle vigente"),
                         ("conv10", "ROC→WACC 10a"),
                         ("fade_atual", "Fade 6-15 atual"),
                         ("fade_atual_p3", "Fade 6-15 atual +3pp"),
                         ("fade_completo", "Fade 6-15 completo")]:
        ret, _ = retorno_carteira(prev, f"desc_{nome}")
        series[rotulo] = ret
    series["GB evoluído vigente"] = retorno_carteira(
        prev, "desc_ev_gb_evoluido")[0]
    series["BOVA11"] = bova
    series["Universo equiponderado"] = universo
    for rotulo, ret in series.items():
        curva = 100 * (1 + ret).cumprod()
        curva = pd.concat([pd.Series({2019: 100.0}), curva])
        estilo = "--" if rotulo in ("BOVA11", "Universo equiponderado") else "-"
        ax1.plot(curva.index, curva.values, estilo, marker="o", ms=3,
                 label=f"{rotulo} (CAGR {100 * cagr(ret):.1f}%)")
    ax1.set_yscale("log")
    ax1.set_title("Top10 desconto DCF, cortes abr/2020-2025, base 100 (log)\n"
                  "Exposição total, sem caixa; custo 25 bps sobre o giro")
    ax1.set_ylabel("Capital (base 100)")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend(fontsize=8)

    rotulos_fatia = ["Controle\n(terminal ano 5)", "ROC→WACC 10a\n(ano 10)",
                     "Fade atual\n(ano 15)", "Fade atual +3pp\n(ano 15)",
                     "Fade completo\n(ano 15)", "Fade completo +3pp\n(ano 15)"]
    medianas = [resultado.loc[i, "fatia_terminal_mediana_universo_%"]
                for i in range(6)]
    medianas_top = [resultado.loc[i, "fatia_terminal_mediana_top10_%"]
                    for i in range(6)]
    x = np.arange(6)
    ax2.bar(x - 0.2, medianas, 0.4, label="Mediana universo elegível")
    ax2.bar(x + 0.2, medianas_top, 0.4, label="Mediana top10 selecionadas")
    for xi, v in zip(x - 0.2, medianas):
        ax2.text(xi, v + 1, f"{v:.0f}%", ha="center", fontsize=8)
    ax2.set_xticks(x, rotulos_fatia, fontsize=8, rotation=20, ha="right")
    ax2.set_ylabel("VP terminal / EV (%)")
    ax2.set_title("Fatia do valor terminal")
    ax2.grid(True, axis="y", alpha=0.3)
    ax2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(AQUI / "dcf_fade_10anos.png", dpi=150)

    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
