"""DCF com WACC específico por empresa: Kd da despesa financeira,
alíquota efetiva e beta setorial realavancado (Hamada) — 26/12/2026.

Pedido de Rafael: melhorar as variáveis de estrutura da dívida no
cálculo do WACC específico de cada empresa, como nos modelos FCFF/
Grendene dele. No DCF vigente (notebooks-check/dcf_valor_intrinseco.py)
o WACC só varia pela alavancagem: Ke fixo de 15% (Rf 10% + beta 1,0 x
prêmio 5%) e Kd após impostos presumido de 8% para todo mundo.

Melhorias, com premissas declaradas antes de rodar:
- Kd específico: |despesas financeiras| (conta 3.06.02 da DRE
  consolidada, DFP versão 1, mesmo point-in-time do painel) dividida
  pela dívida bruta do balanço. Ressalva: despesa financeira inclui
  variação cambial, juros de arrendamento e outros itens que não são
  custo de dívida; e o denominador é o estoque de fim de ano, não a
  dívida média. Kd bruto limitado a [4%, 30%] ao ano; sem despesa ou
  sem dívida, fallback no presumido atual (8% após impostos a 34% =
  12,12% bruto).
- Benefício fiscal: alíquota efetiva = -imposto (conta 3.08) / LAIR
  (conta 3.07), só com LAIR > 0, limitada a [0%, 40%]; fallback 34%.
  A alíquota efetiva entra no escudo do Kd e no Hamada. O NOPAT
  continua a 34% (alíquota marginal sobre o fluxo futuro, como no
  DCF atual) para não misturar duas mudanças no mesmo teste.
- Ke com beta: beta de mercado de cada papel contra BOVA11, retornos
  diários ajustados dos 504 pregões anteriores ao corte de 15/abril
  (mínimo 250 pares), desalavancado por Hamada com o D/E a mercado da
  própria empresa, mediana do beta desalavancado por setor no ano
  (mínimo 3 empresas, senão mediana geral), realavancado pela
  estrutura da empresa. Beta desalavancado limitado a [0,2; 1,8] e
  beta final a [0,3; 2,5]. Ke = 10% + beta x 5%, mesmos Rf e prêmio
  do DCF atual, para isolar o efeito do beta.
- Pesos a mercado: valor de mercado do equity e dívida bruta
  contábil, como no atual. WACC novo limitado a [6%, 30%] (piso
  acima do crescimento terminal de 4%).

Decomposição (para saber qual peça faz o quê):
- atual: Ke 15%, Kd após impostos 8% (reprodução do vigente);
- so_kd_t: Ke 15%, Kd da empresa após alíquota efetiva;
- so_beta: Ke com beta Hamada, Kd presumido;
- completo: Ke com beta + Kd da empresa.

Teste na mesma régua: walk-forward cortes de abril 2020-2025, top 10
equiponderado por desconto, custo de 25 bps sobre o giro, CAGR
geométrico, excesso vs BOVA11 e universo, completo e sem 2020.
Estratégias: DCF puro nas 4 variantes de WACC; eleitas-60 + log VPL
do DCF (GB e OLS) com VPL atual vs VPL completo; referência GB
evoluído vigente log(EV) (31,40%, +14,52 p.p.; 10,54% sem 2020,
-0,23 p.p.), desconto convertido para EV como no paper.

O que não deu para estimar: custo marginal da dívida (a despesa
financeira é custo médio contábil, contaminado por câmbio); beta
setorial de Damodaran (não há base local; o beta aqui é estimado dos
preços do próprio universo, com ruído de papel ilíquido atenuado pela
mediana setorial); Rf e prêmio por ano (mantidos fixos de propósito).

Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python dcf_wacc_empresa.py
Saídas: dcf_wacc_empresa.csv, dcf_wacc_empresa_previsoes.csv,
dcf_wacc_empresa_componentes.csv.
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
CACHE_CVM = NB / "resultados_magic/cvm_cache"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))

import gb_dy_liquidez as abl  # noqa: E402
import valor_intrinseco_backtest as valor  # noqa: E402
from dcf_valor_intrinseco import adicionar_descontos_dcf, valor_dcf  # noqa: E402
from eleicao_logev import avaliar, cagr  # noqa: E402
from reexecutar_cadeia_corrigida import ajustar_denso, carregar_corrigido  # noqa: E402

valor.ajustar_prever = ajustar_denso

RF, PREMIO = 0.10, 0.05
KD_FALLBACK_BRUTO = 0.08 / (1 - 0.34)   # presumido atual, antes do escudo
CONTAS_DRE = {"rec_fin": "3.06.01", "desp_fin": "3.06.02",
              "lair": "3.07", "imposto": "3.08"}


def extrair_dre(ano_dfp: int) -> pd.DataFrame:
    """Contas financeiras da DRE consolidada, DFP versão 1 (cache local)."""
    caminho = CACHE_CVM / f"dfp_{ano_dfp}.zip"
    with zipfile.ZipFile(caminho) as zf:
        with zf.open(f"dfp_cia_aberta_DRE_con_{ano_dfp}.csv") as f:
            df = pd.read_csv(
                f, sep=";", encoding="latin-1", dtype={"CD_CVM": str},
                usecols=["CD_CVM", "VERSAO", "ORDEM_EXERC", "CD_CONTA",
                         "VL_CONTA", "ESCALA_MOEDA"])
    df = df[(df["VERSAO"] == 1)
            & df["ORDEM_EXERC"].str.contains("LTIMO")
            & ~df["ORDEM_EXERC"].str.contains("PEN")
            & df["CD_CONTA"].isin(CONTAS_DRE.values())].copy()
    escala = np.where(df["ESCALA_MOEDA"].str.upper().str.startswith("MIL"),
                      1_000.0, 1.0)
    df["valor"] = df["VL_CONTA"] * escala
    df["conta"] = df["CD_CONTA"].map({v: k for k, v in CONTAS_DRE.items()})
    largo = df.pivot_table(index="CD_CVM", columns="conta", values="valor",
                           aggfunc="first").reset_index()
    largo["CD_CVM"] = largo["CD_CVM"].astype(int)
    largo["ano_dfp"] = ano_dfp
    return largo


def betas_mercado(painel: pd.DataFrame) -> pd.Series:
    """Beta contra BOVA11, 504 pregões antes do corte de 15/abril."""
    _, ajustado, _ = pd.read_pickle(CACHE_CVM / "precos.pkl")
    retornos = ajustado.pct_change()
    mercado = retornos["BOVA11"]
    betas = {}
    for (ano, stock), _ in painel.groupby(["ano", "stock"]):
        if stock not in retornos.columns:
            continue
        janela = retornos.loc[retornos.index < f"{ano}-04-15"].tail(504)
        par = pd.concat([janela[stock], mercado.loc[janela.index]],
                        axis=1).dropna()
        if len(par) >= 250 and par.iloc[:, 1].var() > 0:
            betas[(ano, stock)] = (par.iloc[:, 0].cov(par.iloc[:, 1])
                                   / par.iloc[:, 1].var())
    return painel.apply(lambda r: betas.get((r["ano"], r["stock"]), np.nan),
                        axis=1)


def componentes_wacc(painel: pd.DataFrame) -> pd.DataFrame:
    """Kd, alíquota efetiva, beta Hamada e as 4 variantes de WACC."""
    dre = pd.concat([extrair_dre(a) for a in range(2015, 2025)],
                    ignore_index=True)
    base = painel.merge(dre, on=["CD_CVM", "ano_dfp"], how="left")

    kd_bruto_cru = np.where(
        (base["divida_bruta"] > 0) & (base["desp_fin"] < 0),
        -base["desp_fin"] / base["divida_bruta"], np.nan)
    base["kd_bruto_cru"] = kd_bruto_cru
    base["kd_bruto"] = pd.Series(kd_bruto_cru, index=base.index).clip(
        0.04, 0.30).fillna(KD_FALLBACK_BRUTO)
    base["kd_fallback"] = pd.isna(kd_bruto_cru)

    t_crua = np.where(base["lair"] > 0,
                      -base["imposto"] / base["lair"], np.nan)
    base["aliquota_efetiva"] = pd.Series(t_crua, index=base.index).clip(
        0.0, 0.40).fillna(0.34)
    base["t_fallback"] = pd.isna(t_crua)

    base["beta_mercado"] = betas_mercado(base)
    de = base["divida_bruta"].clip(lower=0) / base["valor_mercado"]
    base["de_mercado"] = de
    beta_u = base["beta_mercado"] / (1 + (1 - base["aliquota_efetiva"]) * de)
    base["beta_desalavancado"] = beta_u.clip(0.2, 1.8)

    # Mediana setorial do beta desalavancado, ano a ano.
    mediana_geral = base.groupby("ano")["beta_desalavancado"].transform(
        "median")
    grupo = base.groupby(["ano", "setor"])["beta_desalavancado"]
    mediana_setor = grupo.transform("median")
    n_setor = grupo.transform("count")
    base["beta_u_setor"] = np.where(n_setor >= 3, mediana_setor,
                                    mediana_geral)
    base["beta_hamada"] = (base["beta_u_setor"]
                           * (1 + (1 - base["aliquota_efetiva"]) * de)
                           ).clip(0.3, 2.5)

    peso_e = base["valor_mercado"] / (base["valor_mercado"]
                                       + base["divida_bruta"].clip(lower=0))
    base["peso_equity"] = peso_e
    ke_beta = RF + base["beta_hamada"] * PREMIO
    kd_empresa = base["kd_bruto"] * (1 - base["aliquota_efetiva"])
    base["ke_beta"] = ke_beta
    base["kd_apos_impostos_empresa"] = kd_empresa
    base["wacc_atual"] = peso_e * 0.15 + (1 - peso_e) * 0.08
    base["wacc_so_kd_t"] = (peso_e * 0.15
                            + (1 - peso_e) * kd_empresa).clip(0.06, 0.30)
    base["wacc_so_beta"] = (peso_e * ke_beta
                            + (1 - peso_e) * 0.08).clip(0.06, 0.30)
    base["wacc_completo"] = (peso_e * ke_beta
                             + (1 - peso_e) * kd_empresa).clip(0.06, 0.30)
    return base


def desconto_dcf_com_wacc(base: pd.DataFrame, coluna_wacc: str) -> pd.Series:
    """Desconto de equity do DCF com o WACC da coluna indicada."""
    ev = np.array([valor_dcf(e, g, r, w) for e, g, r, w in
                   zip(base["ebit"], base["cresc_lucro_exp"], base["roc"],
                       base[coluna_wacc])])
    equity = ev - base["divida_liquida"].to_numpy()
    return pd.Series(equity / base["valor_mercado"].to_numpy() - 1,
                     index=base.index), ev


def main() -> int:
    base = componentes_wacc(abl.preparar(carregar_corrigido()))
    teste_mask = base["ano"].between(2020, 2025)
    print(f"Painel corrigido: {len(base)} empresa-ano, "
          f"{base['ano'].min()}-{base['ano'].max()}")
    for coluna in ("kd_bruto_cru", "aliquota_efetiva", "beta_mercado",
                   "beta_hamada", "ke_beta", "kd_apos_impostos_empresa",
                   "wacc_atual", "wacc_so_kd_t", "wacc_so_beta",
                   "wacc_completo"):
        s = base.loc[teste_mask, coluna]
        print(f"  {coluna}: n {s.notna().sum()}, mediana {s.median():.3f}, "
              f"p10 {s.quantile(0.10):.3f}, p90 {s.quantile(0.90):.3f}")
    print(f"  Kd fallback: {base.loc[teste_mask, 'kd_fallback'].mean():.0%}"
          f" | alíquota fallback: "
          f"{base.loc[teste_mask, 't_fallback'].mean():.0%}"
          f" | Kd cru fora de [4%,30%]: "
          f"{((base.loc[teste_mask, 'kd_bruto_cru'] < 0.04) | (base.loc[teste_mask, 'kd_bruto_cru'] > 0.30)).mean():.0%}")
    print(base.loc[teste_mask].groupby("setor")["beta_u_setor"].median()
          .sort_values().round(2).to_string())

    variantes = {"atual": "wacc_atual", "so_kd_t": "wacc_so_kd_t",
                 "so_beta": "wacc_so_beta", "completo": "wacc_completo"}
    for nome, coluna in variantes.items():
        desconto, ev = desconto_dcf_com_wacc(base, coluna)
        base[f"desc_dcf_{nome}"] = desconto
        base[f"log_vpl_dcf_{nome}"] = np.where(ev > 0, np.log(np.clip(ev, 1, None)), np.nan)

    # Conferência: desconto atual reproduz o do módulo vigente.
    confere = adicionar_descontos_dcf(base.copy())
    dif = (base["desc_dcf_atual"] - confere["desconto_dcf"]).abs().max()
    print(f"Conferência desconto DCF atual, dif. máxima: {dif:.2e}")

    prev_salvas = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    retornos = prev_salvas[["stock", "ano", "retorno_12m", "retorno_bova11",
                            "desconto_gb_dy_divpat"]]
    eleitas = ["roe", "div_liq_ebit", "log_liquidez", "log_receita"]
    partes = []
    for ano in range(2020, 2026):
        treino = base[base["ano"] < ano]
        teste = base[base["ano"] == ano].copy()
        for nome in ("atual", "completo"):
            features = eleitas + [f"log_vpl_dcf_{nome}"]
            Xtr, Xte = valor.preparar_X(treino, teste, features)
            for modelo in ("gradient_boosting", "ols"):
                log_ev = valor.ajustar_prever(modelo, Xtr, treino["log_ev"], Xte)
                equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
                rotulo = "gb" if modelo == "gradient_boosting" else "ols"
                teste[f"desc_eleitas_dcf_{nome}_{rotulo}"] = (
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
    for nome in variantes:
        d = prev[f"desc_dcf_{nome}"]
        print(f"desconto DCF {nome}: n {d.notna().sum()}, "
              f"mediana {100 * d.median():.1f}%, máx {100 * d.max():.1f}%")

    linhas = []
    for nome in variantes:
        linhas.append(avaliar(prev, f"desc_dcf_{nome}",
                              f"DCF puro WACC {nome}", universo, bova))
    for nome in ("atual", "completo"):
        for rotulo in ("gb", "ols"):
            linhas.append(avaliar(
                prev, f"desc_eleitas_dcf_{nome}_{rotulo}",
                f"Eleitas+DCF {nome} {rotulo.upper()}", universo, bova))
    linhas.append(avaliar(prev, "desc_ev_gb_evoluido",
                          "GB evoluído vigente log(EV)", universo, bova))
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "dcf_wacc_empresa.csv", index=False)

    colunas_prev = (["stock", "ano", "setor", "valor_mercado", "ev"]
                    + [f"desc_dcf_{n}" for n in variantes]
                    + [f"desc_eleitas_dcf_{n}_{r}" for n in ("atual", "completo")
                       for r in ("gb", "ols")]
                    + ["desc_ev_gb_evoluido", "retorno_12m"])
    prev[colunas_prev].to_csv(AQUI / "dcf_wacc_empresa_previsoes.csv",
                              index=False)
    colunas_comp = ["stock", "ano", "setor", "desp_fin", "divida_bruta",
                    "kd_bruto_cru", "kd_bruto", "kd_fallback", "lair",
                    "imposto", "aliquota_efetiva", "t_fallback",
                    "beta_mercado", "beta_desalavancado", "beta_u_setor",
                    "beta_hamada", "ke_beta", "kd_apos_impostos_empresa",
                    "peso_equity", "wacc_atual", "wacc_so_kd_t",
                    "wacc_so_beta", "wacc_completo"]
    base.loc[teste_mask, colunas_comp].to_csv(
        AQUI / "dcf_wacc_empresa_componentes.csv", index=False)

    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
