"""Modelo com variável dependente valor de mercado + corte de outliers
de tamanho (26/12/2026).

Pedido de Rafael: reduzir a análise retirando outliers de tamanho de
valor de mercado e gerar um modelo com variável dependente valor de
mercado (em vez de EV).

Desenho (declarado antes de rodar):
- Alvo: log(valor_mercado) cru, setor como dummy — espelho do modelo
  log(EV) vigente, trocando EV por valor de mercado (equity). O log
  comprime a cauda e o erro em log é erro percentual, unidade do
  desconto.
- Features: FEATURES_EV (15) + dy + div_bruta_patrimonio, exatamente
  o conjunto do GB evoluído vigente, para isolar o efeito da troca de
  alvo e do corte. Hiperparâmetros fixos de valor.modelo, sem busca.
- Desconto % = valor_mercado estimado / valor_mercado real - 1
  (desconto de equity, não de EV — declarar ao comparar com o paper,
  cujo desconto é de EV).
- Corte de outliers de tamanho: percentis do valor de mercado
  DENTRO de cada ano (corte de abril; o valor de mercado do corte é
  observável na data, sem lookahead). Variantes:
  (a) sem corte — isola o efeito do alvo;
  (b) p10-p90 — remove os 10% menores e os 10% maiores de cada ano,
      do treino E do teste (a análise reduzida que Rafael pediu);
  (c) só teto p90 — remove só os 10% maiores.
  O n removido e os limiares em R$ são reportados por ano.
- Walk-forward cortes de abril 2020-2025, treino só em cortes
  anteriores (com o mesmo corte aplicado ano a ano no treino),
  top 10 equiponderado por desconto, custo de 25 bps sobre o giro,
  CAGR geométrico, excesso vs BOVA11 e vs universo, completo e sem
  2020, beta/alfa, Spearman desconto x retorno. Retornos e BOVA11 de
  valor_intrinseco_previsoes_corrigido.csv (régua vigente).
- Benchmark comparável: para as variantes com corte, o excesso vs
  universo usa o universo RECORTADO do mesmo corte (buy & hold
  equiponderado das empresas que sobraram); o universo cheio também é
  reportado. BOVA11 é o mesmo em todas.
- Referência na mesma régua: GB evoluído log(EV) vigente
  (31,40%, +14,52 p.p. vs BOVA11; 10,54% sem 2020, -0,23 p.p.;
  universo cheio 14,70%/2,64%; BOVA11 16,88%/10,78%), reproduzido
  pela identidade desconto_EV = desconto_equity * VM/EV.

Ressalva estrutural: valor de mercado é nível de tamanho, como EV;
sem corte, o desconto tende a ser resíduo de escala. O corte p10-p90
comprime a faixa de tamanho e pode mudar a natureza do resíduo — é
exatamente o que o teste mede. Mas o corte também encolhe o universo
de escolha do top 10 (de ~70 para ~56 por ano), o que por si só muda
o resultado; por isso o benchmark recortado e a variante sem corte.

Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python modelo_valor_mercado.py
Saídas: modelo_valor_mercado.csv, modelo_valor_mercado_cortes.csv,
modelo_valor_mercado_previsoes.csv.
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

import valor_intrinseco_backtest as valor  # noqa: E402
import gb_dy_liquidez as abl  # noqa: E402
from eleicao_logev import avaliar, cagr  # noqa: E402
from reexecutar_cadeia_corrigida import ajustar_denso, carregar_corrigido  # noqa: E402

valor.ajustar_prever = ajustar_denso

FEATURES = valor.FEATURES_EV + ["dy", "div_bruta_patrimonio"]
# (rótulo, percentil inferior, percentil superior); None = sem corte
CORTES = [("sem_corte", None, None),
          ("p10_p90", 0.10, 0.90),
          ("teto_p90", None, 0.90)]


def mascara_corte(base: pd.DataFrame, p_inf: float | None,
                  p_sup: float | None) -> pd.Series:
    """True para quem fica, com percentis de valor_mercado por ano."""
    fica = pd.Series(True, index=base.index)
    for _, grupo in base.groupby("ano"):
        vm = grupo["valor_mercado"]
        if p_inf is not None:
            fica.loc[grupo.index] &= vm >= vm.quantile(p_inf)
        if p_sup is not None:
            fica.loc[grupo.index] &= vm <= vm.quantile(p_sup)
    return fica


def tabela_cortes(base: pd.DataFrame) -> pd.DataFrame:
    """Limiares e n removido por ano, para os cortes com percentil."""
    linhas = []
    for ano, grupo in base.groupby("ano"):
        vm = grupo["valor_mercado"]
        linhas.append({
            "ano": ano, "n": len(grupo),
            "p10_R$mi": vm.quantile(0.10) / 1e6,
            "mediana_R$mi": vm.median() / 1e6,
            "p90_R$mi": vm.quantile(0.90) / 1e6,
            "max_R$mi": vm.max() / 1e6,
            "removidos_p10_p90": int((~mascara_corte(
                grupo.assign(ano=ano), 0.10, 0.90)).sum()),
            "removidos_teto_p90": int((~mascara_corte(
                grupo.assign(ano=ano), None, 0.90)).sum()),
        })
    return pd.DataFrame(linhas)


def main() -> int:
    base = abl.preparar(carregar_corrigido())
    base["log_vm"] = np.log(base["valor_mercado"])
    print(f"Painel corrigido: {len(base)} empresa-ano, "
          f"{base['ano'].min()}-{base['ano'].max()}, "
          f"valor_mercado<=0: {(base['valor_mercado'] <= 0).sum()}")
    print(f"Features ({len(FEATURES)}): {FEATURES}")

    cortes = tabela_cortes(base)
    cortes.to_csv(AQUI / "modelo_valor_mercado_cortes.csv", index=False)
    print("\nCortes de tamanho por ano (valor de mercado):")
    print(cortes.round(1).to_string(index=False))

    mascaras = {rotulo: mascara_corte(base, p_inf, p_sup)
                for rotulo, p_inf, p_sup in CORTES}

    prev_salvas = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    retornos = prev_salvas[["stock", "ano", "retorno_12m", "retorno_bova11",
                            "desconto_gb_dy_divpat"]]
    partes = []
    for ano in range(2020, 2026):
        teste = base[base["ano"] == ano].copy()
        for rotulo, _, _ in CORTES:
            fica = mascaras[rotulo]
            treino = base[(base["ano"] < ano) & fica]
            Xtr, Xte = valor.preparar_X(treino, teste, FEATURES)
            for nome, modelo in [("gb", "gradient_boosting"),
                                 ("ols", "ols")]:
                log_vm = valor.ajustar_prever(
                    modelo, Xtr, treino["log_vm"], Xte)
                desconto = np.exp(log_vm) / teste["valor_mercado"].to_numpy() - 1
                # Fora do corte: fora da análise (NaN, não entra no top 10
                # nem no Spearman da variante).
                desconto = np.where(fica.loc[teste.index], desconto, np.nan)
                teste[f"desc_vm_{rotulo}_{nome}"] = desconto
        partes.append(teste)
    prev = pd.concat(partes, ignore_index=True).merge(
        retornos, on=["stock", "ano"], how="inner")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    prev["desc_ev_gb_evoluido"] = (prev["desconto_gb_dy_divpat"]
                                   * prev["valor_mercado"] / prev["ev"])

    bova = prev.groupby("ano")["retorno_bova11"].first()
    universos = {}
    for rotulo, _, _ in CORTES:
        dentro = prev[f"desc_vm_{rotulo}_gb"].notna()
        universos[rotulo] = (prev[dentro].groupby("ano")["retorno_12m"]
                             .mean())
    print(f"\nBenchmarks CAGR: BOVA11 {100 * cagr(bova):.2f}% "
          f"(sem 2020 {100 * cagr(bova.loc[2021:]):.2f}%)")
    for rotulo, universo in universos.items():
        print(f"  universo {rotulo}: {100 * cagr(universo):.2f}% "
              f"(sem 2020 {100 * cagr(universo.loc[2021:]):.2f}%)")
    for rotulo, _, _ in CORTES:
        d = prev[f"desc_vm_{rotulo}_gb"]
        print(f"desconto GB {rotulo}: n {d.notna().sum()}, "
              f"mediana {100 * d.median():.1f}%, máx {100 * d.max():.1f}%")

    rotulos = {"sem_corte": "sem corte", "p10_p90": "corte p10-p90",
               "teto_p90": "só teto p90"}
    linhas = []
    for rotulo, _, _ in CORTES:
        for nome in ("gb", "ols"):
            linhas.append(avaliar(
                prev, f"desc_vm_{rotulo}_{nome}",
                f"{nome.upper()} log(VM) {rotulos[rotulo]}",
                universos[rotulo], bova))
    linhas.append(avaliar(prev, "desc_ev_gb_evoluido",
                          "GB evoluído vigente log(EV) sem corte",
                          universos["sem_corte"], bova))
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "modelo_valor_mercado.csv", index=False)
    colunas = (["stock", "ano", "valor_mercado"]
               + [f"desc_vm_{r}_{n}" for r, _, _ in CORTES
                  for n in ("gb", "ols")]
               + ["desc_ev_gb_evoluido", "retorno_12m"])
    prev[colunas].to_csv(AQUI / "modelo_valor_mercado_previsoes.csv",
                         index=False)
    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
