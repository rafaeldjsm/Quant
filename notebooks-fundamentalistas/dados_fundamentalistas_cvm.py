"""Dados fundamentalistas da CVM: download, consolidação e janela móvel.

Modularização do notebook `dados_fundamentalistas_cvm.ipynb` registrado
(15/12/2026), preservando a lógica original e corrigindo os pontos frágeis:

O que o notebook fazia, em 53 células sem nenhum markdown:
1. Baixava os ZIPs de DFP (anual) e ITR (trimestral) dos dados abertos
   da CVM e extraía os CSVs.
2. Consolidava DRE, BPA e BPP de vários anos num DataFrame só,
   marcando a origem na coluna `Arquivo` ("dfp_2024", "itr_2025"...).
3. Filtrava empresas da B3 e removia demonstrações individuais de quem
   também publica consolidado (senão a mesma empresa entra duas vezes).
4. Calculava a DRE dos últimos 12 meses (rolling) pela identidade
   clássica: acumulado do ano corrente + DFP do ano anterior
   - acumulado do mesmo período do ano anterior.
5. Extraía o balanço mais recente e o capital de giro/liquidez corrente.

Correções em relação ao original (documentadas para você ajustar):
- ESCALA_MOEDA: o original ignorava. Empresa que reporta em milhares
  de reais entrava 1.000× menor que a que reporta em reais. Aqui
  `VL_CONTA` já sai em reais. (Lucro por ação, contas 3.99.*, já vem
  em reais/ação e NÃO é multiplicado.)
- VERSAO: o original misturava reapresentações. Aqui o padrão é ficar
  com a maior versão de cada documento (dado mais corrigido); para
  backtest point-in-time, passe `versao=1` e filtre por DT_RECEB,
  como faz o magic_backtest_cvm.py — reapresentação traz informação
  que não existia na data.
- Datas viram datetime na leitura, não no meio do caminho.
- `capgiro` devolvia arrays; aqui devolve escalares nomeados.
- Nada de caminho fixo de Colab (/content/...): pastas são parâmetros.

Uso típico:
    baixar_documentos([2023, 2024, 2025], pasta="dados_cvm")
    dre = consolidar("DRE", [2023, 2024, 2025], pasta="dados_cvm")
    dre = filtrar_consolidado(dre, codigos_b3)
    dre12 = rolling_12m(dre, codigo_cvm=20036)
"""

from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from dateutil.relativedelta import relativedelta

URL_BASE = {
    "dfp": "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/",
    "itr": "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/",
}
COLUNAS_DATA = ["DT_REFER", "DT_INI_EXERC", "DT_FIM_EXERC"]


def baixar_documentos(anos, pasta: str | Path = "dados_cvm",
                      tipos=("dfp", "itr")) -> list[Path]:
    """Baixa os ZIPs anuais de DFP/ITR que ainda não estão na pasta.

    Idempotente: arquivo existente não é baixado de novo. Para forçar
    atualização de um ano (reapresentações novas), apague o ZIP dele.
    """
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    caminhos = []
    for ano in anos:
        for tipo in tipos:
            nome = f"{tipo}_cia_aberta_{ano}.zip"
            destino = pasta / nome
            if not destino.exists():
                urllib.request.urlretrieve(URL_BASE[tipo] + nome, destino)
            caminhos.append(destino)
    return caminhos


def _ler_demonstrativo_zip(caminho_zip: Path, demonstrativo: str,
                           ano: int) -> pd.DataFrame:
    """Lê um demonstrativo (DRE/BPA/BPP...) de dentro do ZIP anual.

    A CVM publica versão consolidada (`_con_`) e individual (`_ind_`)
    em arquivos separados; lemos as duas e marcamos em GRUPO_DFP,
    porque a decisão consolidado vs. individual é do filtro, não da
    leitura — empresa sem consolidado só tem a individual.
    """
    tipo = caminho_zip.name.split("_")[0]
    partes = []
    with zipfile.ZipFile(caminho_zip) as zf:
        for grupo in ("con", "ind"):
            nome = f"{tipo}_cia_aberta_{demonstrativo}_{grupo}_{ano}.csv"
            if nome not in zf.namelist():
                continue
            with zf.open(nome) as f:
                df = pd.read_csv(f, sep=";", encoding="latin-1",
                                 dtype={"CD_CVM": str})
            df["Arquivo"] = f"{tipo}_{ano}"
            partes.append(df)
    if not partes:
        raise FileNotFoundError(
            f"{demonstrativo} não encontrado em {caminho_zip.name}")
    return pd.concat(partes, ignore_index=True)


def consolidar(demonstrativo: str, anos, pasta: str | Path = "dados_cvm",
               versao: int | None = None) -> pd.DataFrame:
    """Empilha DFP+ITR de vários anos, com valores já em reais.

    `versao=None` (padrão): fica a maior versão de cada documento,
    o dado mais corrigido — certo para análise de hoje.
    `versao=1`: só a publicação original — certo para backtest
    point-in-time, combinado com filtro por data de recebimento.
    """
    pasta = Path(pasta)
    partes = []
    for ano in anos:
        for tipo in ("dfp", "itr"):
            caminho = pasta / f"{tipo}_cia_aberta_{ano}.zip"
            if caminho.exists():
                partes.append(_ler_demonstrativo_zip(caminho, demonstrativo, ano))
    if not partes:
        raise FileNotFoundError(
            f"Nenhum ZIP encontrado em {pasta}; rode baixar_documentos antes.")
    df = pd.concat(partes, ignore_index=True)

    for coluna in COLUNAS_DATA:
        if coluna in df.columns:
            df[coluna] = pd.to_datetime(df[coluna], errors="coerce")
    df["CD_CVM"] = df["CD_CVM"].astype(str).str.zfill(6)

    # escala: MIL -> reais; lucro por ação (3.99.*) já está em reais/ação
    escala = np.where(df["ESCALA_MOEDA"].str.upper().str.startswith("MIL"),
                      1_000.0, 1.0)
    escala = np.where(df["CD_CONTA"].str.startswith("3.99"), 1.0, escala)
    df["VL_CONTA"] = df["VL_CONTA"] * escala

    if versao is not None:
        df = df[df["VERSAO"] == versao]
    else:
        chave = ["CD_CVM", "DT_REFER", "GRUPO_DFP", "CD_CONTA",
                 "DT_FIM_EXERC", "ORDEM_EXERC"]
        df = (df.sort_values("VERSAO")
                .drop_duplicates(subset=chave, keep="last"))
    return df.reset_index(drop=True)


def filtrar_consolidado(df: pd.DataFrame,
                        codigos_b3=None) -> pd.DataFrame:
    """Mantém só empresas da lista (se dada) e uma demonstração por empresa.

    Quem publica consolidado e individual entra só com o consolidado;
    quem só publica individual continua — remover todo mundo com
    "Individual" apagaria empresas sem subsidiárias do universo.
    Também cria MESES_DIF, a duração do período da DRE em meses,
    necessária para a janela móvel.
    """
    df = df.copy()
    if codigos_b3 is not None:
        codigos = {str(c).zfill(6) for c in codigos_b3}
        df = df[df["CD_CVM"].isin(codigos)]
    individual = df["GRUPO_DFP"].str.contains("Individual", case=False)
    multi_tipo = df.groupby("CD_CVM")["GRUPO_DFP"].transform("nunique") > 1
    df = df[~(multi_tipo & individual)].copy()
    if "DT_INI_EXERC" in df.columns:
        df["MESES_DIF"] = (
            df["DT_FIM_EXERC"].dt.to_period("M")
            - df["DT_INI_EXERC"].dt.to_period("M")
        ).apply(lambda p: p.n) + 1
    return df.reset_index(drop=True)


def rolling_12m(df: pd.DataFrame, codigo_cvm) -> pd.DataFrame:
    """DRE dos últimos 12 meses de uma empresa, conta a conta.

    Identidade: acumulado mais recente (ITR) + ano fechado anterior
    (DFP) - acumulado do mesmo período do ano anterior. É assim que
    se obtém "últimos 12 meses" sem esperar o fechamento do ano.
    Pressupõe `df` já passado por filtrar_consolidado (MESES_DIF).
    """
    codigo = str(codigo_cvm).zfill(6)
    empresa = df[df["CD_CVM"] == codigo]
    if empresa.empty:
        raise ValueError(f"Empresa {codigo} não está no DataFrame.")
    dt_max = empresa["DT_REFER"].max()

    ultimo = empresa[(empresa["DT_REFER"] == dt_max)
                     & (empresa["DT_FIM_EXERC"] == dt_max)]
    meses = ultimo["MESES_DIF"].max()
    ultimo = ultimo[ultimo["MESES_DIF"] == meses]

    penultimo = empresa[
        (empresa["DT_FIM_EXERC"] == dt_max - relativedelta(years=1))
        & (empresa["MESES_DIF"] == meses)
    ].sort_values(["DT_REFER", "CD_CONTA"]).drop_duplicates("CD_CONTA")

    dfp = empresa[empresa["Arquivo"].str.startswith("dfp")].sort_values(
        ["DT_REFER", "DT_FIM_EXERC", "CD_CONTA"],
        ascending=[False, False, True]).drop_duplicates("CD_CONTA")

    def indexar(parte):
        return parte.set_index(["CD_CONTA", "DS_CONTA"])[["VL_CONTA"]]

    rolling = (indexar(ultimo).add(indexar(dfp), fill_value=0)
               .sub(indexar(penultimo), fill_value=0))
    return rolling.reset_index().rename(columns={"VL_CONTA": "Rolling_12M"})


def ultimo_balanco(df: pd.DataFrame) -> pd.DataFrame:
    """Linhas do balanço mais recente de cada empresa (ORDEM ÚLTIMO)."""
    return df[(df["DT_REFER"] == df.groupby("CD_CVM")["DT_REFER"].transform("max"))
              & (df["ORDEM_EXERC"].str.contains("LTIMO")
                 & ~df["ORDEM_EXERC"].str.contains("PEN"))].copy()


def capital_giro(bpa_ult: pd.DataFrame, bpp_ult: pd.DataFrame,
                 codigo_cvm) -> dict:
    """Ativo/passivo circulante, capital de giro e liquidez corrente.

    Espera os balanços já reduzidos por ultimo_balanco. Contas 1.01
    (ativo circulante) e 2.01 (passivo circulante) do plano da CVM.
    """
    codigo = str(codigo_cvm).zfill(6)

    def valor(df, conta):
        linhas = df[(df["CD_CVM"] == codigo) & (df["CD_CONTA"] == conta)]
        return float(linhas["VL_CONTA"].iloc[0]) if len(linhas) else np.nan

    ac, pc = valor(bpa_ult, "1.01"), valor(bpp_ult, "2.01")
    return {"ativo_circulante": ac, "passivo_circulante": pc,
            "capital_giro": ac - pc,
            "liquidez_corrente": ac / pc if pc else np.nan}
