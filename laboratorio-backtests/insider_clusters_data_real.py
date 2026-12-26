"""Clusters de insiders com a data REAL de entrega do formulário na CVM.

Pergunta (Rafael, 26/12/2026): o teste original (``insider_clusters.py``)
assumia que o mercado só conhecia as compras do mês M no dia 10 do mês
M+1. O que muda usando a data real de entrega do formulário? E o retorno
antes da divulgação indicaria informação privilegiada?

Fontes:
    - CVM dados abertos, VLMO (art. 11 da Resolução CVM 44), anos
      2021-2026. O zip anual traz dois arquivos: o consolidado
      (``vlmo_cia_aberta_con_ANO.csv``, movimentações por tipo de cargo,
      com o dia exato de cada operação em ``Data_Movimentacao``) e o
      cabeçalho (``vlmo_cia_aberta_ANO.csv``, com ``Data_Entrega``).
      Atenção: o cabeçalho nem sempre guarda todas as apresentações;
      em geral traz só a última versão de cada (companhia, mês), e a
      ``Data_Entrega`` de uma reapresentação pode ser meses ou anos
      depois da primeira entrega, quando o mercado já sabia. Usar essa
      data como "entrega real" desloca a entrada para muito depois do
      evento e fabrica retorno sem relação com o sinal (foi o que a
      primeira versão deste script fez, e o ganho aparente era esse
      artefato). A data real só é conhecida quando o cabeçalho traz a
      apresentação original (``Tipo_Apresentacao`` AP / Versão 1); a
      amostra principal é esse subconjunto. Para os demais eventos, a
      primeira entrega não consta da base aberta e o dia 10 assumido
      continua sendo a aproximação disponível.
    - Preços: yfinance, fechamento ajustado, mesma janela do teste
      original (2021-01-01 a 2026-04-16), para a comparação com o dia 10
      assumido ser na mesma régua e na mesma amostra.
    - Universo: empresas do painel de valor intrínseco
      (``notebooks-check/valor_intrinseco_previsoes.csv``), mapa
      CNPJ -> ticker, igual ao teste original.

Definições (idênticas às do teste original):
    cluster = compras (Tipo_Movimentacao contendo "Compra") de 2 ou mais
    tipos de cargo na mesma empresa e mês de referência; compra isolada
    = 1 tipo de cargo. Excesso = soma dos retornos diários da ação menos
    os do BOVA11 na janela (estudo de evento, não carteira).

Três leituras, mesmos eventos:
    1. entrada no primeiro pregão a partir do dia 10 assumido (replica o
       teste original, conferência);
    2. entrada no primeiro pregão a partir da entrega real;
    3. janela PRÉ-divulgação: da primeira compra do mês até o pregão
       anterior à entrega real, e os 21 pregões anteriores à entrega.
       É esta janela, e não a pós-divulgação, que conversa com a
       hipótese de vantagem informacional: se o preço já subiu entre a
       compra e o conhecimento público, quem comprou capturou um
       movimento que o mercado ainda não podia precificar a partir do
       formulário. Isso é consistente com informação superior sobre a
       própria companhia; não prova uso de informação material não
       pública (o ilícito), que exige fato relevante concreto, ciência
       e negociação por causa dele, nada disso observável neste agregado.

Premissas declaradas:
    - Estudo de evento: não há caixa, logo nenhum rendimento de caixa
      entra (nem os 10% ao ano ilustrativos de outros testes).
    - Custos e imposto: zero no cálculo bruto; sensibilidade aritmética
      de 0,20 e 0,50 ponto percentual por evento no relatório.
    - Retornos geométricos não se aplicam: excesso de evento é soma de
      excessos diários, como no teste original.
    - Ressalva de reapresentação: o conteúdo do evento (cargos que
      compraram) segue a definição original, união de todas as versões;
      se uma reapresentação corrigiu o conteúdo, parte do que o teste
      atribui à primeira entrega só foi conhecida depois. O relatório
      quantifica quantos clusters tiveram reapresentação e quantos
      mudariam de status usando só a primeira versão.
    - Estatística t ingênua: eventos se sobrepõem no tempo e entre
      empresas, então o t superestima a precisão; serve de ordem de
      grandeza, não de prova.

Saídas (nesta pasta):
    insider_clusters_data_real_resultado.csv  resumo por leitura/horizonte
    insider_clusters_data_real_eventos.csv    um evento por linha
    insider_clusters_data_real.png            gráfico de barras
    insider_clusters_data_real_2026-12-26.md  relatório

Uso:
    ~/workspace/.venv-ml/bin/python insider_clusters_data_real.py
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

PASTA = Path(__file__).resolve().parent
URL_BASE = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/VLMO/DADOS"
ANOS = range(2021, 2027)
HORIZONTES = [21, 63, 126]


def baixar_vlmo(ano: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Baixa o zip anual da VLMO e devolve (cabeçalho, consolidado)."""
    url = f"{URL_BASE}/vlmo_cia_aberta_{ano}.zip"
    with urllib.request.urlopen(url, timeout=180) as resposta:
        conteudo = resposta.read()
    with zipfile.ZipFile(io.BytesIO(conteudo)) as z:
        with z.open(f"vlmo_cia_aberta_{ano}.csv") as f:
            cabecalho = pd.read_csv(f, sep=";", encoding="latin1", low_memory=False)
        with z.open(f"vlmo_cia_aberta_con_{ano}.csv") as f:
            consolidado = pd.read_csv(f, sep=";", encoding="latin1", low_memory=False)
    return cabecalho, consolidado


def montar_eventos() -> tuple[pd.DataFrame, dict]:
    """Monta eventos ação-mês com compras, cluster e datas de conhecimento."""
    cabecalhos, consolidados = [], []
    for ano in ANOS:
        cab, con = baixar_vlmo(ano)
        cabecalhos.append(cab)
        consolidados.append(con)
        print(f"VLMO {ano}: cabeçalho {len(cab)} linhas, consolidado {len(con)}")
    cabecalho = pd.concat(cabecalhos, ignore_index=True)
    vlmo = pd.concat(consolidados, ignore_index=True)

    # Data real conhecida: apresentação original (AP / Versão 1) no
    # cabeçalho. Sem ela, só consta a última versão, cuja entrega é a da
    # reapresentação e NÃO serve como data em que o mercado soube.
    cabecalho["Data_Entrega"] = pd.to_datetime(cabecalho["Data_Entrega"])
    cabecalho["Data_Referencia"] = pd.to_datetime(cabecalho["Data_Referencia"])
    cabecalho["eh_apresentacao_original"] = cabecalho["Tipo_Apresentacao"].str.startswith(
        "AP", na=False
    ) | (cabecalho["Versao"] == 1)
    originais = cabecalho[cabecalho["eh_apresentacao_original"]]
    primeira = (
        cabecalho.groupby(["CNPJ_Companhia", "Data_Referencia"], as_index=False)
        .agg(
            data_ultima_versao=("Data_Entrega", "max"),
            n_apresentacoes=("Data_Entrega", "size"),
            versao_maxima=("Versao", "max"),
        )
        .merge(
            originais.groupby(["CNPJ_Companhia", "Data_Referencia"], as_index=False).agg(
                data_entrega_real=("Data_Entrega", "min")
            ),
            on=["CNPJ_Companhia", "Data_Referencia"],
            how="left",
        )
    )

    # Universo e mapa CNPJ -> ticker, iguais ao teste original.
    prev = pd.read_csv(
        "/home/hatch/workspace/your_files/notebooks-check/"
        "valor_intrinseco_previsoes.csv"
    )
    mapa = prev.drop_duplicates("CNPJ_CIA").set_index("CNPJ_CIA").stock.to_dict()
    vlmo["stock"] = vlmo["CNPJ_Companhia"].map(mapa)
    compras = vlmo[
        vlmo["stock"].notna()
        & vlmo["Tipo_Movimentacao"].str.contains("Compra", na=False)
    ].copy()
    compras["mes"] = pd.to_datetime(compras["Data_Referencia"]).dt.to_period("M")
    compras["Data_Movimentacao"] = pd.to_datetime(
        compras["Data_Movimentacao"], errors="coerce"
    )
    print("compras universo:", len(compras))

    # Evento: definição original, união de todas as versões.
    grupo = (
        compras.groupby(["CNPJ_Companhia", "stock", "mes"])
        .agg(
            cargos=("Tipo_Cargo", "nunique"),
            volume=("Volume", "sum"),
            primeira_compra=("Data_Movimentacao", "min"),
            ultima_compra=("Data_Movimentacao", "max"),
        )
        .reset_index()
    )
    grupo["data_referencia"] = grupo["mes"].dt.to_timestamp()
    grupo["data_publica_assumida"] = (
        grupo["mes"].dt.to_timestamp()
        + pd.offsets.MonthBegin(1)
        + pd.Timedelta(days=9)
    )
    grupo = grupo.merge(
        primeira,
        left_on=["CNPJ_Companhia", "data_referencia"],
        right_on=["CNPJ_Companhia", "Data_Referencia"],
        how="left",
    ).drop(columns=["Data_Referencia"])
    grupo["cluster"] = grupo["cargos"] >= 2
    grupo["atraso_dias"] = (
        grupo["data_entrega_real"] - grupo["data_referencia"]
    ).dt.days
    grupo["diferenca_vs_dia10"] = (
        grupo["data_entrega_real"] - grupo["data_publica_assumida"]
    ).dt.days

    # Ressalva quantificada: cluster usando só a primeira versão do conteúdo.
    versao_minima = compras.groupby(["CNPJ_Companhia", "mes"])["Versao"].transform("min")
    compras_v1 = compras[compras["Versao"] == versao_minima]
    cargos_v1 = (
        compras_v1.groupby(["CNPJ_Companhia", "mes"])["Tipo_Cargo"]
        .nunique()
        .rename("cargos_v1")
        .reset_index()
    )
    grupo = grupo.merge(cargos_v1, on=["CNPJ_Companhia", "mes"], how="left")
    grupo["cluster_v1"] = grupo["cargos_v1"] >= 2

    diagnostico = {
        "eventos": int(len(grupo)),
        "clusters": int(grupo["cluster"].sum()),
        "isoladas": int((~grupo["cluster"]).sum()),
        "sem_data_real_conhecida": int(grupo["data_entrega_real"].isna().sum()),
        "clusters_com_data_real": int(
            (grupo["cluster"] & grupo["data_entrega_real"].notna()).sum()
        ),
        "isoladas_com_data_real": int(
            (~grupo["cluster"] & grupo["data_entrega_real"].notna()).sum()
        ),
        "clusters_com_reapresentacao": int(
            (grupo["cluster"] & (grupo["versao_maxima"] > 1)).sum()
        ),
        "clusters_que_mudam_na_v1": int(
            (grupo["cluster"] != grupo["cluster_v1"]).sum()
        ),
    }
    return grupo, diagnostico


def baixar_excessos(tickers: list[str]) -> pd.DataFrame:
    """Retorno diário de cada ação menos o do BOVA11, janela do teste original."""
    bruto = yf.download(
        [f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
        start="2021-01-01",
        end="2026-04-16",
        auto_adjust=True,
        progress=False,
        threads=True,
    )
    close = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    ret = close.pct_change()
    return ret.sub(ret["BOVA11"], axis=0)


def soma_janela(serie: pd.Series, inicio: pd.Timestamp, fim_exclusivo: int) -> float:
    """Soma de excessos de ``inicio`` (1º pregão >=) por ``fim_exclusivo`` pregões."""
    posicoes = serie.index[serie.index >= inicio]
    if len(posicoes) == 0:
        return np.nan
    i = serie.index.get_loc(posicoes[0])
    if i + fim_exclusivo >= len(serie):
        return np.nan
    return float(serie.iloc[i : i + fim_exclusivo].sum())


def soma_pre(serie: pd.Series, entrega: pd.Timestamp, pregoes: int) -> float:
    """Soma dos ``pregoes`` excessos imediatamente anteriores à entrega.

    O pregão da entrega fica fora: a janela termina no pregão anterior ao
    primeiro pregão a partir da entrega, para não misturar reação pública
    com movimento pré-divulgação.
    """
    posicoes = serie.index[serie.index >= entrega]
    if len(posicoes) == 0:
        return np.nan
    i = serie.index.get_loc(posicoes[0])
    if i - pregoes < 0:
        return np.nan
    return float(serie.iloc[i - pregoes : i].sum())


def soma_compra_ate_entrega(
    serie: pd.Series, primeira_compra: pd.Timestamp, entrega: pd.Timestamp
) -> float:
    """Excesso do pregão seguinte à primeira compra até o anterior à entrega."""
    if pd.isna(primeira_compra) or pd.isna(entrega):
        return np.nan
    depois_compra = serie.index[serie.index > primeira_compra]
    a_partir_entrega = serie.index[serie.index >= entrega]
    if len(depois_compra) == 0 or len(a_partir_entrega) == 0:
        return np.nan
    i = serie.index.get_loc(depois_compra[0])
    j = serie.index.get_loc(a_partir_entrega[0])
    if j <= i:
        return np.nan
    return float(serie.iloc[i:j].sum())


def resumir(valores: pd.Series) -> dict:
    """Média, mediana, parcela positiva, n e t ingênuo de uma leitura."""
    arr = valores.dropna().to_numpy(dtype=float)
    if len(arr) == 0:
        return {"media_pct": np.nan, "mediana_pct": np.nan,
                "positivos_pct": np.nan, "n": 0, "t_ingenuo": np.nan}
    desvio = arr.std(ddof=1) if len(arr) > 1 else np.nan
    t = arr.mean() / (desvio / np.sqrt(len(arr))) if desvio else np.nan
    return {
        "media_pct": round(100 * arr.mean(), 2),
        "mediana_pct": round(100 * np.median(arr), 2),
        "positivos_pct": round(100 * (arr > 0).mean(), 1),
        "n": int(len(arr)),
        "t_ingenuo": round(float(t), 2) if pd.notna(t) else np.nan,
    }


def main() -> None:
    eventos, diagnostico = montar_eventos()
    print("diagnóstico:", diagnostico)
    com_data = eventos[eventos["data_entrega_real"].notna()].copy()
    print(
        "atraso entrega (dias corridos desde o 1º dia do mês de referência):",
        com_data["atraso_dias"].describe()[["mean", "50%", "min", "max"]].round(1).to_dict(),
    )
    print(
        "diferença entrega real menos dia 10 assumido (dias):",
        com_data["diferenca_vs_dia10"].describe()[["mean", "50%", "min", "max"]].round(1).to_dict(),
        "| antes do dia 10:",
        round(100 * (com_data["diferenca_vs_dia10"] < 0).mean(), 1), "%",
        "| no dia 10:", round(100 * (com_data["diferenca_vs_dia10"] == 0).mean(), 1), "%",
        "| depois:", round(100 * (com_data["diferenca_vs_dia10"] > 0).mean(), 1), "%",
    )

    excesso = baixar_excessos(sorted(eventos["stock"].unique()))
    series = {t: excesso[t].dropna() for t in excesso.columns if t != "BOVA11"}

    linhas = []
    for _, ev in eventos.iterrows():
        serie = series.get(ev["stock"])
        if serie is None or len(serie) == 0:
            continue
        linha = {
            "stock": ev["stock"],
            "mes_referencia": str(ev["mes"]),
            "cargos": int(ev["cargos"]),
            "cluster": bool(ev["cluster"]),
            "primeira_compra": ev["primeira_compra"],
            "data_entrega_real": ev["data_entrega_real"],
            "data_publica_assumida": ev["data_publica_assumida"],
            "diferenca_vs_dia10_dias": ev["diferenca_vs_dia10"],
            "versao_maxima": ev["versao_maxima"],
            "data_ultima_versao": ev["data_ultima_versao"],
            "cluster_v1": bool(ev["cluster_v1"]),
        }
        for h in HORIZONTES:
            linha[f"dia10_{h}"] = soma_janela(serie, ev["data_publica_assumida"], h)
            if pd.notna(ev["data_entrega_real"]):
                linha[f"real_{h}"] = soma_janela(serie, ev["data_entrega_real"], h)
                # Sensibilidade: entrar só no pregão seguinte à entrega
                # (entrega pode ter ocorrido após o fechamento).
                linha[f"real_seguinte_{h}"] = soma_janela(
                    serie, ev["data_entrega_real"] + pd.Timedelta(days=1), h
                )
            else:
                linha[f"real_{h}"] = np.nan
                linha[f"real_seguinte_{h}"] = np.nan
        if pd.notna(ev["data_entrega_real"]):
            linha["pre_21"] = soma_pre(serie, ev["data_entrega_real"], 21)
            linha["pre_63"] = soma_pre(serie, ev["data_entrega_real"], 63)
            linha["compra_ate_entrega"] = soma_compra_ate_entrega(
                serie, ev["primeira_compra"], ev["data_entrega_real"]
            )
        else:
            linha["pre_21"] = linha["pre_63"] = linha["compra_ate_entrega"] = np.nan
        linhas.append(linha)
    detalhe = pd.DataFrame(linhas)
    detalhe.to_csv(PASTA / "insider_clusters_data_real_eventos.csv", index=False)

    # Amostra principal: só eventos com apresentação original no
    # cabeçalho, em que a data real de entrega é conhecida. A replicação
    # do dia 10 na amostra cheia entra como conferência separada.
    conhecida = detalhe[detalhe["data_entrega_real"].notna()]
    leituras = []
    for h in HORIZONTES:
        leituras.append(
            {"grupo": "cluster 2+ cargos (amostra cheia)",
             "leitura": f"dia 10 assumido, {h} pregões (replicação)",
             **resumir(detalhe.loc[detalhe["cluster"], f"dia10_{h}"])}
        )
    for nome, sub in [
        ("cluster 2+ cargos", conhecida[conhecida["cluster"]]),
        ("compra isolada 1 cargo", conhecida[~conhecida["cluster"]]),
    ]:
        for rotulo, coluna in [
            ("dia 10 assumido, 21 pregões", "dia10_21"),
            ("dia 10 assumido, 63 pregões", "dia10_63"),
            ("dia 10 assumido, 126 pregões", "dia10_126"),
            ("entrega real, 21 pregões", "real_21"),
            ("entrega real, 63 pregões", "real_63"),
            ("entrega real, 126 pregões", "real_126"),
            ("entrega real +1 pregão, 21", "real_seguinte_21"),
            ("entrega real +1 pregão, 63", "real_seguinte_63"),
            ("pré-divulgação, 21 pregões antes", "pre_21"),
            ("pré-divulgação, 63 pregões antes", "pre_63"),
            ("pré-divulgação, 1ª compra até entrega", "compra_ate_entrega"),
        ]:
            leituras.append({"grupo": nome, "leitura": rotulo, **resumir(sub[coluna])})
        # Diferença pareada real menos dia 10, mesmo evento e horizonte.
        for h in HORIZONTES:
            diff = sub[f"real_{h}"] - sub[f"dia10_{h}"]
            leituras.append(
                {"grupo": nome, "leitura": f"pareada real-dia10, {h} pregões",
                 **resumir(diff)}
            )
    resumo = pd.DataFrame(leituras)
    resumo.to_csv(PASTA / "insider_clusters_data_real_resultado.csv", index=False)
    print(resumo.to_string(index=False))

    # Gráfico: pós-divulgação dia 10 contra entrega real, e pré-divulgação.
    cluster = resumo[resumo["grupo"] == "cluster 2+ cargos"].set_index("leitura")
    isolada = resumo[resumo["grupo"] == "compra isolada 1 cargo"].set_index("leitura")
    fig, eixos = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(len(HORIZONTES))
    largura = 0.38
    dia10 = [cluster.loc[f"dia 10 assumido, {h} pregões", "media_pct"] for h in HORIZONTES]
    real = [cluster.loc[f"entrega real, {h} pregões", "media_pct"] for h in HORIZONTES]
    eixos[0].bar(x - largura / 2, dia10, largura, label="dia 10 assumido")
    eixos[0].bar(x + largura / 2, real, largura, label="entrega real")
    for i, (a, b) in enumerate(zip(dia10, real)):
        eixos[0].text(i - largura / 2, a, f"{a:.2f}%", ha="center", va="bottom", fontsize=8)
        eixos[0].text(i + largura / 2, b, f"{b:.2f}%", ha="center", va="bottom", fontsize=8)
    eixos[0].set_xticks(x, [f"{h} pregões" for h in HORIZONTES])
    eixos[0].set_ylabel("excesso médio bruto vs BOVA11 (%)")
    eixos[0].set_title("Cluster pós-divulgação: dia 10 x entrega real")
    eixos[0].axhline(0, color="black", linewidth=0.8)
    eixos[0].legend(fontsize=8)

    rotulos_pre = ["21 antes", "63 antes", "1ª compra\naté entrega"]
    colunas_pre = [
        "pré-divulgação, 21 pregões antes",
        "pré-divulgação, 63 pregões antes",
        "pré-divulgação, 1ª compra até entrega",
    ]
    pre_cluster = [cluster.loc[c, "media_pct"] for c in colunas_pre]
    pre_isolada = [isolada.loc[c, "media_pct"] for c in colunas_pre]
    eixos[1].bar(x - largura / 2, pre_cluster, largura, label="cluster 2+ cargos")
    eixos[1].bar(x + largura / 2, pre_isolada, largura, label="compra isolada")
    for i, (a, b) in enumerate(zip(pre_cluster, pre_isolada)):
        eixos[1].text(i - largura / 2, a, f"{a:.2f}%", ha="center",
                      va="bottom" if a >= 0 else "top", fontsize=8)
        eixos[1].text(i + largura / 2, b, f"{b:.2f}%", ha="center",
                      va="bottom" if b >= 0 else "top", fontsize=8)
    eixos[1].set_xticks(x, rotulos_pre)
    eixos[1].set_ylabel("excesso médio bruto vs BOVA11 (%)")
    eixos[1].set_title("Pré-divulgação: movimento antes de o mercado saber")
    eixos[1].axhline(0, color="black", linewidth=0.8)
    eixos[1].legend(fontsize=8)
    fig.suptitle(
        "Clusters de insiders (CVM VLMO 2021-2026) — estudo de evento, "
        "sem caixa, custos zero no bruto",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(PASTA / "insider_clusters_data_real.png", dpi=150)
    print("gráfico salvo")


if __name__ == "__main__":
    main()
