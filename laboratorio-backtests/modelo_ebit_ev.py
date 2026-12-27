"""Modelo todo em função de EBIT/EV (26/12/2026).

Pedido de Rafael: em vez de eleger variáveis no múltiplo e montar o
modelo em log(EV), fazer o modelo inteiro em EBIT/EV — estimar o
múltiplo justo, derivar o desconto percentual de valor, rankear e
pegar o top 10.

Desenho (declarado antes de rodar):
- Alvo: earnings_yield = EBIT/EV CRU (não residualizado por
  ano/setor), com setor como dummy — comparável ao modelo log(EV)
  vigente, que também usa alvo cru + setor. A residualização da
  eleição servia para selecionar variáveis; num modelo preditivo
  walk-forward ela vazaria a média do ano de teste.
- Features: FEATURES_YIELD (as 13 desenhadas para o múltiplo em
  valor_intrinseco_backtest) + dy + div_bruta_patrimonio, espelhando
  as duas adições do GB evoluído vigente. Hiperparâmetros fixos de
  valor.modelo, sem busca.
- EV estimado = EBIT / (EBIT/EV estimado);
  desconto % = EV estimado/EV real - 1 (mesma definição do paper),
  o que é algebricamente yield_real/yield_estimado - 1.
- Tratamento de bordas: o painel corrigido já só contém EBIT > 0
  (yield real entre 0,25% e 81,8%; nenhum EBIT negativo a tratar).
  Yield estimado <= 1% gera EV implícito explosivo/sem sentido e é
  excluído do ranking (NaN), mesma regra do modelo de múltiplo
  original em gerar_previsoes; o n excluído é reportado por ano.
- Walk-forward cortes de abril 2020-2025, treino só em cortes
  anteriores, top 10 equiponderado, custo de 25 bps sobre o giro,
  CAGR geométrico, excesso vs BOVA11 e universo, completo e sem
  2020, beta/alfa, Spearman desconto x retorno. Retornos e BOVA11
  de valor_intrinseco_previsoes_corrigido.csv (régua vigente).
- Referências na mesma régua: GB evoluído log(EV) vigente
  (31,40%, +14,52 p.p.; 10,54% sem 2020, -0,23 p.p.), PSBe
  convertido para desconto de EV pela identidade
  desconto_EV = desconto_equity * VM/EV, e o múltiplo puro
  (rankear pelo EBIT/EV real, sem modelo).

Relação com o já testado: o modelo de múltiplo existia em
gerar_previsoes (ridge/RF, desconto de equity) e na cadeia corrigida
o desconto_yield_* gravado é só o yield estimado; PSBe é modelo de
valor contábil (preço-sombra), não de múltiplo. Aqui GB/OLS com
desconto %EV é a versão comparável ao paper.

Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python modelo_ebit_ev.py
Saídas: modelo_ebit_ev.csv, modelo_ebit_ev_previsoes.csv.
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

FEATURES = valor.FEATURES_YIELD + ["dy", "div_bruta_patrimonio"]
PISO_YIELD = 0.01  # yield estimado <= 1% -> fora do ranking


def main() -> int:
    base = abl.preparar(carregar_corrigido())
    print(f"Painel corrigido: {len(base)} empresa-ano, "
          f"{base['ano'].min()}-{base['ano'].max()}, "
          f"EBIT<=0: {(base['ebit'] <= 0).sum()}")
    print(f"Features ({len(FEATURES)}): {FEATURES}")

    prev_salvas = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    retornos = prev_salvas[["stock", "ano", "retorno_12m", "retorno_bova11",
                            "desconto_gb_dy_divpat", "desconto_psbe"]]
    partes, excluidos = [], []
    for ano in range(2020, 2026):
        treino = base[base["ano"] < ano]
        teste = base[base["ano"] == ano].copy()
        Xtr, Xte = valor.preparar_X(treino, teste, FEATURES)
        for nome, modelo in [("gb", "gradient_boosting"), ("ols", "ols")]:
            yield_est = valor.ajustar_prever(
                modelo, Xtr, treino["earnings_yield"], Xte)
            teste[f"yield_est_{nome}"] = yield_est
            valido = np.where(yield_est > PISO_YIELD, yield_est, np.nan)
            ev_est = teste["ebit"].to_numpy() / valido
            teste[f"desc_ev_ebitev_{nome}"] = ev_est / teste["ev"].to_numpy() - 1
            excluidos.append({"ano": ano, "modelo": nome,
                              "n_teste": len(teste),
                              "n_excluidos_yield_ate_1pct":
                                  int(np.isnan(valido).sum())})
        partes.append(teste)
    prev = pd.concat(partes, ignore_index=True).merge(
        retornos, on=["stock", "ano"], how="inner")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    prev["desc_ev_gb_evoluido"] = (prev["desconto_gb_dy_divpat"]
                                   * prev["valor_mercado"] / prev["ev"])
    prev["desc_ev_psbe"] = (prev["desconto_psbe"]
                            * prev["valor_mercado"] / prev["ev"])
    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    print(f"\nBenchmarks CAGR: universo {100 * cagr(universo):.2f}% "
          f"(sem 2020 {100 * cagr(universo.loc[2021:]):.2f}%) | "
          f"BOVA11 {100 * cagr(bova):.2f}% "
          f"(sem 2020 {100 * cagr(bova.loc[2021:]):.2f}%)")
    print(pd.DataFrame(excluidos).to_string(index=False))
    for nome in ("gb", "ols"):
        d = prev[f"desc_ev_ebitev_{nome}"]
        print(f"desconto {nome}: mediana {100 * d.median():.1f}%, "
              f"máx {100 * d.max():.1f}%, NaN {d.isna().sum()}")

    linhas = [
        avaliar(prev, "desc_ev_ebitev_gb",
                "GB EBIT/EV (13 var + DY + div/patrimônio)", universo, bova),
        avaliar(prev, "desc_ev_ebitev_ols",
                "OLS EBIT/EV (13 var + DY + div/patrimônio)", universo, bova),
        avaliar(prev, "earnings_yield",
                "Múltiplo puro EBIT/EV (sem modelo)", universo, bova),
        avaliar(prev, "desc_ev_psbe",
                "PSBe (desconto convertido p/ EV)", universo, bova),
        avaliar(prev, "desc_ev_gb_evoluido",
                "GB evoluído vigente log(EV)", universo, bova),
    ]
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "modelo_ebit_ev.csv", index=False)
    prev[["stock", "ano", "earnings_yield", "yield_est_gb", "yield_est_ols",
          "desc_ev_ebitev_gb", "desc_ev_ebitev_ols", "desc_ev_gb_evoluido",
          "retorno_12m"]].to_csv(AQUI / "modelo_ebit_ev_previsoes.csv",
                                 index=False)
    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
