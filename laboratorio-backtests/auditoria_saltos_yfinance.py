"""Auditoria de saltos extremos de preço na base yfinance do laboratório.

Motivação (21/12/2026): um erro de ajuste de splits/grupamentos em outra
base (FMP, caso Ceta) levantou a pergunta se a fonte do laboratório, o
yfinance com ``auto_adjust=True``, sofre do mesmo problema. A auditoria
baixa, para o universo de 70 empresas do corte de 2026 mais o BOVA11,
preço bruto (``Close``), preço ajustado (``Adj Close``), dividendos e
splits declarados, de 01/01/2015 até o último pregão fechado antes da
estreia do paper (18/12/2026), e sinaliza:

1. retorno diário ajustado extremo (``|retorno| >= 25%``), que é o que
   contaminaria sinal e backtest se fosse erro de ajuste;
2. salto ajustado com razão de preços próxima de fator racional típico
   de split/grupamento (2, 3, 4, 5, 10 e inversos), assinatura clássica
   de ajuste faltante ou duplicado;
3. divergência grande entre retorno bruto e ajustado sem dividendo nem
   split declarado na data (ajuste sem evento que o explique);
4. preço ajustado zero ou negativo e buracos longos sem pregão.

Nada é corrigido silenciosamente: a saída é um CSV de eventos para
conferência manual e um resumo impresso. Salto extremo pode ser fato
real (small cap, notícia, OPA); o critério separa "conferir" de
"provável erro", não decide sozinho.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

PASTA = Path(__file__).parent
CORTE_2026 = (Path.home() / "workspace" / "your_files"
              / "notebooks-check" / "corte_2026.csv")
SAIDA_CSV = PASTA / "auditoria_saltos_yfinance_resultado.csv"
INICIO = "2015-01-01"
FIM_EXCLUSIVO = "2026-12-21"  # último pregão fechado: 18/12/2026
LIMIAR_EXTREMO = 0.25  # |retorno ajustado diário| que merece conferência
FATORES_SPLIT = [2, 3, 4, 5, 10, 1 / 2, 1 / 3, 1 / 4, 1 / 5, 1 / 10]
TOLERANCIA_FATOR = 0.03  # razão a até 3% do fator racional


def razao_proxima_de_fator(razao: float) -> float | None:
    """Fator racional próximo da razão de preços, se houver."""
    for fator in FATORES_SPLIT:
        if abs(razao / fator - 1) <= TOLERANCIA_FATOR:
            return fator
    return None


def auditar_ticker(
    ticker: str,
    bruto: pd.Series,
    ajustado: pd.Series,
    dividendos: pd.Series,
    splits: pd.Series,
) -> list[dict]:
    """Eventos sinalizados de um papel, um dicionário por evento."""
    eventos: list[dict] = []
    ajustado = ajustado.dropna()
    if ajustado.empty:
        return [{"ticker": ticker, "data": None, "tipo": "sem_serie",
                 "retorno_ajustado_%": np.nan, "retorno_bruto_%": np.nan,
                 "razao_precos": np.nan, "fator_proximo": None,
                 "dividendo": np.nan, "split_declarado": np.nan}]
    ret_ajustado = ajustado.pct_change()
    ret_bruto = bruto.reindex(ajustado.index).pct_change()
    for data in ajustado.index[1:]:
        ret_a = float(ret_ajustado.loc[data])
        ret_b = float(ret_bruto.loc[data]) if pd.notna(ret_bruto.loc[data]) else np.nan
        razao = 1 + ret_a
        fator = razao_proxima_de_fator(razao)
        dividendo = float(dividendos.get(data, 0) or 0)
        split = float(splits.get(data, 0) or 0)
        tipos = []
        if abs(ret_a) >= LIMIAR_EXTREMO:
            tipos.append("retorno_extremo")
        if fator is not None and abs(ret_a) >= 0.20:
            tipos.append("razao_tipo_split")
        if (pd.notna(ret_b) and abs(ret_a - ret_b) >= 0.10
                and dividendo == 0 and split == 0):
            tipos.append("ajuste_sem_evento")
        for tipo in tipos:
            eventos.append({
                "ticker": ticker, "data": str(data.date()), "tipo": tipo,
                "retorno_ajustado_%": round(100 * ret_a, 2),
                "retorno_bruto_%": round(100 * ret_b, 2) if pd.notna(ret_b) else np.nan,
                "razao_precos": round(razao, 4),
                "fator_proximo": fator,
                "dividendo": dividendo or np.nan,
                "split_declarado": split or np.nan,
            })
    if (ajustado <= 0).any():
        eventos.append({"ticker": ticker, "data": None,
                        "tipo": "preco_nao_positivo",
                        "retorno_ajustado_%": np.nan,
                        "retorno_bruto_%": np.nan, "razao_precos": np.nan,
                        "fator_proximo": None, "dividendo": np.nan,
                        "split_declarado": np.nan})
    return eventos


def main() -> pd.DataFrame:
    """Baixa a base, audita o universo e salva o CSV de eventos."""
    universo = pd.read_csv(CORTE_2026)["stock"].tolist()
    tickers = universo + ["BOVA11"]
    dados = yf.download(
        [f"{t}.SA" for t in tickers], start=INICIO, end=FIM_EXCLUSIVO,
        auto_adjust=False, actions=True, progress=False, threads=True)
    eventos: list[dict] = []
    cobertura: list[dict] = []
    for ticker in tickers:
        coluna = f"{ticker}.SA"
        bruto = dados["Close"][coluna]
        ajustado = dados["Adj Close"][coluna]
        dividendos = dados["Dividends"][coluna] if "Dividends" in dados else pd.Series(dtype=float)
        splits = dados["Stock Splits"][coluna] if "Stock Splits" in dados else pd.Series(dtype=float)
        serie = ajustado.dropna()
        cobertura.append({
            "ticker": ticker, "pregoes": len(serie),
            "primeiro": str(serie.index.min().date()) if len(serie) else None,
            "ultimo": str(serie.index.max().date()) if len(serie) else None,
        })
        eventos.extend(auditar_ticker(ticker, bruto, ajustado,
                                      dividendos, splits))
    resultado = pd.DataFrame(eventos).sort_values(
        ["tipo", "ticker", "data"]).reset_index(drop=True)
    resultado.to_csv(SAIDA_CSV, index=False)
    pd.DataFrame(cobertura).to_csv(
        PASTA / "auditoria_saltos_yfinance_cobertura.csv", index=False)
    print(f"Universo: {len(universo)} empresas + BOVA11, "
          f"{INICIO} a {FIM_EXCLUSIVO} (exclusivo)")
    print(resultado["tipo"].value_counts().to_string())
    extremos = resultado[resultado["tipo"] == "retorno_extremo"]
    print(f"\nRetornos ajustados extremos (|ret| >= 25%): {len(extremos)} "
          f"em {extremos['ticker'].nunique()} papéis")
    print(extremos.reindex(
        extremos["retorno_ajustado_%"].abs().sort_values(
            ascending=False).index).head(20).to_string(index=False))
    return resultado


if __name__ == "__main__":
    main()
