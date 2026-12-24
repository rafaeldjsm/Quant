"""Ranking Greenblatt adaptado da plataforma PenseRico (cadu).

Método como escrito no fórum (tópico "Ranking da plataforma", post 1
e confirmações do cadu; tópico "Analise Fundamentalista", posts
72-78): quatro indicadores, P/L e P/VP menores melhores, ROE e DY
maiores melhores; cada empresa recebe sua posição no ranking de
cada indicador e a soma simples das quatro posições ordena a lista
(menor soma, mais atrativa). Excluem-se empresas sem negócios nos
últimos 3 meses e com P/L ou P/VP negativos. Destaque para o top 20.
Na plataforma a atualização é diária; aqui a foto é anual, nos
cortes de abril do painel point-in-time CVM (2020-2025), mesma
régua dos demais modelos: top 10/20 equiponderado, custo de 25 bps
sobre o giro, benchmarks universo equiponderado e BOVA11, retornos
sempre em CAGR (média geométrica).

Adaptações declaradas, porque nossa base difere da plataforma:
- Financeiras fora (painel CVM as exclui); na plataforma bancos
  entram no ranking geral, sem lista separada.
- Liquidez: nosso corte já exige > R$ 1 milhão, mais duro que o
  "negociou nos últimos 3 meses" da plataforma, que não publica
  liquidez mínima numérica.
- DY aproximado pelo retorno total menos o retorno de preço nos
  12 meses anteriores ao corte (preços ajustados vs brutos do
  yfinance), proxy do dividend yield trailing.
- ROE e DY negativos não são excluídos, como no método escrito;
  apenas ranqueiam mal.

Variantes: os 4 indicadores (fiel), os 3 sem DY (P/L + ROE + P/VP,
como resumido no método), e cada indicador isolado, para ver quem
carrega o resultado.
"""

import numpy as np
import pandas as pd
from scipy import stats

import valor_intrinseco_backtest as valor
from magic_backtest_cvm import baixar_precos


def adicionar_dy(painel: pd.DataFrame) -> pd.DataFrame:
    """DY trailing aproximado: (1+ret. total)/(1+ret. preço) - 1."""
    fechamento, ajustado, _ = baixar_precos(
        sorted(painel["stock"].unique()))

    def preco(serie: pd.Series, data: pd.Timestamp) -> float:
        s = serie.loc[:data].dropna()
        return float(s.iloc[-1]) if len(s) else np.nan

    dys = []
    for _, linha in painel.iterrows():
        fim = pd.Timestamp(f"{int(linha['ano'])}-04-15")
        inicio = fim - pd.DateOffset(years=1)
        stock = linha["stock"]
        if stock not in fechamento.columns:
            dys.append(np.nan)
            continue
        total = (preco(ajustado[stock], fim)
                 / preco(ajustado[stock], inicio))
        preco_ret = (preco(fechamento[stock], fim)
                     / preco(fechamento[stock], inicio))
        dys.append(total / preco_ret - 1
                   if np.isfinite(total) and np.isfinite(preco_ret)
                   and preco_ret > 0 else np.nan)
    painel = painel.copy()
    painel["dy"] = dys
    return painel


def adicionar_scores(painel: pd.DataFrame) -> pd.DataFrame:
    """Soma de posições por corte; score maior = mais atrativo."""
    painel = painel.copy()
    painel["pvp"] = painel["valor_mercado"] / painel["patrimonio"]
    elegivel = (painel["pl"] >= 0) & (painel["pvp"] >= 0)
    painel.loc[~elegivel, ["pl", "pvp", "roe", "dy"]] = np.nan
    direcoes = {"pl": True, "pvp": True, "roe": False, "dy": False}
    posicoes = {}
    for indicador, crescente in direcoes.items():
        posicoes[indicador] = painel.groupby("ano")[indicador].rank(
            ascending=crescente, method="average")
        painel[f"score_{indicador}"] = -posicoes[indicador]
    painel["score_cadu4"] = -sum(posicoes.values())
    painel["score_cadu3"] = -(posicoes["pl"] + posicoes["pvp"]
                              + posicoes["roe"])
    return painel


if __name__ == "__main__":
    painel = valor.adicionar_retornos(valor.carregar_painel())
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    painel = adicionar_scores(adicionar_dy(painel))
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    teste.to_csv("ranking_cadu_previsoes.csv", index=False)
    print("Elegíveis por corte (P/L e P/VP não negativos):")
    print(teste.groupby("ano")["score_cadu4"].count().to_dict())

    universo = teste.groupby("ano")["retorno_12m"].mean()
    bova = teste.groupby("ano")["retorno_bova11"].first()
    cagr_u = valor.metricas(universo, universo)["cagr"]
    cagr_b = valor.metricas(bova, bova)["cagr"]
    print(f"Universo CAGR {cagr_u:.1%} | BOVA11 CAGR {cagr_b:.1%}")

    linhas = []
    for coluna in ["score_cadu4", "score_cadu3", "score_pl",
                   "score_pvp", "score_roe", "score_dy"]:
        rho = stats.spearmanr(teste[coluna], teste["retorno_12m"],
                              nan_policy="omit").statistic
        for n in (10, 20):
            retornos, carteiras = valor.retorno_carteira(teste, coluna, n)
            m_u = valor.metricas(retornos, universo)
            m_b = valor.metricas(retornos, bova)
            sem_2020 = retornos[retornos.index > 2020]
            linhas.append({
                "estrategia": coluna.replace("score_", ""), "top_n": n,
                "spearman": rho, "cagr": m_u["cagr"],
                "cagr_sem_2020": (1 + sem_2020).prod()
                ** (1 / len(sem_2020)) - 1,
                "vol_anual": m_u["vol_anual"],
                "drawdown_anual": m_u["drawdown_anual"],
                "excesso_universo": m_u["cagr"] - cagr_u,
                "excesso_bova11": m_b["cagr"] - cagr_b,
                "beta_bova11": m_b["beta"],
            })
            if coluna == "score_cadu4" and n == 10:
                print("\nCarteiras cadu (4 indicadores) top 10:")
                for ano, tickers in carteiras.items():
                    print(ano, ", ".join(tickers))
                print("Retornos anuais:", retornos.round(3).to_dict())
    resultado = pd.DataFrame(linhas)
    resultado.to_csv("ranking_cadu_resultado.csv", index=False)
    print("\n", resultado.round(3).to_string(index=False))
