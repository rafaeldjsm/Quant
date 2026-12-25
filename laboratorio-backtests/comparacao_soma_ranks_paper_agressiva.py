"""Soma de ranks (top5/top10) contra a paper agressiva atual (24/12/2026).

Pergunta de Rafael: a soma de ranks de 16 indicadores, nas versões
top5 e top10, bate a seleção atual da paper agressiva, o top5 por
desconto percentual de EV do GB evoluído (DY + dívida/patrimônio)?

Mesma régua das rodadas de 21-23/12/2026, sem dinheiro real e sem
nenhuma troca executada:
- painel corrigido pela auditoria preço x ações de 21/12/2026
  (``valor_intrinseco_previsoes_corrigido.csv``), cortes de abril
  de 2020 a 2025, retorno total de 12 meses até abril do ano
  seguinte; seis carteiras anuais;
- carteiras equiponderadas, rebalanceadas a cada corte, exposição
  total (sem caixa), custo de 25 bps sobre o giro (soma das
  mudanças de peso), sem IR;
- retornos sempre em CAGR geométrico, nunca média aritmética;
- critério de "melhor" de Rafael: maior excesso, com benchmark e
  recorte declarados, período completo e sem 2020 (carteiras de
  2021 a 2025). Sharpe sobre caixa ilustrativo de 10%/ano e
  drawdown entram só como ressalva;
- benchmarks: BOVA11 (retorno já gravado no painel), IBOV
  (^BVSP via yfinance, fechamento até 15/04 de cada corte, mesma
  janela) e o buy & hold do universo elegível equiponderado
  (média dos retornos das empresas do corte, rebalanceado a cada
  corte, sem custo), que é o custo de oportunidade de segurar os
  próprios ativos da seleção.

Definições comparadas:
1. Paper agressiva atual: top5 por desconto % de EV, isto é,
   (EV estimado - EV real) / EV real, derivado por identidade
   exata do desconto de equity do GB evoluído, como em
   ``excesso_sem2020_top5_top10_qualidade.py``.
2. Soma de ranks top5 e top10: os 16 indicadores de
   ``ranking_soma_indicadores.py`` (9 maior-melhor, 7
   menor-melhor), rank dentro do corte, soma dos ranks, menor
   soma vence. Múltiplos negativos viram ausentes e indicador
   ausente recebe o pior rank do corte. Ressalva herdada:
   earnings yield e EV/EBIT são inversos (mesmo ranking
   invertido) e EV/receita e PSR são quase o mesmo, então o bloco
   de preço pesa em dobro nesses pares; mantido porque a proposta
   era "todos os indicadores".

Ponte com 23/12/2026: a soma de ranks top10 saiu 20,96% completo
e 9,34% sem 2020 em ``ranking_soma_indicadores.csv``, rodada que
rebaixou preços e DY do yfinance sobre o painel. Aqui a mesma
regra, sobre a base gravada das previsões corrigidas (a mesma da
paper agressiva), dá 21,94% e 10,40%. A diferença é de vintage
de preços ajustados/DY entre as duas bases, não de regra; vale o
número desta régua comum para a decisão, e o de 23/12 fica como
registro daquela base.

Limites: seis observações anuais (cinco sem 2020), então Sharpe,
volatilidade e drawdown anuais têm incerteza alta e o drawdown
anual esconde quedas dentro do ano. Universo montado da lista
atual de papéis (viés de sobrevivência). A soma de ranks é regra
fixa avaliada no período que a inspirou, sem treino; o desconto
de EV é walk-forward (modelo treinado só nos cortes anteriores).
Essa diferença de padrão de prova fica declarada ao lado do
resultado. O corte 2026 (seleção vigente, retorno ainda
desconhecido) é listado só para a decisão de troca.
"""
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
CUSTO = 0.0025          # 25 bps sobre o giro, como nas rodadas anteriores
CAIXA = 0.10            # caixa ilustrativo para o Sharpe, sem posição em caixa

MAIOR = ["roe", "roc", "mrg_ebit", "mrg_liq", "dy", "cresc_receita",
         "cresc_lucro_exp", "liquidez_corrente", "earnings_yield"]
MENOR = ["pl", "pvp", "ev_ebit", "ev_receita", "div_liq_ebit",
         "div_bruta_patrimonio", "psr"]


def derivar(df: pd.DataFrame) -> pd.DataFrame:
    """Indicadores derivados, idênticos aos de ranking_soma_indicadores."""
    df = df.copy()
    df["pvp"] = df["valor_mercado"] / df["patrimonio"]
    df["ev_ebit"] = df["ev"] / df["ebit"]
    df["ev_receita"] = df["ev"] / df["receita"]
    df["psr"] = df["valor_mercado"] / df["receita"]
    df["div_bruta_patrimonio"] = df["divida_bruta"] / df["patrimonio"]
    df["liquidez_corrente"] = df["ativo_circ"] / df["passivo_circ"]
    # Múltiplos negativos não ordenam "barato": viram ausentes.
    for col in ["pl", "pvp", "ev_ebit"]:
        df.loc[df[col] <= 0, col] = np.nan
    return df.replace([np.inf, -np.inf], np.nan)


def soma_ranks(df: pd.DataFrame) -> pd.Series:
    """Score = menos a soma dos ranks no corte (maior = melhor).

    Indicador ausente recebe o pior rank do corte (nº de empresas),
    penalizando falta de dado em vez de premiá-la.
    """
    total = pd.Series(0.0, index=df.index)
    for _, grupo in df.groupby("ano"):
        soma = pd.Series(0.0, index=grupo.index)
        for col in MAIOR:
            soma += grupo[col].rank(ascending=False).fillna(len(grupo))
        for col in MENOR:
            soma += grupo[col].rank(ascending=True).fillna(len(grupo))
        total.loc[grupo.index] = -soma
    return total


def carteira(df: pd.DataFrame, coluna: str, n: int):
    """Top-n equiponderado por corte, líquido de custo de giro.

    Devolve retornos anuais, composição por ano e giro médio anual
    (soma das mudanças de peso; 2,0 = troca total da carteira).
    """
    retornos, composicao, pesos_ant, giros = {}, {}, {}, []
    for ano, grupo in df.groupby("ano"):
        escolhidas = (grupo.dropna(subset=[coluna, "retorno_12m"])
                      .nlargest(n, coluna))
        pesos = {t: 1 / len(escolhidas) for t in escolhidas["stock"]}
        giro = sum(abs(pesos.get(t, 0) - pesos_ant.get(t, 0))
                   for t in set(pesos) | set(pesos_ant))
        bruto = escolhidas["retorno_12m"].mean()
        retornos[ano] = (1 + bruto) * (1 - CUSTO * giro) - 1
        composicao[ano] = list(escolhidas["stock"])
        giros.append(giro)
        pesos_ant = pesos
    return pd.Series(retornos), composicao, float(np.mean(giros))


def cagr(retornos: pd.Series) -> float:
    """CAGR geométrico dos retornos anuais."""
    return float((1 + retornos).prod() ** (1 / len(retornos)) - 1)


def metricas(retornos: pd.Series) -> dict:
    """Volatilidade, Sharpe sobre caixa e drawdown, granularidade anual."""
    curva = (1 + retornos).cumprod()
    return {
        "vol_anual_pct": 100 * float(retornos.std(ddof=1)),
        "sharpe_caixa": float((retornos - CAIXA).mean()
                              / retornos.std(ddof=1)),
        "drawdown_anual_pct": 100 * float((curva / curva.cummax() - 1).min()),
        "pior_ano_pct": 100 * float(retornos.min()),
    }


def dy_trailing(tickers: pd.Series, ano: int) -> list:
    """DY trailing aproximado até 15/04 do corte, via yfinance.

    Mesma definição de ``adicionar_dy``: (1 + retorno total) /
    (1 + retorno de preço) - 1 nos 12 meses anteriores ao corte.
    Só é necessário no corte 2026, que não traz a coluna gravada.
    """
    import yfinance as yf

    simbolos = [f"{t}.SA" for t in tickers]
    fim = pd.Timestamp(f"{ano}-04-15")
    inicio = fim - pd.DateOffset(years=1)
    precos = {}
    for ajustado in (True, False):
        dados = yf.download(simbolos, start=inicio - pd.Timedelta(days=15),
                            end=fim + pd.Timedelta(days=5),
                            auto_adjust=ajustado, progress=False)["Close"]
        precos[ajustado] = dados
    dys = []
    for ticker in tickers:
        razoes = []
        for ajustado in (True, False):
            serie = precos[ajustado][f"{ticker}.SA"]
            p0 = serie.loc[:inicio].dropna()
            p1 = serie.loc[:fim].dropna()
            razoes.append(float(p1.iloc[-1] / p0.iloc[-1])
                          if len(p0) and len(p1) else np.nan)
        dys.append(razoes[0] / razoes[1] - 1
                   if np.isfinite(razoes).all() and razoes[1] > 0
                   else np.nan)
    return dys


def retorno_ibov() -> pd.Series:
    """IBOV (^BVSP) na mesma janela dos cortes: até 15/04 de cada ano."""
    import yfinance as yf

    dados = yf.download("^BVSP", start="2020-04-01", end="2026-04-20",
                        auto_adjust=True, progress=False)
    fechamento = dados["Close"]
    if isinstance(fechamento, pd.DataFrame):
        fechamento = fechamento.iloc[:, 0]
    niveis = {}
    for ano in range(2020, 2027):
        serie = fechamento.loc[:f"{ano}-04-15"].dropna()
        niveis[ano] = float(serie.iloc[-1])
    return pd.Series({ano: niveis[ano + 1] / niveis[ano] - 1
                      for ano in range(2020, 2026)})


def main() -> None:
    prev = pd.read_csv(NB / "valor_intrinseco_previsoes_corrigido.csv")
    prev = prev.dropna(subset=["retorno_12m", "retorno_bova11"]).copy()
    # Desconto % de EV do GB evoluído por identidade exata.
    prev["desc_ev"] = ((1 + prev["desconto_gb_dy_divpat"])
                       * prev["valor_mercado"]
                       + prev["divida_liquida"]) / prev["ev"] - 1
    prev = derivar(prev)
    prev["score_ranks"] = soma_ranks(prev)

    bova = prev.groupby("ano")["retorno_bova11"].first()
    ibov = retorno_ibov()
    universo = prev.groupby("ano")["retorno_12m"].mean()
    benchmarks = {"BOVA11": bova, "IBOV": ibov, "universo": universo}
    for nome, serie in benchmarks.items():
        print(f"{nome}: CAGR {100*cagr(serie):.2f}% | "
              f"sem2020 {100*cagr(serie.loc[2021:]):.2f}% | "
              "anuais " + " ".join(f"{a}:{100*r:.1f}"
                                   for a, r in serie.items()))

    definicoes = [
        ("Paper agressiva atual (top5 desconto % EV)", "desc_ev", 5),
        ("Soma de ranks top5 (16 indicadores)", "score_ranks", 5),
        ("Soma de ranks top10 (16 indicadores)", "score_ranks", 10),
        ("Referência: top10 desconto % EV (paper)", "desc_ev", 10),
    ]
    linhas = []
    for nome, coluna, n in definicoes:
        ret, comp, giro = carteira(prev, coluna, n)
        sem = ret.loc[2021:]
        linha = {
            "carteira": nome, "top_n": n,
            "cagr_pct": 100 * cagr(ret),
            "cagr_sem2020_pct": 100 * cagr(sem),
            "giro_medio_anual": giro,
            **metricas(ret),
            "retornos_anuais_pct": " | ".join(
                f"{a}:{100*r:.2f}" for a, r in ret.items()),
            "composicao_por_ano": " | ".join(
                f"{a}:" + ",".join(comp[a]) for a in sorted(comp)),
        }
        for bench, serie in benchmarks.items():
            chave = bench.lower()
            linha[f"excesso_{chave}_pp"] = 100 * (cagr(ret) - cagr(serie))
            linha[f"excesso_{chave}_sem2020_pp"] = 100 * (
                cagr(sem) - cagr(serie.loc[2021:]))
        linhas.append(linha)
        print(f"\n{nome}: CAGR {linha['cagr_pct']:.2f}% | "
              f"sem2020 {linha['cagr_sem2020_pct']:.2f}% | "
              f"excesso BOVA {linha['excesso_bova11_pp']:+.2f}/"
              f"{linha['excesso_bova11_sem2020_pp']:+.2f} p.p. | "
              f"IBOV {linha['excesso_ibov_pp']:+.2f}/"
              f"{linha['excesso_ibov_sem2020_pp']:+.2f} p.p. | "
              f"universo {linha['excesso_universo_pp']:+.2f}/"
              f"{linha['excesso_universo_sem2020_pp']:+.2f} p.p.")
        print("  composição:", linha["composicao_por_ano"])

    # Corte 2026: seleção vigente de cada regra, retorno desconhecido.
    corte = pd.read_csv(NB / "corte_2026_corrigido.csv")
    corte["dy"] = dy_trailing(corte["stock"], 2026)
    corte = derivar(corte)
    corte["score_ranks"] = soma_ranks(corte)
    for n in (5, 10):
        top = corte.nlargest(n, "score_ranks")
        print(f"\nCorte 2026 soma de ranks top{n}: "
              + ", ".join(top["stock"]))

    tabela = pd.DataFrame(linhas)
    tabela.to_csv(
        AQUI / "comparacao_soma_ranks_paper_agressiva.csv", index=False)
    pd.set_option("display.width", 240)
    print("\n", tabela.drop(columns=["retornos_anuais_pct",
                                     "composicao_por_ano"])
          .round(2).to_string(index=False))


if __name__ == "__main__":
    main()
