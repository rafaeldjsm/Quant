"""Clusters de insiders (CVM VLMO) cruzados com o top 10 vigente
(descasamento preço-lucro desde 01/01/2027).

Rotina semanal de pesquisa, sem dinheiro real. O cluster entra apenas como
critério de desempate no laboratório, nunca como sinal isolado de compra.

Critério (o mesmo do teste de 20/12/2026, ``insider_clusters.py``):
    cluster = compras de administradores de 2 ou mais tipos de cargo
    (Tipo_Cargo distintos) na mesma empresa e no mesmo mês de referência.
    Compra = Tipo_Movimentacao contendo "Compra" (à vista, a termo etc.).

Defasagem de publicação:
    A base VLMO é mensal e consolidada. Não há data/hora exata em que o
    mercado soube de cada compra; assume-se, como no teste original, que o
    mês de referência M só é público no dia 10 do mês M+1. Todo resultado
    explicita o mês de referência e essa data pública assumida.

Reapresentações:
    A CVM republica o mês inteiro quando uma companhia reapresenta o
    formulário: as linhas antigas continuam na base com Versao menor.
    Para não duplicar eventos, mantém-se apenas a maior Versao de cada
    par (CNPJ, Data_Referencia). Um evento é identificado por
    (ticker, mês de referência); o registro de estado guarda o status já
    sinalizado de cada evento, de modo que reapresentação do mesmo evento
    não gera segundo aviso. Só avisa cluster novo: evento que vira cluster
    e cujo status anterior registrado não era cluster.

Saídas (nesta pasta):
    clusters_insiders_status.csv   uma linha por ação do top 10, no mês de
                                   referência mais recente de cada uma,
                                   inclusive linhas vazias honestas.
    clusters_insiders_eventos.csv  todos os meses-empresa com compras no
                                   ano coletado, com flag de cluster.
    clusters_insiders_estado.json  versões da base coletadas e eventos já
                                   sinalizados (memória entre rodadas).

Uso:
    python3 clusters_insiders_semanal.py
    Imprime um resumo da rodada e, se houver cluster novo, uma linha
    "CLUSTER NOVO: ..." por evento, para a rotina semanal avisar.
"""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

# Descasamento preco-lucro top10 vigente no paper (decisão de
# Rafael em 30/12/2026, montagem em 01/01/2027). CNPJ conferido
# nas bases locais (ttm_painel.csv e corte_2026_corrigido.csv).
# Atualizar manualmente a cada novo corte (próximo: janeiro/2028).
TOP10: dict[str, str] = {
    "AXIA3": "00.001.180/0001-26",  # Axia Energia
    "YDUQ3": "08.807.432/0001-10",  # Yduqs Participações
    "MOTV3": "02.846.056/0001-97",  # Motiva Infraestrutura de Mobilidade
    "HAPV3": "05.197.443/0001-38",  # Hapvida
    "RIAA3": "08.402.943/0001-52",  # Guararapes Confecções
    "DASA3": "61.486.650/0001-83",  # Diagnósticos da América
    "RAIL3": "02.387.241/0001-60",  # Rumo
    "RADL3": "61.585.865/0001-51",  # Raia Drogasil
    "NATU3": "71.673.990/0001-77",  # Natura Cosméticos
    "VULC3": "50.926.955/0001-42",  # Vulcabras
}

URL_BASE = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/VLMO/DADOS"
PASTA = Path(__file__).resolve().parent
ARQ_STATUS = PASTA / "clusters_insiders_status.csv"
ARQ_EVENTOS = PASTA / "clusters_insiders_eventos.csv"
ARQ_ESTADO = PASTA / "clusters_insiders_estado.json"


def baixar_ano(ano: int) -> tuple[pd.DataFrame, str]:
    """Baixa o zip anual da VLMO e devolve o consolidado e o hash do zip.

    O hash identifica a versão da base coletada: se a CVM republicar o
    arquivo (reapresentações da semana), o hash muda e fica registrado.
    """
    url = f"{URL_BASE}/vlmo_cia_aberta_{ano}.zip"
    with urllib.request.urlopen(url, timeout=120) as resposta:
        conteudo = resposta.read()
    hash_zip = hashlib.sha256(conteudo).hexdigest()[:16]
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        nome = f"vlmo_cia_aberta_con_{ano}.csv"
        with z.open(nome) as f:
            df = pd.read_csv(f, sep=";", encoding="latin1", low_memory=False)
    return df, hash_zip


def tratar_reapresentacoes(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Mantém só a maior Versao de cada (CNPJ, mês de referência).

    Devolve também quantas linhas de versões antigas foram descartadas,
    para a rodada declarar quantas reapresentações foram tratadas.
    """
    versao_max = df.groupby(["CNPJ_Companhia", "Data_Referencia"])["Versao"].transform("max")
    vigente = df[df["Versao"] == versao_max].copy()
    return vigente, len(df) - len(vigente)


def eventos_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa compras do top 10 por ação e mês, marcando clusters."""
    cnpj_para_ticker = {cnpj: ticker for ticker, cnpj in TOP10.items()}
    compras = df[
        df["CNPJ_Companhia"].isin(cnpj_para_ticker)
        & df["Tipo_Movimentacao"].str.contains("Compra", na=False)
    ].copy()
    compras["ticker"] = compras["CNPJ_Companhia"].map(cnpj_para_ticker)
    compras["mes_referencia"] = pd.to_datetime(compras["Data_Referencia"]).dt.to_period("M")

    eventos = (
        compras.groupby(["ticker", "mes_referencia"])
        .agg(
            n_cargos=("Tipo_Cargo", "nunique"),
            cargos=("Tipo_Cargo", lambda s: "; ".join(sorted(s.dropna().unique()))),
            n_compras=("Tipo_Movimentacao", "size"),
            volume_compras=("Volume", "sum"),
        )
        .reset_index()
    )
    eventos["cluster"] = eventos["n_cargos"] >= 2
    # Data pública assumida: dia 10 do mês seguinte (defasagem do teste).
    eventos["data_publica_assumida"] = (
        eventos["mes_referencia"].dt.to_timestamp()
        + pd.offsets.MonthBegin(1)
        + pd.Timedelta(days=9)
    ).dt.date
    eventos["mes_referencia"] = eventos["mes_referencia"].astype(str)
    return eventos.sort_values(["mes_referencia", "ticker"]).reset_index(drop=True)


def status_top10(df_vigente: pd.DataFrame, eventos: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por ação: status no mês de referência mais recente dela.

    O mês mais recente vem da base (há formulário entregue), mesmo sem
    nenhuma compra: nesse caso a linha sai vazia e honesta, sem cluster.
    """
    cnpj_para_ticker = {cnpj: ticker for ticker, cnpj in TOP10.items()}
    base = df_vigente[df_vigente["CNPJ_Companhia"].isin(cnpj_para_ticker)].copy()
    base["ticker"] = base["CNPJ_Companhia"].map(cnpj_para_ticker)
    base["mes_referencia"] = (
        pd.to_datetime(base["Data_Referencia"]).dt.to_period("M").astype(str)
    )
    ultimo_mes = base.groupby("ticker")["mes_referencia"].max()

    linhas = []
    for ticker in TOP10:
        mes = ultimo_mes.get(ticker)
        ev = eventos[(eventos["ticker"] == ticker) & (eventos["mes_referencia"] == mes)]
        if mes is None:
            linhas.append(
                {"ticker": ticker, "mes_referencia": "", "status": "sem formulário na base",
                 "n_cargos": 0, "cargos": "", "n_compras": 0, "volume_compras": 0.0,
                 "data_publica_assumida": "", "defasagem": "dia 10 do mês seguinte"}
            )
        elif ev.empty:
            publica = (pd.Period(mes, "M").to_timestamp() + pd.offsets.MonthBegin(1)
                       + pd.Timedelta(days=9)).date()
            linhas.append(
                {"ticker": ticker, "mes_referencia": mes, "status": "sem compras",
                 "n_cargos": 0, "cargos": "", "n_compras": 0, "volume_compras": 0.0,
                 "data_publica_assumida": publica, "defasagem": "dia 10 do mês seguinte"}
            )
        else:
            e = ev.iloc[0]
            linhas.append(
                {"ticker": ticker, "mes_referencia": mes,
                 "status": "CLUSTER" if e["cluster"] else "compra isolada (1 cargo)",
                 "n_cargos": int(e["n_cargos"]), "cargos": e["cargos"],
                 "n_compras": int(e["n_compras"]),
                 "volume_compras": float(e["volume_compras"]),
                 "data_publica_assumida": e["data_publica_assumida"],
                 "defasagem": "dia 10 do mês seguinte"}
            )
    return pd.DataFrame(linhas)


def main() -> None:
    hoje = date.today()
    # Ano corrente e anterior: em janeiro, o mês de dezembro ainda entra.
    partes, hashes = [], {}
    for ano in (hoje.year - 1, hoje.year):
        try:
            df_ano, hash_zip = baixar_ano(ano)
        except Exception as erro:  # base indisponível: declarar, não chutar
            print(f"AVISO: base VLMO {ano} indisponível ({erro}); rodada sem esse ano.")
            continue
        partes.append(df_ano)
        hashes[str(ano)] = hash_zip
    if not partes:
        raise SystemExit("Base VLMO indisponível nos dois anos; nada sinalizado.")

    bruto = pd.concat(partes, ignore_index=True)
    vigente, descartadas = tratar_reapresentacoes(bruto)
    eventos = eventos_por_mes(vigente)
    status = status_top10(vigente, eventos)

    # Memória entre rodadas: status já sinalizado por evento.
    estado = {"coletas": [], "eventos_sinalizados": {}}
    if ARQ_ESTADO.exists():
        estado = json.loads(ARQ_ESTADO.read_text(encoding="utf-8"))
    primeira_rodada = not estado["coletas"]

    novos = []
    for _, e in eventos.iterrows():
        chave = f"{e['ticker']}|{e['mes_referencia']}"
        anterior = estado["eventos_sinalizados"].get(chave)
        if e["cluster"] and anterior != "cluster" and not primeira_rodada:
            novos.append(e)
        estado["eventos_sinalizados"][chave] = "cluster" if e["cluster"] else "isolada"

    estado["coletas"].append(
        {"data": hoje.isoformat(), "hashes_base": hashes,
         "linhas_reapresentacao_descartadas": int(descartadas)}
    )
    ARQ_ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    eventos.to_csv(ARQ_EVENTOS, index=False)
    status.to_csv(ARQ_STATUS, index=False)

    print(f"Coleta {hoje.isoformat()} | base VLMO hashes {hashes} | "
          f"reapresentações tratadas (linhas de versão antiga descartadas): {descartadas}")
    print(f"Eventos ação-mês com compras: {len(eventos)} | "
          f"clusters no período: {int(eventos['cluster'].sum())}")
    print(status.to_string(index=False))
    if primeira_rodada:
        print("Primeira rodada: linha de base registrada; clusters existentes "
              "não geram aviso retroativo, só cluster novo a partir daqui.")
    for e in novos:
        print(f"CLUSTER NOVO: {e['ticker']} mês {e['mes_referencia']} "
              f"cargos: {e['cargos']} | data pública assumida "
              f"{e['data_publica_assumida']} (defasagem: dia 10 do mês seguinte) | "
              f"critério de desempate, não sinal isolado")
    if not novos and not primeira_rodada:
        print("Nenhum cluster novo nesta rodada.")


if __name__ == "__main__":
    main()
