"""Votação da soma de votos no corte de abril de 2026 (25/12/2026).

Fecha a lacuna declarada em 24/12/2026: a soma de votos dos 11
métodos fundamentalistas só existia para os cortes de abril de
2020 a 2025, porque quatro votantes não tinham seleção calculada
para 2026. Aqui eles são gerados a partir do painel
fundamentalista atual (``corte_2026_corrigido.csv``, 70 empresas,
DFP 2025), com as mesmas definições das rodadas anteriores, e
somados aos demais sete votantes:

- DCF puro: ``adicionar_descontos_dcf`` (crescimento exponencial
  do lucro sem penalização, fade até 4%, WACC por alavancagem),
  a mesma função que gerou ``desconto_dcf`` em 2020-2025.
- PSBe: fórmula com k=7,65 e RNO aproximado, como em
  ``reexecutar_cadeia_corrigida.previsoes``.
- Eleitas-60 + DCF OLS: OLS de log(EV) sobre roe, div_liq_ebit,
  log_liquidez, log_receita e log_vpl_dcf (+ setor), treinado
  walk-forward só nos cortes anteriores a 2026 (2016-2025 do
  painel corrigido, 403 empresa-ano), hiperparâmetros intactos.
- Checklist de qualidade: os 12 quesitos de
  ``qualidade_statusinvest_corrigido.py``, com o histórico de
  lucro/receita dos cortes anteriores a 2026 (últimos 5).
- GB desconto % de EV e DY: reutilizados de
  ``selecao_2026_corrigido.csv`` (GB evoluído DY +
  dívida/patrimônio treinado antes de 2026; desconto % de EV
  por identidade exata). É o seletor vigente da paper.
- Bazin, Magic Formula, ranking cadu 4, soma de ranks 16,
  earnings yield e menor EV/EBIT: regras fixas sobre o corte,
  via ``scores_metodos``/``agregar`` de
  ``soma_votos_metodos_fundamentalistas.py``, sem alteração.

Validação antes de votar: os quatro votantes novos são
recalculados para o corte de 2025 e conferidos contra os
valores gravados (``valor_intrinseco_previsoes_corrigido.csv`` e
``qualidade_statusinvest_corrigido_votos.csv``); a rodada só
prossegue com diferença máxima nula (tolerância 1e-9).

Agregação principal (leitura literal da proposta): aparições no
top10 de cada método, desempate pela soma das posições; soma de
posições (Borda) como sensibilidade. Duplicação algébrica
declarada, como em 24/12: earnings yield e menor EV/EBIT são o
mesmo ranking invertido, e a soma de ranks 16 já contém os
indicadores baratos que votam via Magic, cadu, Bazin e os dois
puros. O bloco "barato" pesa mais que um voto por método.

Limites: é composição vigente, retorno de 2026 ainda
desconhecido, não é backtest nem prova de desempenho. Nove
empresas do corte não têm histórico no painel corrigido e
perdem por construção os três quesitos de histórico do
checklist; uma empresa sem DY é inelegível no Bazin e recebe a
pior posição onde o DY entra. Universo da lista atual, viés de
sobrevivência. Sem dinheiro real; nenhuma troca executada no
paper nem na ADVFN.

Saídas: ``soma_votos_corte2026.csv`` (70 empresas, aparições,
soma de posições, métodos em que entrou no top10 e os scores),
``soma_votos_corte2026_top10_por_metodo.csv`` e o acréscimo do
corte 2026 aos CSVs históricos da soma de votos (votos e
top10 por método), se ainda não estiver lá.
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))

import psbe_valor_intrinseco as psbe  # noqa: E402
import valor_intrinseco_backtest as valor  # noqa: E402
from dcf_valor_intrinseco import adicionar_descontos_dcf  # noqa: E402
import reexecutar_cadeia_corrigida as cadeia  # noqa: E402
from soma_votos_metodos_fundamentalistas import (  # noqa: E402
    agregar, derivar, scores_metodos)

# cadeia importa o pipeline denso de eleitas (ajustar_prever).
FEATURES_ELEITAS = ["roe", "div_liq_ebit", "log_liquidez",
                    "log_receita", "log_vpl_dcf"]


def preparar(df: pd.DataFrame) -> pd.DataFrame:
    """Colunas derivadas e descontos DCF/PSBe, como na cadeia."""
    df = df.copy()
    df["divida_liquida"] = df["divida_bruta"] - df["caixa_total"]
    df["log_ev"] = np.log(df["ev"].clip(lower=1))
    df["log_liquidez"] = np.log(df["liquidez"].clip(lower=1))
    for coluna in ("patrimonio", "ativo_circ", "imobilizado"):
        df[f"log_{coluna}"] = np.where(
            df[coluna] > 0, np.log(df[coluna].clip(lower=1)), np.nan)
    df = adicionar_descontos_dcf(df)
    ev_dcf = (1 + df["desconto_dcf"]) * df["valor_mercado"] \
        + df["divida_liquida"]
    df["log_vpl_dcf"] = np.where(ev_dcf > 0,
                                 np.log(ev_dcf.clip(lower=1)), np.nan)
    rno = df["lucro"] / (1 - psbe.ETR) - df["ebit"]
    base = np.array([psbe.valor_psbe(pl, rl, ll, r, 7.65)
                     for pl, rl, ll, r in zip(
                         df["patrimonio"], df["receita"],
                         df["lucro"], rno)])
    df["desconto_psbe"] = base / df["valor_mercado"] - 1
    return df


def eleitas_ols(treino: pd.DataFrame,
                teste: pd.DataFrame) -> np.ndarray:
    """Desconto eleitas-60+DCF OLS, treino só em cortes anteriores."""
    Xtr, Xte = valor.preparar_X(treino, teste, FEATURES_ELEITAS)
    log_ev = valor.ajustar_prever("ols", Xtr, treino["log_ev"], Xte)
    equity = np.exp(log_ev) - teste["divida_liquida"].to_numpy()
    return equity / teste["valor_mercado"].to_numpy() - 1


def checklist(corte: pd.DataFrame,
              historico: pd.DataFrame) -> pd.DataFrame:
    """Os 12 quesitos do checklist, histórico anterior ao corte."""
    linhas = []
    for _, r in corte.iterrows():
        h = historico[(historico["stock"] == r["stock"])
                      & (historico["ano"] < r["ano"])] \
            .sort_values("ano").tail(5)
        votos = {
            "lucro_positivo_5a": len(h) >= 4 and (h["lucro"] > 0).all(),
            "lucro_crescente": (len(h) >= 4 and h["lucro"].iloc[-1]
                                > h["lucro"].iloc[0] > 0),
            "receita_crescente": (len(h) >= 4 and h["receita"].iloc[-1]
                                  > h["receita"].iloc[0]),
            "roe_15": r["roe"] > 0.15,
            "roic_10": r["roc"] > 0.10,
            "margem_ebit_10": r["mrg_ebit"] > 0.10,
            "divida_equilibrada": 0 <= r["div_liq_ebit"] < 3,
            "liquidez_corrente":
                r["ativo_circ"] / max(r["passivo_circ"], 1) > 1.5,
            "pl_15": 0 < r["pl"] < 15,
            "pvp_2": 0 < r["valor_mercado"] / max(r["patrimonio"], 1) < 2,
            "valor_mercado_500mi": r["valor_mercado"] > 5e8,
            "liquidez_1mi": r["liquidez"] > 1e6,
        }
        linhas.append({"stock": r["stock"],
                       "votos_checklist": int(sum(votos.values())),
                       "anos_historico": len(h), **votos})
    return pd.DataFrame(linhas)


def validar(historico_prep: pd.DataFrame,
            historico_bruto: pd.DataFrame) -> None:
    """Recalcula 2025 e confere contra os valores gravados."""
    prev = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    gravado = prev[prev["ano"] == 2025].set_index("stock")
    teste = historico_prep[historico_prep["ano"] == 2025].copy()
    teste["desconto_eleitas_dcf_ols"] = eleitas_ols(
        historico_prep[historico_prep["ano"] < 2025], teste)
    for coluna in ("desconto_dcf", "desconto_psbe",
                   "desconto_eleitas_dcf_ols"):
        novo = teste.set_index("stock")[coluna].reindex(gravado.index)
        diferenca = (gravado[coluna] - novo).abs().max()
        print(f"validação 2025 {coluna}: diferença máxima "
              f"{diferenca:.2e} em {len(gravado)} empresas")
        assert diferenca < 1e-9, coluna
    votos_gravados = pd.read_csv(
        AQUI / "qualidade_statusinvest_corrigido_votos.csv")
    gravado_ck = votos_gravados[votos_gravados["ano"] == 2025] \
        .set_index("stock")["votos"]
    corte25 = historico_bruto[historico_bruto["ano"] == 2025]
    novo_ck = checklist(corte25, historico_bruto) \
        .set_index("stock")["votos_checklist"].reindex(gravado_ck.index)
    diferenca = (gravado_ck - novo_ck).abs().max()
    print(f"validação 2025 checklist: diferença máxima {diferenca} "
          f"em {len(gravado_ck)} empresas")
    assert diferenca == 0


def main() -> None:
    historico_bruto = pd.read_csv(
        NB / "painel_valor_intrinseco_corrigido.csv")
    historico = preparar(cadeia.carregar_corrigido())
    validar(historico, historico_bruto)

    corte = preparar(pd.read_csv(NB / "corte_2026_corrigido.csv"))
    corte["desconto_eleitas_dcf_ols"] = eleitas_ols(
        historico[historico["ano"] < 2026], corte)
    corte = corte.merge(checklist(corte, historico_bruto),
                        on="stock", how="left")
    selecao = pd.read_csv(AQUI / "selecao_2026_corrigido.csv")
    corte = corte.merge(
        selecao[["stock", "desconto_evoluido", "dy"]], on="stock",
        how="left")
    assert corte["dy"].isna().sum() == 1  # declarado no relatório
    # Desconto % de EV do GB evoluído por identidade exata.
    corte["desc_ev"] = ((1 + corte["desconto_evoluido"])
                        * corte["valor_mercado"]
                        + corte["divida_liquida"]) / corte["ev"] - 1
    corte = derivar(corte)

    scores = scores_metodos(corte)
    corte, detalhe = agregar(corte, scores)
    # Em quais métodos cada empresa entrou no top10.
    metodos_top10 = {t: [] for t in corte["stock"]}
    for metodo, score in scores.items():
        for ticker in score.nlargest(10).index:
            metodos_top10[corte.loc[ticker, "stock"]].append(metodo)
    corte["metodos_top10"] = corte["stock"].map(
        lambda t: "; ".join(metodos_top10[t]))
    corte = corte.sort_values("score_aparicoes", ascending=False)
    corte["posicao_aparicoes"] = range(1, len(corte) + 1)
    corte["posicao_borda"] = corte["soma_posicoes"].rank(
        method="min").astype(int)

    colunas = ["ano", "stock", "name", "posicao_aparicoes",
               "aparicoes_top10", "soma_posicoes", "posicao_borda",
               "metodos_top10", "desc_ev", "desconto_eleitas_dcf_ols",
               "desconto_dcf", "desconto_psbe", "votos_checklist",
               "anos_historico", "dy", "earnings_yield", "ev_ebit",
               "valor_mercado", "preco"]
    corte[colunas].to_csv(AQUI / "soma_votos_corte2026.csv",
                          index=False)
    detalhe.to_csv(AQUI / "soma_votos_corte2026_top10_por_metodo.csv",
                   index=False)

    # Acréscimo do corte 2026 aos CSVs históricos, uma única vez.
    votos_hist = pd.read_csv(
        AQUI / "soma_votos_metodos_fundamentalistas_votos.csv")
    if 2026 not in set(votos_hist["ano"]):
        novo = corte[["ano", "stock", "aparicoes_top10",
                      "soma_posicoes"]].copy()
        novo["retorno_12m"] = np.nan  # retorno ainda desconhecido
        pd.concat([votos_hist, novo], ignore_index=True).to_csv(
            AQUI / "soma_votos_metodos_fundamentalistas_votos.csv",
            index=False)
        print("corte 2026 acrescentado ao CSV histórico de votos")
    detalhe_hist = pd.read_csv(
        AQUI / "soma_votos_metodos_fundamentalistas_top10_por_metodo.csv")
    if 2026 not in set(detalhe_hist["ano"]):
        pd.concat([detalhe_hist, detalhe], ignore_index=True).to_csv(
            AQUI / "soma_votos_metodos_fundamentalistas_top10_por_metodo.csv",
            index=False)
        print("corte 2026 acrescentado ao CSV histórico por método")

    print(f"\nCorte 2026: {len(corte)} empresas, 11 métodos votantes")
    print("Top10 por método:")
    for _, linha in detalhe.iterrows():
        print(f"  {linha['metodo']}: {linha['top10']}")
    print("\nMais votadas (aparições de 11, desempate soma de posições):")
    for _, r in corte.head(15).iterrows():
        print(f"  {int(r['posicao_aparicoes']):2d}. {r['stock']}: "
              f"{int(r['aparicoes_top10'])} aparições, soma de "
              f"posições {r['soma_posicoes']:.1f} | {r['metodos_top10']}")
    print("\nTop5 aparições: "
          + ", ".join(corte.head(5)["stock"]))
    print("Top10 aparições: "
          + ", ".join(corte.head(10)["stock"]))
    borda = corte.nsmallest(10, "soma_posicoes")
    print("Top10 Borda (sensibilidade): " + ", ".join(borda["stock"]))
    print("Sem histórico no painel: "
          + ", ".join(corte.loc[corte["anos_historico"] == 0, "stock"]))
    print("Sem DY: " + ", ".join(corte.loc[corte["dy"].isna(), "stock"]))


if __name__ == "__main__":
    main()
