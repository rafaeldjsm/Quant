#!/usr/bin/env python3
"""
Fórmula Mágica (Greenblatt) sobre dados do Fundamentus — versão auditável.

Diferenças para o notebook original (Magic Formula VA.ipynb):
1. Exclui financeiras/seguradoras/operadoras de saúde, onde EV/EBIT e ROIC
   são distorcidos (no notebook, PSSA3 aparecia em 1º com EV/EBIT 0,29 e
   ROIC de 79% — artefato contábil, não barganha).
2. Uma classe por empresa: mantém só o papel mais líquido de cada raiz
   (PETR3 e PETR4 não ocupam dois lugares do ranking/carteira).
3. Salva snapshot datado em CSV — sem isso não há backtest honesto depois,
   porque a tabela do Fundamentus é sempre a foto de hoje.
4. Converte também 'Mrg Bruta' (ficava como string com % no notebook).

A lista de financeiras é manual e incompleta por construção: o Fundamentus
não traz setor na tabela de resultado. Trate como filtro de primeira ordem
e confira os primeiros colocados um a um.
"""

from __future__ import annotations

from datetime import date
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests

URL = "http://www.fundamentus.com.br/resultado.php"
HEADERS = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}

# Bancos, seguradoras, corretoras, operadoras de saúde e holdings financeiras.
# EV/EBIT e ROIC não têm o mesmo significado nestes balanços.
FINANCEIRAS = {
    "ABCB4", "B3SA3", "BBAS3", "BBDC3", "BBDC4", "BBSE3", "BEES3", "BEES4",
    "BMEB3", "BMEB4", "BMGB4", "BNBR3", "BPAC11", "BPAN4", "BPAR3", "BRIV3",
    "BRIV4", "BRSR3", "BRSR5", "BRSR6", "BSLI3", "BSLI4", "CRIV3", "CRIV4",
    "CXSE3", "HAPV3", "IDVL3", "IDVL4", "IRBR3", "ITSA3", "ITSA4", "ITUB3",
    "ITUB4", "PINE4", "PSSA3", "QUAL3", "SANB3", "SANB4", "SANB11", "WIZC3",
}

COLUNAS_PERCENTUAIS = ["Div.Yield", "Mrg Bruta", "Mrg Ebit", "Mrg. Líq.",
                       "ROIC", "ROE", "Cresc. Rec.5a"]


def baixar() -> pd.DataFrame:
    r = requests.get(URL, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return pd.read_html(StringIO(r.text), decimal=",", thousands=".")[0]


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for coluna in COLUNAS_PERCENTUAIS:
        if df[coluna].dtype == object:
            df[coluna] = (df[coluna].astype(str).str.replace(".", "", regex=False)
                          .str.replace(",", ".", regex=False).str.rstrip("%")
                          .astype(float) / 100)
    return df


def universo(df: pd.DataFrame, liquidez_min: float = 1_000_000,
             excluir_financeiras: bool = True,
             uma_classe_por_empresa: bool = True) -> pd.DataFrame:
    df = df[df["Liq.2meses"] > liquidez_min].copy()
    if excluir_financeiras:
        df = df[~df["Papel"].isin(FINANCEIRAS)]
    if uma_classe_por_empresa:
        df["raiz"] = df["Papel"].str[:4]
        df = (df.sort_values("Liq.2meses", ascending=False)
                .drop_duplicates("raiz").drop(columns="raiz"))
    return df.reset_index(drop=True)


def ranking(df: pd.DataFrame, indicadores: dict[str, bool]) -> pd.DataFrame:
    """indicadores: nome -> True se menor é melhor. Soma de posições."""
    out = df[["Papel"] + list(indicadores)].copy()
    for nome in indicadores:
        if nome in ("EV/EBIT", "P/L", "EV/EBITDA"):
            out.loc[out[nome] <= 0, nome] = np.nan
    colunas_rank = []
    for nome, ascendente in indicadores.items():
        coluna = f"rank_{nome}"
        out[coluna] = out[nome].rank(ascending=ascendente, method="min")
        colunas_rank.append(coluna)
    out = out.dropna(subset=colunas_rank)
    out["rank_final"] = out[colunas_rank].sum(axis=1)
    return out.sort_values("rank_final").reset_index(drop=True)


VARIANTES = {
    "greenblatt_ev_ebit_roic": {"EV/EBIT": True, "ROIC": False},
    "pl_roe": {"P/L": True, "ROE": False},
    "sete_indicadores": {"EV/EBIT": True, "P/L": True, "EV/EBITDA": True,
                         "ROIC": False, "ROE": False, "Mrg Ebit": False,
                         "Mrg. Líq.": False},
}


def main() -> None:
    bruto = limpar(baixar())
    print(f"Universo bruto: {len(bruto)} papéis")
    pasta = Path("resultados_magic")
    pasta.mkdir(exist_ok=True)
    snapshot = pasta / f"fundamentus_{date.today().isoformat()}.csv"
    bruto.to_csv(snapshot, index=False)
    print(f"Snapshot salvo em {snapshot}")

    limpo = universo(bruto)
    print(f"Após liquidez>1mi, sem financeiras, 1 classe/empresa: {len(limpo)}")
    for nome, indicadores in VARIANTES.items():
        resultado = ranking(limpo, indicadores)
        resultado.to_csv(pasta / f"ranking_{nome}.csv", index=False)
        print(f"\n=== {nome} (top 15) ===")
        print(resultado.head(15).to_string(index=False))


if __name__ == "__main__":
    main()
