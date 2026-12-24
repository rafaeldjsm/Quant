#!/usr/bin/env python3
"""
Backtest histórico da Fórmula Mágica com dados point-in-time da CVM.

Desenho (pré-registrado, sem otimização de parâmetros):
- Fonte fundamentalista: DFP anual da CVM (dados abertos), somente
  VERSAO=1 (como originalmente publicado) e DT_RECEB anterior ao
  rebalanceamento. Nada de balanço reapresentado com informação futura.
- Rebalanceamento anual em abril (após o prazo de entrega da DFP),
  carteira equiponderada com os 20 melhores do ranking combinado.
- Indicadores no espírito do Greenblatt:
    earnings yield = EBIT / EV   (EV = valor de mercado + dívida bruta
                                  - caixa e aplicações)
    ROC = EBIT / (capital de giro líquido + imobilizado)
  Variantes: P/L+ROE e composto de 5 indicadores.
- Exclui setor financeiro (classificação da brapi), uma classe por
  empresa (a de maior liquidez recente), liquidez média > R$ 1 mi/dia
  nos 2 meses anteriores ao rebalanceamento.
- Preços: Yahoo Finance — fechamento bruto para valor de mercado,
  ajustado (dividendos/splits) para retorno. Custo de 25 bps sobre o
  giro a cada rebalanceamento. Benchmark: BOVA11.

Limitações declaradas:
- Universo montado a partir da lista atual de papéis (brapi): empresas
  que saíram da bolsa não entram — viés de sobrevivência residual.
- Valor de mercado usa o preço da classe escolhida para todas as ações
  da companhia (aproximação ON/PN).
- Imposto de renda não incluído.
- Correção de escala (16/12/2026): parte das empresas informa a
  quantidade de ações da composição de capital em milhares. O sintoma
  é valor de mercado menor que 20 dias de liquidez média; nesses casos
  ações e valor de mercado são multiplicados por 1.000. A razão entre
  ações implícitas por lucro/LPA e ações informadas confirma o fator
  de aproximadamente 1.000 nas observações afetadas. Observações com
  valor de mercado/receita fora de [0,02; 20] são excluídas como
  resíduo implausível de escala/preço.
"""

from __future__ import annotations

import re
import unicodedata
import zipfile
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from ema_crossover import portfolio_metrics

CACHE = Path("resultados_magic/cvm_cache")
CACHE.mkdir(parents=True, exist_ok=True)
ANOS_DFP = range(2015, 2026)          # DFPs de 2015 a 2025
TOP_N = 20
CUSTO_BPS = 25
LIQUIDEZ_MIN = 1_000_000

CONTAS = {
    # DRE consolidada
    "receita": ("DRE", "3.01"), "ebit": ("DRE", "3.05"), "lucro": ("DRE", "3.11"),
    "lucro_controlador": ("DRE", "3.11.01"),
    "lpa_on": ("DRE", "3.99.01.01"), "lpa_pn": ("DRE", "3.99.01.02"),
    # Balanço ativo
    "ativo_circ": ("BPA", "1.01"), "caixa": ("BPA", "1.01.01"),
    "aplicacoes": ("BPA", "1.01.02"), "imobilizado": ("BPA", "1.02.03"),
    # Balanço passivo
    "passivo_circ": ("BPP", "2.01"), "divida_cp": ("BPP", "2.01.04"),
    "divida_lp": ("BPP", "2.02.01"), "patrimonio": ("BPP", "2.03"),
}


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    texto = re.sub(r"[^A-Z0-9 ]", " ", texto.upper())
    texto = re.sub(r"\b(S A|SA|CIA|COMPANHIA|DE|DO|DA|DOS|DAS|E)\b", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def baixar_zip(ano: int) -> Path:
    destino = CACHE / f"dfp_{ano}.zip"
    if not destino.exists():
        url = (f"https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/"
               f"dfp_cia_aberta_{ano}.zip")
        r = requests.get(url, timeout=300)
        r.raise_for_status()
        destino.write_bytes(r.content)
    return destino


def ler_csv_zip(zf: zipfile.ZipFile, nome: str, **kwargs) -> pd.DataFrame:
    with zf.open(nome) as f:
        return pd.read_csv(f, sep=";", encoding="latin-1", **kwargs)


def extrair_dfp(ano: int) -> pd.DataFrame:
    """Uma linha por empresa: contas do exercício, ações e data de recebimento."""
    caminho = CACHE / f"dfp_extraido_{ano}.csv"
    if caminho.exists():
        return pd.read_csv(caminho, dtype={"CD_CVM": str})
    with zipfile.ZipFile(baixar_zip(ano)) as zf:
        principal = ler_csv_zip(zf, f"dfp_cia_aberta_{ano}.csv",
                                dtype={"CD_CVM": str})
        principal = principal[principal["VERSAO"] == 1][
            ["CD_CVM", "DENOM_CIA", "DT_RECEB"]]
        nome_capital = f"dfp_cia_aberta_composicao_capital_{ano}.csv"
        if nome_capital in zf.namelist():
            capital = ler_csv_zip(zf, nome_capital)
            capital = capital[capital["VERSAO"] == 1].copy()
            capital["acoes"] = (capital["QT_ACAO_TOTAL_CAP_INTEGR"]
                                - capital["QT_ACAO_TOTAL_TESOURO"])
            capital = capital[["CNPJ_CIA", "acoes"]]
        else:
            # composição do capital só existe na DFP a partir de 2020;
            # antes, as ações são estimadas por lucro/LPA (ver abaixo)
            capital = pd.DataFrame(columns=["CNPJ_CIA", "acoes"])
        principal = principal.merge(
            ler_csv_zip(zf, f"dfp_cia_aberta_{ano}.csv", dtype={"CD_CVM": str})
            [["CD_CVM", "CNPJ_CIA"]].drop_duplicates(),
            on="CD_CVM", how="left").merge(capital, on="CNPJ_CIA", how="left")

        dados = principal.set_index("CD_CVM")
        for apelido, (demonstrativo, conta) in CONTAS.items():
            df = ler_csv_zip(
                zf, f"dfp_cia_aberta_{demonstrativo}_con_{ano}.csv",
                dtype={"CD_CVM": str},
                usecols=["CD_CVM", "VERSAO", "ORDEM_EXERC", "CD_CONTA",
                         "VL_CONTA", "ESCALA_MOEDA"])
            df = df[(df["VERSAO"] == 1) & (df["CD_CONTA"] == conta)
                    & (df["ORDEM_EXERC"].str.contains("LTIMO")
                       & ~df["ORDEM_EXERC"].str.contains("PEN"))]
            escala = np.where(df["ESCALA_MOEDA"].str.upper().str.startswith("MIL"),
                              1_000.0, 1.0)
            if apelido.startswith("lpa"):
                escala = 1.0  # lucro por ação já vem em reais/ação
            serie = pd.Series(df["VL_CONTA"].to_numpy() * escala,
                              index=df["CD_CVM"])
            dados[apelido] = serie[~serie.index.duplicated()]
    if dados["acoes"].isna().all():
        lpa = dados["lpa_on"].where(dados["lpa_on"] > 0, dados["lpa_pn"])
        dados["acoes"] = np.where(
            (dados["lucro_controlador"] > 0) & (lpa > 0),
            dados["lucro_controlador"] / lpa, np.nan)
    dados = dados.reset_index()
    dados["CD_CVM"] = dados["CD_CVM"].astype(str).str.zfill(6)
    dados["ano_dfp"] = ano
    dados.to_csv(caminho, index=False)
    return dados


def mapa_tickers() -> pd.DataFrame:
    """Ticker -> CD_CVM casando o nome da brapi com a denominação da CVM."""
    caminho = CACHE / "mapa_tickers.csv"
    if caminho.exists():
        return pd.read_csv(caminho, dtype={"CD_CVM": str})
    r = requests.get("https://brapi.dev/api/quote/list?limit=2000", timeout=60)
    acoes = pd.DataFrame(r.json()["stocks"])
    acoes = acoes[acoes["type"] == "stock"].copy()
    cadastro = pd.read_csv(
        "https://dados.cvm.gov.br/dados/CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv",
        sep=";", encoding="latin-1", dtype={"CD_CVM": str},
        usecols=["CD_CVM", "DENOM_SOCIAL", "DENOM_COMERC", "SETOR_ATIV"])
    cadastro["chave"] = cadastro["DENOM_SOCIAL"].map(normalizar)
    acoes["chave"] = acoes["name"].map(normalizar)
    mapa = acoes.merge(cadastro, on="chave", how="inner")
    mapa = mapa[["stock", "name", "sector", "CD_CVM", "SETOR_ATIV"]]
    mapa = mapa[mapa["stock"].str.match(r"^[A-Z]{4}\d{1,2}$")]
    mapa["CD_CVM"] = mapa["CD_CVM"].str.zfill(6)
    mapa = mapa.drop_duplicates("stock")
    mapa.to_csv(caminho, index=False)
    print(f"Mapa ticker->CVM: {len(mapa)} papéis casados de {len(acoes)}")
    return mapa


def baixar_precos(tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    caminho = CACHE / "precos.pkl"
    if caminho.exists():
        return pd.read_pickle(caminho)
    simbolos = [f"{t}.SA" for t in tickers] + ["BOVA11.SA"]
    bruto = yf.download(simbolos, start="2015-01-01", auto_adjust=False,
                        progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    ajustado = bruto["Adj Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    pd.to_pickle((fechamento, ajustado, volume), caminho)
    return fechamento, ajustado, volume


def montar_universo(data_reb: pd.Timestamp, dfp: pd.DataFrame,
                    mapa: pd.DataFrame, fechamento: pd.DataFrame,
                    volume: pd.DataFrame) -> pd.DataFrame:
    """Indicadores point-in-time na data do rebalanceamento."""
    elegiveis = dfp[pd.to_datetime(dfp["DT_RECEB"]) < data_reb].copy()
    base = mapa.merge(elegiveis, on="CD_CVM", how="inner")
    base = base[base["sector"] != "Finance"]
    # preço e liquidez recentes (últimos ~42 pregões antes da data)
    janela = fechamento.loc[:data_reb].tail(43)
    if len(janela) < 20:
        return pd.DataFrame()
    preco = janela.iloc[-1]
    liquidez = (janela * volume.loc[janela.index]).tail(42).mean()
    base["preco"] = base["stock"].map(preco)
    base["liquidez"] = base["stock"].map(liquidez)
    base = base[(base["liquidez"] > LIQUIDEZ_MIN) & (base["preco"] > 0)]
    # uma classe por empresa: a mais líquida
    base = (base.sort_values("liquidez", ascending=False)
                .drop_duplicates("CD_CVM"))
    base["valor_mercado"] = base["preco"] * base["acoes"]
    # A composição de capital mistura ações em unidades e em milhares.
    # Valor de mercado abaixo de 20 dias de liquidez é o marcador
    # operacional; a correção foi validada contra lucro/LPA.
    acoes_em_milhares = base["valor_mercado"] < 20 * base["liquidez"]
    base.loc[acoes_em_milhares, "acoes"] *= 1_000
    base.loc[acoes_em_milhares, "valor_mercado"] *= 1_000
    base["divida_bruta"] = base["divida_cp"].fillna(0) + base["divida_lp"].fillna(0)
    base["caixa_total"] = base["caixa"].fillna(0) + base["aplicacoes"].fillna(0)
    base["ev"] = base["valor_mercado"] + base["divida_bruta"] - base["caixa_total"]
    capital_giro = ((base["ativo_circ"] - base["caixa_total"])
                    - (base["passivo_circ"] - base["divida_cp"].fillna(0)))
    base["capital_investido"] = capital_giro + base["imobilizado"].fillna(0)
    base["earnings_yield"] = base["ebit"] / base["ev"]
    base["roc"] = base["ebit"] / base["capital_investido"]
    base["pl"] = base["valor_mercado"] / base["lucro"]
    base["roe"] = base["lucro"] / base["patrimonio"]
    base["mrg_ebit"] = base["ebit"] / base["receita"]
    base["mrg_liq"] = base["lucro"] / base["receita"]
    vm_receita = base["valor_mercado"] / base["receita"]
    valido = ((base["ebit"] > 0) & (base["ev"] > 0)
              & (base["capital_investido"] > 0) & (base["valor_mercado"] > 0)
              & vm_receita.between(0.02, 20))
    return base[valido].reset_index(drop=True)


VARIANTES = {
    "greenblatt": {"earnings_yield": False, "roc": False},
    "pl_roe": {"pl": True, "roe": False},
    "composto5": {"earnings_yield": False, "roc": False, "pl": True,
                  "roe": False, "mrg_ebit": False},
}


def selecionar(universo: pd.DataFrame, indicadores: dict[str, bool]) -> list[str]:
    df = universo.copy()
    if "pl" in indicadores:
        df.loc[df["pl"] <= 0, "pl"] = np.nan
    colunas = []
    for nome, ascendente in indicadores.items():
        coluna = f"rank_{nome}"
        df[coluna] = df[nome].rank(ascending=ascendente, method="min")
        colunas.append(coluna)
    df = df.dropna(subset=colunas)
    df["rank_final"] = df[colunas].sum(axis=1)
    return df.nsmallest(TOP_N, "rank_final")["stock"].tolist()


def main() -> None:
    mapa = mapa_tickers()
    dfps = {ano: extrair_dfp(ano) for ano in ANOS_DFP}
    fechamento, ajustado, volume = baixar_precos(sorted(mapa["stock"].unique()))
    retornos = ajustado.pct_change()

    carteiras: dict[str, dict[int, list[str]]] = {v: {} for v in VARIANTES}
    for ano in range(2016, 2027):
        data_reb = pd.Timestamp(f"{ano}-04-15")
        dfp = dfps.get(ano - 1)
        if dfp is None:
            continue
        universo = montar_universo(data_reb, dfp, mapa, fechamento, volume)
        print(f"{ano}: universo elegível {len(universo)} empresas")
        if len(universo) < TOP_N:
            continue
        for variante, indicadores in VARIANTES.items():
            carteiras[variante][ano] = selecionar(universo, indicadores)

    # série diária: equiponderada, rebalanceia em abril, custo sobre o giro
    datas = retornos.loc["2016-04-15":].index
    resultado = {}
    for variante, por_ano in carteiras.items():
        serie = pd.Series(0.0, index=datas)
        anterior: set[str] = set()
        for ano, papeis in sorted(por_ano.items()):
            inicio = pd.Timestamp(f"{ano}-04-15")
            fim = pd.Timestamp(f"{ano + 1}-04-15")
            trecho = retornos.loc[inicio:fim, [p for p in papeis
                                              if p in retornos.columns]]
            if trecho.empty:
                continue
            diario = trecho.mean(axis=1).fillna(0.0)
            giro = len(set(papeis) ^ anterior) / (2 * TOP_N) if anterior else 1.0
            diario.iloc[0] -= giro * CUSTO_BPS / 10_000
            serie.loc[diario.index] = diario
            anterior = set(papeis)
            print(f"{variante} {ano}: {', '.join(papeis)}")
        resultado[variante] = serie
    resultado["bova11"] = retornos.loc[datas, "BOVA11"].fillna(0.0)

    tabela = {nome: portfolio_metrics(serie)
              for nome, serie in resultado.items()}
    print("\n=== Abril/2016 até hoje, rebalanceamento anual, custo 25 bps ===")
    print(pd.DataFrame(tabela).T.to_string())
    pd.DataFrame(resultado).to_csv("resultados_magic/backtest_cvm_diario.csv")


if __name__ == "__main__":
    main()
