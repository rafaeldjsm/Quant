"""Soma de votos de todos os métodos fundamentalistas (24/12/2026).

Proposta de Rafael: somar os votos (posição) de todas as
estratégias fundamentalistas, escolher as empresas que mais
aparecem nos métodos e montar a carteira com as melhores.

Mesma régua das rodadas de 21-24/12/2026, sem dinheiro real e
sem nenhuma troca executada:
- painel corrigido pela auditoria preço x ações de 21/12/2026
  (``valor_intrinseco_previsoes_corrigido.csv``), cortes de abril
  de 2020 a 2025, retorno total de 12 meses, seis carteiras;
- equiponderado, exposição total, custo de 25 bps sobre o giro,
  sem IR; CAGR geométrico, nunca média aritmética;
- critério de "melhor": maior excesso, benchmark e recorte
  declarados, completo e sem 2020 (2021-2025). Sharpe sobre
  caixa ilustrativo de 10%/ano e drawdown só como ressalva;
- benchmarks: BOVA11 e IBOV (^BVSP, mesma janela até 15/04) e o
  buy & hold do universo elegível equiponderado (média dos
  retornos das empresas do corte, rebalanceado a cada corte,
  sem custo): 35 empresas em 2020, 43 em 2021, 56 em 2022, 52
  em 2023, 57 em 2024 e 62 em 2025.

Métodos votantes (11), um voto por família distinta, todos com
seleção anual reproduzível sobre o painel corrigido:
1. GB desconto % de EV (evoluído DY + dívida/patrimônio), o
   seletor da paper; desconto por identidade exata.
2. Eleitas-60 + DCF OLS (desconto gravado, walk-forward).
3. DCF puro (desconto gravado).
4. PSBe (desconto gravado).
5. Bazin adaptado: DY proxy >= 6%, ordenado por DY; abaixo de
   6% é inelegível naquele método.
6. Magic Formula (Greenblatt): soma das posições de earnings
   yield e ROC.
7. Ranking cadu de 4 indicadores: posições de P/L e P/VP
   (menor melhor) e ROE e DY (maior melhor); P/L ou P/VP
   negativo é inelegível.
8. Soma de ranks de 16 indicadores (9 maior-melhor, 7
   menor-melhor; ausente recebe a pior posição), como em
   ``comparacao_soma_ranks_paper_agressiva.py``.
9. Checklist de qualidade de 12 votos (votos salvos em
   ``qualidade_statusinvest_corrigido_votos.csv``; desempate
   por earnings yield, como no teste original).
10. Earnings yield puro.
11. Menor EV/EBIT (EBIT e EV positivos).

Fora da votação, e por quê:
- Variantes da mesma família (GB base, OLS/Ridge/RF log(EV),
  yield Ridge/RF, DCF pen25/g=0/WACC+-2, eleitas+DCF GB, cadu
  de 3, composto de 5): contariam o mesmo sinal várias vezes
  e inflariam o peso da família. Fica um representante por
  família; o GB escolhido é o da paper, não o de melhor
  histórico, para não escolher o votante pelo resultado.
- Combinações já testadas (qualidade-50 -> desconto-10,
  GB + logística): são combinação, não método fundamentalista
  puro; a logística é timing diário, outra régua.
- Blue chips por valor de mercado: tamanho, não fundamento.
- Insider, sazonalidade e técnicos: fora do escopo
  fundamentalista da proposta.

Duplicação algébrica declarada (auditoria da soma): a soma de
ranks de 16 indicadores já contém earnings yield, EV/EBIT,
P/L, P/VP, ROE e DY, que também votam via Magic Formula,
cadu, earnings yield puro, menor EV/EBIT e Bazin; dentro dela,
earnings yield e EV/EBIT são inversos e EV/receita e PSR são
quase o mesmo. Ou seja, o bloco "barato" pesa mais que um voto
por método. Mantido porque a proposta é "todos os métodos",
mas o resultado não é uma média de 11 sinais independentes.

Agregações testadas (duas leituras da mesma proposta):
A. Aparições (leitura literal, principal): cada método vota
   nas suas 10 melhores do corte; conta-se em quantos top10 a
   empresa aparece; desempate pela soma das posições (B).
B. Soma de posições (Borda, sensibilidade): soma da posição
   da empresa em todos os métodos; inelegível ou ausente num
   método recebe a pior posição do corte (nº de empresas),
   penalizando em vez de premiar a falta. Menor soma vence.
Top5 e top10 das duas agregações, mais a referência top10 EV
(paper) e, para contexto, cada método votante sozinho em top10.

Limites: seis observações anuais (cinco sem 2020); Sharpe e
drawdown anuais com incerteza alta. Universo da lista atual
(viés de sobrevivência). Padrões de prova mistos: descontos
ML/DCF/PSBe são walk-forward; regras de ranking e checklist
são regras fixas avaliadas no período que as inspirou. A
agregação em si é regra fixa nova, sem treino, mas escolhida
depois de ver os métodos vencedores no mesmo período, então
não é fora da amostra. Quatro carteiras da agregação foram
olhadas (2 agregações x 2 tamanhos): a melhor delas carrega
viés de seleção entre variantes, declarado ao lado do número.
"""
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
CUSTO = 0.0025
CAIXA = 0.10

MAIOR = ["roe", "roc", "mrg_ebit", "mrg_liq", "dy", "cresc_receita",
         "cresc_lucro_exp", "liquidez_corrente", "earnings_yield"]
MENOR = ["pl", "pvp", "ev_ebit", "ev_receita", "div_liq_ebit",
         "div_bruta_patrimonio", "psr"]


def derivar(df: pd.DataFrame) -> pd.DataFrame:
    """Indicadores derivados, idênticos aos da soma de ranks."""
    df = df.copy()
    df["pvp"] = df["valor_mercado"] / df["patrimonio"]
    df["ev_ebit"] = df["ev"] / df["ebit"]
    df["ev_receita"] = df["ev"] / df["receita"]
    df["psr"] = df["valor_mercado"] / df["receita"]
    df["div_bruta_patrimonio"] = df["divida_bruta"] / df["patrimonio"]
    df["liquidez_corrente"] = df["ativo_circ"] / df["passivo_circ"]
    for col in ["pl", "pvp", "ev_ebit"]:
        df.loc[df[col] <= 0, col] = np.nan
    return df.replace([np.inf, -np.inf], np.nan)


def posicoes(grupo: pd.DataFrame, score: pd.Series) -> pd.Series:
    """Posição 1..n por score (maior melhor); ausente = pior (n)."""
    return score.rank(ascending=False, method="average").fillna(len(grupo))


def scores_metodos(df: pd.DataFrame) -> dict[str, pd.Series]:
    """Score de cada método votante (maior = melhor; NaN inelegível)."""
    scores: dict[str, pd.Series] = {}
    scores["GB desconto % EV"] = df["desc_ev"]
    scores["Eleitas-60+DCF OLS"] = df["desconto_eleitas_dcf_ols"]
    scores["DCF puro"] = df["desconto_dcf"]
    scores["PSBe"] = df["desconto_psbe"]
    scores["Bazin DY>=6%"] = df["dy"].where(df["dy"] >= 0.06)
    scores["Earnings yield"] = df["earnings_yield"]
    scores["Menor EV/EBIT"] = -df["ev_ebit"].where(
        (df["ebit"] > 0) & (df["ev"] > 0))
    # Checklist: votos, desempate por earnings yield (score contínuo
    # votos + fração do EY normalizado, só para ordenar).
    ey_rank = df.groupby("ano")["earnings_yield"].rank(pct=True)
    scores["Checklist qualidade"] = df["votos_checklist"] + 0.5 * ey_rank

    magic = pd.Series(np.nan, index=df.index)
    cadu = pd.Series(np.nan, index=df.index)
    ranks16 = pd.Series(np.nan, index=df.index)
    for _, g in df.groupby("ano"):
        magic.loc[g.index] = -(
            posicoes(g, g["earnings_yield"]) + posicoes(g, g["roc"]))
        elegivel = (g["pl"] >= 0) & (g["pvp"] >= 0)
        soma_cadu = (posicoes(g, -g["pl"]) + posicoes(g, -g["pvp"])
                     + posicoes(g, g["roe"]) + posicoes(g, g["dy"]))
        cadu.loc[g.index] = (-soma_cadu).where(elegivel)
        soma16 = pd.Series(0.0, index=g.index)
        for col in MAIOR:
            soma16 += posicoes(g, g[col])
        for col in MENOR:
            soma16 += posicoes(g, -g[col])
        ranks16.loc[g.index] = -soma16
    scores["Magic Formula"] = magic
    scores["Ranking cadu 4"] = cadu
    scores["Soma ranks 16"] = ranks16
    return scores


def agregar(df: pd.DataFrame,
            scores: dict[str, pd.Series]) -> pd.DataFrame:
    """Aparições em top10 e soma de posições, por corte."""
    aparicoes = pd.Series(0, index=df.index)
    soma_pos = pd.Series(0.0, index=df.index)
    detalhe = []
    for ano, g in df.groupby("ano"):
        for metodo, score in scores.items():
            pos = posicoes(g, score.loc[g.index])
            soma_pos.loc[g.index] += pos
            top10 = score.loc[g.index].nlargest(10).index
            aparicoes.loc[top10] += 1
            detalhe.append({"ano": ano, "metodo": metodo,
                            "top10": ",".join(g.loc[top10, "stock"])})
    df = df.copy()
    df["aparicoes_top10"] = aparicoes
    df["soma_posicoes"] = soma_pos
    # Score principal: aparições, desempate pela menor soma.
    df["score_aparicoes"] = (df["aparicoes_top10"]
                             - df["soma_posicoes"] / 10000)
    df["score_borda"] = -df["soma_posicoes"]
    return df, pd.DataFrame(detalhe)


def carteira(df: pd.DataFrame, coluna: str, n: int):
    """Top-n equiponderado por corte, líquido de custo de giro."""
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
    """Volatilidade, Sharpe sobre caixa e drawdown anuais."""
    curva = (1 + retornos).cumprod()
    return {
        "vol_anual_pct": 100 * float(retornos.std(ddof=1)),
        "sharpe_caixa": float((retornos - CAIXA).mean()
                              / retornos.std(ddof=1)),
        "drawdown_anual_pct": 100 * float(
            (curva / curva.cummax() - 1).min()),
        "pior_ano_pct": 100 * float(retornos.min()),
    }


def retorno_ibov() -> pd.Series:
    """IBOV (^BVSP) na mesma janela dos cortes, até 15/04."""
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
    prev["desc_ev"] = ((1 + prev["desconto_gb_dy_divpat"])
                       * prev["valor_mercado"]
                       + prev["divida_liquida"]) / prev["ev"] - 1
    votos = pd.read_csv(AQUI / "qualidade_statusinvest_corrigido_votos.csv")
    prev = prev.merge(votos[["ano", "stock", "votos"]]
                      .rename(columns={"votos": "votos_checklist"}),
                      on=["ano", "stock"], how="left")
    assert prev["votos_checklist"].notna().all()
    prev = derivar(prev)

    scores = scores_metodos(prev)
    prev, detalhe = agregar(prev, scores)
    # Sensibilidade sem o duplicado algébrico: earnings yield é
    # EBIT/EV, logo o ranking de "menor EV/EBIT" é idêntico ao de
    # earnings yield puro; sem ele são 10 votantes distintos.
    sem_dup = {m: s for m, s in scores.items() if m != "Menor EV/EBIT"}
    prev_sd, _ = agregar(prev, sem_dup)
    prev["score_aparicoes_sd"] = prev_sd["score_aparicoes"]
    prev["score_borda_sd"] = prev_sd["score_borda"]
    for metodo, score in scores.items():
        prev[f"score__{metodo}"] = score

    bova = prev.groupby("ano")["retorno_bova11"].first()
    ibov = retorno_ibov()
    universo = prev.groupby("ano")["retorno_12m"].mean()
    benchmarks = {"BOVA11": bova, "IBOV": ibov, "universo": universo}
    for nome, serie in benchmarks.items():
        print(f"{nome}: CAGR {100*cagr(serie):.2f}% | "
              f"sem2020 {100*cagr(serie.loc[2021:]):.2f}%")

    definicoes = [
        ("Soma de votos: aparições top5", "score_aparicoes", 5),
        ("Soma de votos: aparições top10", "score_aparicoes", 10),
        ("Soma de votos: posições (Borda) top5", "score_borda", 5),
        ("Soma de votos: posições (Borda) top10", "score_borda", 10),
        ("Soma de votos sem duplicado EY/EV-EBIT: aparições top10",
         "score_aparicoes_sd", 10),
        ("Soma de votos sem duplicado EY/EV-EBIT: posições top10",
         "score_borda_sd", 10),
        ("Referência: top10 desconto % EV (paper)", "desc_ev", 10),
    ] + [(f"Votante sozinho top10: {m}", f"score__{m}", 10)
         for m in scores]

    linhas = []
    for nome, coluna, n in definicoes:
        ret, comp, giro = carteira(prev, coluna, n)
        sem = ret.loc[2021:]
        linha = {
            "carteira": nome, "top_n": n,
            "cagr_pct": 100 * cagr(ret),
            "cagr_sem2020_pct": 100 * cagr(sem),
            "giro_medio_anual": giro, **metricas(ret),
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
              f"{linha['excesso_universo_sem2020_pp']:+.2f} p.p. | "
              f"Sharpe {linha['sharpe_caixa']:.2f} "
              f"DD {linha['drawdown_anual_pct']:.2f}%")
        if "Votante" not in nome:
            print("  composição:", linha["composicao_por_ano"])

    # Quem mais aparece: distribuição de aparições por corte.
    print("\nAparições máximas por corte (de 11 métodos):")
    for ano, g in prev.groupby("ano"):
        top = g.nlargest(10, "score_aparicoes")
        print(ano, ", ".join(f"{r.stock}:{int(r.aparicoes_top10)}"
                             for r in top.itertuples()))

    tabela = pd.DataFrame(linhas)
    tabela.to_csv(AQUI / "soma_votos_metodos_fundamentalistas.csv",
                  index=False)
    detalhe.to_csv(
        AQUI / "soma_votos_metodos_fundamentalistas_top10_por_metodo.csv",
        index=False)
    prev[["ano", "stock", "aparicoes_top10", "soma_posicoes",
          "retorno_12m"]].to_csv(
        AQUI / "soma_votos_metodos_fundamentalistas_votos.csv",
        index=False)
    pd.set_option("display.width", 240)
    print("\n", tabela.drop(columns=["retornos_anuais_pct",
                                     "composicao_por_ano"])
          .round(2).to_string(index=False))


if __name__ == "__main__":
    main()
