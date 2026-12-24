"""Soma de rankings de indicadores, estilo Magic Formula (23/12/2026).

Proposta registrada: para cada indicador (estilo Fundamentus + mais
votados na eleição de variáveis), rankear as empresas dentro do
corte, somar os rankings e escolher as 10 melhores, com equilíbrio
entre "quanto maior melhor" e "quanto menor melhor".

Régua: painel corrigido, cortes de abril 2020-2025, top10
equiponderado, custo 25 bps sobre giro (via retorno_carteira),
CAGR geométrico, com e sem 2020, excesso vs BOVA11 e universo.

Indicadores "todos" (16): 9 maior-melhor e 7 menor-melhor.
  Maior: ROE, ROC (ROIC), margem EBIT, margem líquida, DY proxy,
  crescimento de receita, crescimento exponencial do lucro,
  liquidez corrente, earnings yield (EBIT/EV).
  Menor: P/L, P/VP, EV/EBIT, EV/receita, dívida líquida/EBIT,
  dívida bruta/patrimônio, PSR (valor de mercado/receita).
Ressalva: earnings yield e EV/EBIT são inversos (mesmo ranking
invertido), e EV/receita e PSR são quase o mesmo; mantidos porque
a proposta era "todos os indicadores", mas isso pesa o bloco de
preço em dobro nesses pares.

Variante "mais votados": os 6 primeiros da eleição do múltiplo
(eleicao_multiplo_resultado.csv): ROE (10 votos), dívida
líquida/EBIT (9), log liquidez (9), log receita (8), margem EBIT
(7), ROC (6). Direções: só dívida é menor-melhor; log liquidez e
log receita entram como maior-melhor (tamanho/liquidez, como no
modelo), o que desequilibra a variante para qualidade/tamanho.

Tratamento: P/L e P/VP negativos viram ausentes; indicador
ausente recebe o pior rank do corte (nº de empresas), penalizando
falta de dado em vez de premiá-la.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
sys.path.insert(0, str(NB))
sys.path.insert(0, str(AQUI))
import valor_intrinseco_backtest as valor  # noqa: E402
from ranking_cadu_greenblatt import adicionar_dy, adicionar_scores  # noqa: E402

BOVA_COMPLETO, BOVA_SEM2020 = 16.88, 10.78

MAIOR = ["roe", "roc", "mrg_ebit", "mrg_liq", "dy", "cresc_receita",
         "cresc_lucro_exp", "liquidez_corrente", "earnings_yield"]
MENOR = ["pl", "pvp", "ev_ebit", "ev_receita", "div_liq_ebit",
         "div_bruta_patrimonio", "psr"]
VOTADOS_MAIOR = ["roe", "log_liquidez", "log_receita", "mrg_ebit", "roc"]
VOTADOS_MENOR = ["div_liq_ebit"]


def derivar(df: pd.DataFrame) -> pd.DataFrame:
    """Indicadores derivados das colunas do painel corrigido."""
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
    df = df.replace([np.inf, -np.inf], np.nan)
    return df


def soma_ranks(df: pd.DataFrame, maior: list, menor: list) -> pd.Series:
    """Score = menos a soma dos ranks no corte (maior = melhor)."""
    total = pd.Series(0.0, index=df.index)
    for _, g in df.groupby("ano"):
        soma = pd.Series(0.0, index=g.index)
        for col in maior:
            soma += g[col].rank(ascending=False).fillna(len(g))
        for col in menor:
            soma += g[col].rank(ascending=True).fillna(len(g))
        total.loc[g.index] = -soma
    return total


def cagr(s: pd.Series) -> float:
    return (1 + s).prod() ** (1 / len(s)) - 1


def main() -> None:
    painel = pd.read_csv(NB / "painel_valor_intrinseco_corrigido.csv")
    painel = valor.adicionar_retornos(painel)
    painel = painel.dropna(subset=["retorno_12m", "retorno_bova11"])
    teste = painel[painel["ano"].between(2020, 2025)].copy()
    teste = derivar(adicionar_dy(teste))
    teste = adicionar_scores(teste)  # score_cadu4 p/ comparação

    teste["score_todos"] = soma_ranks(teste, MAIOR, MENOR)
    teste["score_votados"] = soma_ranks(teste, VOTADOS_MAIOR, VOTADOS_MENOR)
    teste["score_magic"] = soma_ranks(teste, ["earnings_yield", "roc"], [])

    universo = teste.groupby("ano")["retorno_12m"].mean()
    uni, uni_sem = cagr(universo) * 100, cagr(universo.loc[2021:]) * 100
    print(f"universo {uni:.2f}% sem2020 {uni_sem:.2f}%")

    linhas = []
    for nome, coluna, n in [
            ("Soma de ranks, todos (16 ind.)", "score_todos", 10),
            ("Soma de ranks, mais votados (6 ind.)", "score_votados", 10),
            ("Ranking cadu 4 indicadores", "score_cadu4", 20),
            ("Magic Formula Greenblatt", "score_magic", 10)]:
        ret, cart = valor.retorno_carteira(teste, coluna, n)
        sem = ret.loc[ret.index > 2020]
        linhas.append(dict(
            metodo=nome, top_n=n,
            cagr_pct=cagr(ret) * 100, cagr_sem2020_pct=cagr(sem) * 100,
            excesso_bova_pp=cagr(ret) * 100 - BOVA_COMPLETO,
            excesso_bova_sem2020_pp=cagr(sem) * 100 - BOVA_SEM2020,
            excesso_universo_pp=cagr(ret) * 100 - uni,
            excesso_universo_sem2020_pp=cagr(sem) * 100 - uni_sem,
            top10_2025=", ".join(cart[2025][:10])))
        print(nome, "carteiras:", {a: c[:10] for a, c in cart.items()})

    # Referência GB EV top10 (regua_ev_vs_equity, 22/12/2026)
    linhas.append(dict(
        metodo="GB evoluído desconto EV (referência)", top_n=10,
        cagr_pct=31.40, cagr_sem2020_pct=10.54,
        excesso_bova_pp=31.40 - BOVA_COMPLETO,
        excesso_bova_sem2020_pp=10.54 - BOVA_SEM2020,
        excesso_universo_pp=31.40 - uni,
        excesso_universo_sem2020_pp=10.54 - uni_sem, top10_2025=""))

    # Corte 2026: ranking sem retorno ainda
    corte = pd.read_csv(NB / "corte_2026_corrigido.csv")
    corte = derivar(adicionar_dy(corte))
    corte["score_todos"] = soma_ranks(corte, MAIOR, MENOR)
    corte["score_votados"] = soma_ranks(corte, VOTADOS_MAIOR, VOTADOS_MENOR)
    for coluna in ["score_todos", "score_votados"]:
        top = corte.nlargest(10, coluna)
        print(f"\nCorte 2026 {coluna}:")
        print(top[["stock", coluna]].to_string(index=False))
        linhas.append(dict(metodo=f"Corte 2026 {coluna}", top_n=10,
                           top10_2025=", ".join(top["stock"])))

    df = pd.DataFrame(linhas)
    df.to_csv(AQUI / "ranking_soma_indicadores.csv", index=False)
    pd.set_option("display.width", 220)
    print(df.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
