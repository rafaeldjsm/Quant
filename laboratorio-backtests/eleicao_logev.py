"""Eleição de variáveis sobre log(EV) e teste do modelo gerado (26/12/2026).

Pedido de Rafael: a eleição original (12 métodos votando,
eleicao_multiplo_cvm.py / eleicao_janelas_fator.py) previa EBIT/EV
residualizado por ano/setor; eleitas >60%: ROE, dívida líquida/EBIT,
log liquidez, log receita. O modelo de valor vigente (GB evoluído,
desconto % EV) prevê log(EV) com variáveis reaproveitadas + DY +
dívida bruta/patrimônio. Pergunta: eleger direto sobre log(EV) muda
as variáveis e o resultado?

Desenho:
1. Base: painel corrigido pós-auditoria preço x ações
   (notebooks-check/painel_valor_intrinseco_corrigido.csv, cortes
   2016-2025), NÃO o painel_cvm_eleicao.csv pré-auditoria (2019-2026).
   Por isso as janelas móveis de 4 anos vão até 2022-2025 (não há
   corte 2026 no painel corrigido) e EBIT/EV é reeleito na mesma
   base/janelas para a comparação ser justa; os votos originais
   pré-auditoria entram só como referência.
2. Mesmas 13 candidatas da eleição original (9 + 4 crescimentos
   exponenciais), winsorização 1/99 no painel, média do ano removida
   e eleger() residualizando por setor, k=5, 12 métodos.
   Alvos: log_ev e earnings_yield (EBIT/EV, com o corte <=100% do
   original). Eleição no painel todo (2016-2025) e nas janelas.
3. Modelo gerado: eleitas >60% dos votos (consenso > 0,6, ou seja
   >=8/12) na eleição log(EV) do painel todo, GB e OLS com os
   hiperparâmetros fixos de valor_intrinseco_backtest.modelo, setor
   como dummy forçada (como no modelo vigente). Walk-forward cortes
   de abril 2020-2025, treino só em cortes anteriores, top 10 por
   desconto % EV = EV estimado/EV real - 1, equiponderado, custo de
   25 bps sobre o giro, CAGR geométrico, excesso vs BOVA11 e
   universo, completo e sem 2020. Retornos de 12 meses e do BOVA11
   vêm de valor_intrinseco_previsoes_corrigido.csv (mesma série da
   régua vigente; sem baixar preço de novo).
4. Validação: reproduz o GB evoluído vigente (31,40% completo,
   +14,52 p.p. vs BOVA11; 10,54% sem 2020, -0,23 p.p.; BOVA11
   16,88%/10,78%) a partir do desconto de equity gravado, pela
   identidade desconto_EV = desconto_equity * VM/EV.

Ressalva estrutural declarada antes de rodar: log(EV) é nível de
tamanho, não preço relativo. Variável de escala (log receita,
log liquidez) explica nível quase por tautologia — empresa grande
tem EV grande. A eleição sobre log(EV) tende a eleger tamanho, e o
desconto vira resíduo de tamanho. É exatamente o que o teste mede.

Saídas: eleicao_logev_votos.csv (janelas x alvo), eleicao_logev_painel_todo.csv,
eleicao_logev_modelo.csv (métricas), eleicao_logev_top10.csv.
Pesquisa, sem dinheiro real; não altera paper/ADVFN/painel.
Uso: ~/workspace/.venv-ml/bin/python eleicao_logev.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))

import valor_intrinseco_backtest as valor  # noqa: E402
from exemplo_valor_acao import eleger, residualizar_por_setor  # noqa: E402
from selecao_variaveis import sistema_de_votos  # noqa: E402
from reexecutar_cadeia_corrigida import ajustar_denso, carregar_corrigido  # noqa: E402

valor.ajustar_prever = ajustar_denso

CANDIDATAS = ["roc", "roe", "mrg_ebit", "mrg_liq", "div_liq_ebit",
              "cresc_receita", "log_receita", "log_liquidez",
              "patrimonio_ativo_circ", "cresc_receita_exp",
              "cresc_receita_exp_pen", "cresc_lucro_exp",
              "cresc_lucro_exp_pen"]
ALVOS = {"log_ev": "log(EV)", "earnings_yield": "EBIT/EV"}
JANELAS = [(2019, 2022), (2020, 2023), (2021, 2024), (2022, 2025)]
CUSTO = 0.0025


def painel_eleicao() -> pd.DataFrame:
    """Painel corrigido winsorizado como na eleição original."""
    painel = carregar_corrigido()
    painel = painel[painel["earnings_yield"] <= 1.0].copy()
    for coluna in list(ALVOS) + CANDIDATAS:
        painel[coluna] = painel[coluna].clip(
            lower=painel[coluna].quantile(0.01),
            upper=painel[coluna].quantile(0.99))
    return painel.dropna(subset=list(ALVOS) + CANDIDATAS)


def residualizar_ano(painel: pd.DataFrame) -> pd.DataFrame:
    """Remove a média do ano de alvos e candidatas (régua original)."""
    saida = painel.copy()
    for coluna in list(ALVOS) + CANDIDATAS:
        saida[coluna] = (painel[coluna]
                         - painel.groupby("ano")[coluna].transform("mean"))
    return saida


def eleicoes(painel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Votos por janela x alvo e eleição do painel todo."""
    painel_ano = residualizar_ano(painel)
    linhas, todo = [], {}
    for alvo in ALVOS:
        tabela = eleger(painel_ano, alvo, CANDIDATAS, k=5)
        tabela.insert(0, "alvo", ALVOS[alvo])
        todo[alvo] = tabela
        print(f"\nPainel todo 2016-2025 ({len(painel_ano)} empresa-ano) "
              f"alvo {ALVOS[alvo]}:")
        print(tabela[["votos", "consenso", "estabilidade"]]
              .round(2).to_string())
        for inicio, fim in JANELAS:
            janela = painel_ano[painel_ano["ano"].between(inicio, fim)]
            # Votos puros nas janelas (sem estabilidade bootstrap,
            # que é leitura do painel todo; mesma residualização
            # por setor que eleger() faz).
            dados = residualizar_por_setor(janela, [alvo] + CANDIDATAS)
            votos = sistema_de_votos(dados, CANDIDATAS, alvo, k=5)["votos"]
            for variavel in CANDIDATAS:
                linhas.append({"alvo": ALVOS[alvo],
                               "janela": f"{inicio}-{fim}",
                               "variavel": variavel,
                               "votos": int(votos[variavel]),
                               "n_empresa_ano": len(janela)})
            print(f"{ALVOS[alvo]} {inicio}-{fim}: "
                  + ", ".join(f"{v}={int(votos[v])}"
                              for v in votos.nlargest(5).index))
    return pd.DataFrame(linhas), pd.concat(todo.values())


def cagr(retornos: pd.Series) -> float:
    return float((1 + retornos).prod() ** (1 / len(retornos)) - 1)


def retorno_carteira(prev: pd.DataFrame, coluna: str,
                     n: int = 10) -> tuple[pd.Series, dict]:
    """Top-n equiponderado líquido de custo de giro (régua vigente)."""
    retornos, carteiras, pesos_ant = {}, {}, {}
    for ano, grupo in prev.groupby("ano"):
        escolhidas = grupo.dropna(subset=[coluna, "retorno_12m"]).nlargest(n, coluna)
        pesos = {t: 1 / len(escolhidas) for t in escolhidas["stock"]}
        giro = sum(abs(pesos.get(t, 0) - pesos_ant.get(t, 0))
                   for t in set(pesos) | set(pesos_ant))
        bruto = escolhidas["retorno_12m"].mean()
        retornos[ano] = (1 + bruto) * (1 - CUSTO * giro) - 1
        carteiras[ano] = list(escolhidas["stock"])
        pesos_ant = pesos
    return pd.Series(retornos), carteiras


def avaliar(prev: pd.DataFrame, coluna: str, rotulo: str,
            universo: pd.Series, bova: pd.Series) -> dict:
    retornos, carteiras = retorno_carteira(prev, coluna)
    sem = retornos.loc[2021:]
    m = valor.metricas(retornos, bova)
    return {
        "modelo": rotulo,
        "cagr_%": 100 * cagr(retornos),
        "cagr_sem2020_%": 100 * cagr(sem),
        "excesso_bova_pp": 100 * (cagr(retornos) - cagr(bova)),
        "excesso_bova_sem2020_pp": 100 * (cagr(sem) - cagr(bova.loc[2021:])),
        "excesso_universo_pp": 100 * (cagr(retornos) - cagr(universo)),
        "excesso_universo_sem2020_pp": 100 * (cagr(sem) - cagr(universo.loc[2021:])),
        "beta_bova": m["beta"], "alfa_bova_%": 100 * m["alfa"],
        "vol_anual_%": 100 * m["vol_anual"],
        "drawdown_anual_%": 100 * m["drawdown_anual"],
        "spearman_desconto_retorno": stats.spearmanr(
            prev[coluna], prev["retorno_12m"], nan_policy="omit").statistic,
        "retornos_anuais_%": " | ".join(
            f"{ano}:{100 * r:.2f}" for ano, r in retornos.items()),
        "top10_por_ano": " | ".join(
            f"{ano}:" + ",".join(carteiras[ano]) for ano in sorted(carteiras)),
    }


def main() -> int:
    painel = painel_eleicao()
    print(f"Painel eleição: {len(painel)} empresa-ano, "
          f"{painel['CD_CVM'].nunique()} empresas, "
          f"anos {painel['ano'].min()}-{painel['ano'].max()}")
    votos, todo = eleicoes(painel)
    votos.to_csv(AQUI / "eleicao_logev_votos.csv", index=False)
    todo.to_csv(AQUI / "eleicao_logev_painel_todo.csv")

    eleitas = list(todo[todo["alvo"] == "log(EV)"]
                   .query("consenso > 0.6").index)
    print(f"\nEleitas >60% sobre log(EV): {eleitas}")
    eleitas_yield = list(todo[todo["alvo"] == "EBIT/EV"]
                         .query("consenso > 0.6").index)
    print(f"Eleitas >60% sobre EBIT/EV (mesma base): {eleitas_yield}")

    # Modelo gerado: walk-forward sobre o painel corrigido completo
    # (sem winsorização da eleição; preparar_X winsoriza pelo treino,
    # como no modelo vigente). Retornos vêm das previsões salvas.
    base = carregar_corrigido()
    prev_salvas = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    retornos = prev_salvas[["stock", "ano", "retorno_12m", "retorno_bova11",
                            "desconto_gb_dy_divpat"]]
    partes = []
    for ano in range(2020, 2026):
        treino = base[base["ano"] < ano]
        teste = base[base["ano"] == ano].copy()
        for nome, modelo in [("gb", "gradient_boosting"), ("ols", "ols")]:
            Xtr, Xte = valor.preparar_X(treino, teste, eleitas)
            log_ev = valor.ajustar_prever(modelo, Xtr, treino["log_ev"], Xte)
            teste[f"desc_ev_eleitas_logev_{nome}"] = (
                np.exp(log_ev) / teste["ev"].to_numpy() - 1)
        # Sensibilidade: eleitas do EBIT/EV na mesma base, GB.
        Xtr, Xte = valor.preparar_X(treino, teste, eleitas_yield)
        log_ev = valor.ajustar_prever("gradient_boosting", Xtr,
                                      treino["log_ev"], Xte)
        teste["desc_ev_eleitas_yield_gb"] = (
            np.exp(log_ev) / teste["ev"].to_numpy() - 1)
        partes.append(teste)
    prev = pd.concat(partes, ignore_index=True).merge(
        retornos, on=["stock", "ano"], how="inner")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"])
    # GB evoluído vigente por identidade exata a partir do equity.
    prev["desc_ev_gb_evoluido"] = (prev["desconto_gb_dy_divpat"]
                                   * prev["valor_mercado"] / prev["ev"])
    universo = prev.groupby("ano")["retorno_12m"].mean()
    bova = prev.groupby("ano")["retorno_bova11"].first()
    print(f"\nBenchmarks CAGR: universo {100 * cagr(universo):.2f}% "
          f"(sem 2020 {100 * cagr(universo.loc[2021:]):.2f}%) | "
          f"BOVA11 {100 * cagr(bova):.2f}% "
          f"(sem 2020 {100 * cagr(bova.loc[2021:]):.2f}%)")

    linhas = [
        avaliar(prev, "desc_ev_eleitas_logev_gb",
                f"GB eleitas log(EV) {eleitas}", universo, bova),
        avaliar(prev, "desc_ev_eleitas_logev_ols",
                f"OLS eleitas log(EV) {eleitas}", universo, bova),
        avaliar(prev, "desc_ev_eleitas_yield_gb",
                f"GB eleitas EBIT/EV mesma base {eleitas_yield}",
                universo, bova),
        avaliar(prev, "desc_ev_gb_evoluido",
                "GB evoluído vigente (15 var + DY + div/patrimônio)",
                universo, bova),
    ]
    resultado = pd.DataFrame(linhas)
    resultado.to_csv(AQUI / "eleicao_logev_modelo.csv", index=False)
    print(resultado.drop(columns=["retornos_anuais_%", "top10_por_ano"])
          .round(2).to_string(index=False))
    for linha in linhas:
        print(f"\n{linha['modelo']}\n  retornos: {linha['retornos_anuais_%']}"
              f"\n  top10: {linha['top10_por_ano']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
