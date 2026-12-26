"""Clusters de insiders desde o dia exato da primeira compra.

Pergunta (Rafael, 26/12/2026): quanto os insiders capturam, medindo da
compra, e nao da divulgacao? Entrada no fechamento do dia da primeira
compra do cluster (primeiro pregao a partir dela, se a data cair em fim
de semana/feriado), excesso contra o BOVA11 em 21, 63 e 126 pregoes,
janela anterior de 63 pregoes, comparacao com compra isolada e com
placebo de datas aleatorias nas mesmas acoes.

Isto NAO e estrategia operavel: no dia da compra o mercado nao sabe
dela (o formulario so sai no mes seguinte) e o proprio rotulo "cluster"
so se fecha no fim do mes, quando o segundo cargo compra. E uma medida
de captura de quem comprou, com vies de olhar para tras assumido e
declarado.

Fontes e definicoes, iguais aos testes anteriores para mesma regua:
    - Eventos: ``insider_clusters_data_real_eventos.csv``, gerado de
      CVM dados abertos VLMO 2021-2026 (art. 11 da Resolucao CVM 44),
      universo do painel de valor intrinseco. Cluster = compras de 2+
      tipos de cargo na mesma empresa e mes de referencia; isolada =
      1 tipo de cargo. ``primeira_compra`` e o dia exato da primeira
      operacao de compra do mes no consolidado da CVM.
    - Precos: yfinance, fechamento ajustado, janela congelada do teste
      original (2021-01-01 a 2026-04-16). Eventos sem horizonte
      completo dentro da janela ficam fora daquele horizonte.
    - Excesso: soma dos retornos diarios da acao menos os do BOVA11.
      Entrada no fechamento do dia 0: o pos-h soma os retornos dos
      pregoes +1..+h. O pre-63 soma os 63 retornos terminando no
      pregao anterior a compra (-63..-1), ou seja, a queda que o
      insider via antes de comprar; o retorno do proprio dia 0 entra
      em nenhuma das duas janelas e e reportado a parte.

Placebos (semente fixa, 1.000 repeticoes; em cada repeticao sorteia-se
uma data por evento, na mesma acao, entre os pregoes com pre-63 e o
horizonte completos, e calcula-se a media dos eventos):
    1. datas aleatorias sem condicao -- nulo simples;
    2. datas aleatorias com pre-63 parecido (dentro de +-3 p.p. do
       evento; se houver menos de 20 candidatas na acao, usa as 20
       mais proximas) -- controla comprar depois de queda: se o pos
       do cluster nao supera este placebo, o desenho e recuperacao
       apos queda, nao captura especifica de insider;
    3. datas aleatorias no mesmo ano-calendario do evento -- controla
       o regime de mercado do periodo, ja que os eventos se concentram
       em certos anos e o universo ficou atras do BOVA11 em outros;
    4. mesmo ano e queda parecida (20 candidatas do ano com pre-63 mais
       proximo) -- controle mais exigente dos quatro.
    Datas placebo nao excluem vizinhanca de compras reais; isso dilui
    o nulo a favor de nao rejeitar, ou seja, e conservador.

Premissas declaradas:
    - Estudo de evento: nao ha caixa, nenhum rendimento de caixa entra
      (nem os 10% ao ano ilustrativos de outros testes).
    - Custos e imposto: zero no bruto; sensibilidade aritmetica de
      0,20 e 0,50 p.p. por evento no relatorio. Insider nao paga o
      custo de giro de uma estrategia, mas a sensibilidade mantem a
      leitura comparavel.
    - Preco de execucao real do insider e desconhecido; entrada no
      fechamento do dia 0 e convencao, exclui o movimento intradia e
      o do proprio dia.
    - Compras seguintes do mesmo mes nao entram: so a primeira data.
    - t ingenuo: eventos sobrepostos superestimam precisao.

Saidas: insider_clusters_dia_compra_resultado.csv,
insider_clusters_dia_compra_eventos.csv,
insider_clusters_dia_compra_placebo.csv, insider_clusters_dia_compra.png

Uso: ~/workspace/.venv-ml/bin/python insider_clusters_dia_compra.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yfinance as yf

PASTA = Path(__file__).resolve().parent
HORIZONTES = [21, 63, 126]
REPETICOES = 1000
SEMENTE = 20261226


def baixar_excessos(tickers: list[str]) -> pd.DataFrame:
    """Retorno diario de cada acao menos o do BOVA11, janela congelada."""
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


class Serie:
    """Excessos diarios de uma acao com somas de janela pre-computadas."""

    def __init__(self, serie: pd.Series) -> None:
        serie = serie.dropna()
        self.datas = serie.index
        self.valores = serie.to_numpy(dtype=float)
        # prefixo[k] = soma dos primeiros k retornos
        self.prefixo = np.concatenate([[0.0], np.cumsum(self.valores)])

    def indice(self, data: pd.Timestamp) -> int | None:
        """Indice do primeiro pregao a partir de ``data`` (dia 0)."""
        i = int(self.datas.searchsorted(data))
        return i if i < len(self.datas) else None

    def soma(self, inicio: int, fim_exclusivo: int) -> float:
        if inicio < 0 or fim_exclusivo > len(self.valores):
            return np.nan
        return float(self.prefixo[fim_exclusivo] - self.prefixo[inicio])

    def janelas(self, i: int) -> dict:
        """pre-63 (-63..-1), dia 0 e pos-h (+1..+h) a partir do indice i."""
        saida = {"pre_63": self.soma(i - 63, i), "dia0": float(self.valores[i])}
        for h in HORIZONTES:
            saida[f"pos_{h}"] = self.soma(i + 1, i + 1 + h)
        return saida

    def caminho(self, i: int) -> np.ndarray:
        """Excesso acumulado de -63 a +126, zero no fechamento do dia 0."""
        trecho = self.valores[i - 63 : i + 127]  # retornos -63..+126
        if len(trecho) < 190:
            return np.full(190, np.nan)
        acumulado = np.cumsum(trecho)
        # Ancora no fechamento do dia 0 (indice 63 do trecho): o ponto
        # x=0 vale zero e o pos-h do caminho bate com as barras pos-h,
        # que excluem o retorno do proprio dia da compra.
        return acumulado - acumulado[63]


def resumir(valores: pd.Series) -> dict:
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


def placebo(
    eventos: pd.DataFrame,
    series: dict[str, Serie],
    horizonte: int,
    rng: np.random.Generator,
    modo: str,
) -> np.ndarray:
    """Distribuicao da media pos-h sorteando datas nas mesmas acoes."""
    # Candidatas por evento: indices com pre-63 e pos-h completos.
    listas: list[np.ndarray] = []
    valores: list[np.ndarray] = []
    for _, ev in eventos.iterrows():
        s = series[ev["stock"]]
        n = len(s.valores)
        idx = np.arange(63, n - horizonte)  # pre-63 ok e pos-h ok
        pre = s.prefixo[idx] - s.prefixo[idx - 63]
        pos = s.prefixo[idx + 1 + horizonte] - s.prefixo[idx + 1]
        if modo in ("ano", "ano_queda"):
            ano = pd.Timestamp(ev["dia0_pregao"]).year
            mesmo_ano = s.datas[idx].year == ano
            if mesmo_ano.sum() >= 20:
                idx, pre, pos = idx[mesmo_ano], pre[mesmo_ano], pos[mesmo_ano]
        if modo == "queda":
            perto = np.abs(pre - ev["pre_63"]) <= 0.03
            if perto.sum() >= 20:
                idx, pos = idx[perto], pos[perto]
            else:
                ordem = np.argsort(np.abs(pre - ev["pre_63"]))[:20]
                idx, pos = idx[ordem], pos[ordem]
        elif modo == "ano_queda":
            ordem = np.argsort(np.abs(pre - ev["pre_63"]))[:20]
            idx, pos = idx[ordem], pos[ordem]
        listas.append(idx)
        valores.append(pos)
    medias = np.empty(REPETICOES)
    for r in range(REPETICOES):
        soma = 0.0
        for pos in valores:
            soma += pos[rng.integers(len(pos))]
        medias[r] = soma / len(valores)
    return medias


def main() -> None:
    eventos = pd.read_csv(
        PASTA / "insider_clusters_data_real_eventos.csv",
        parse_dates=["primeira_compra"],
    )
    excesso = baixar_excessos(sorted(eventos["stock"].unique()))
    series = {
        t: Serie(excesso[t]) for t in excesso.columns if t != "BOVA11"
    }

    linhas = []
    for _, ev in eventos.iterrows():
        s = series.get(ev["stock"])
        if s is None:
            continue
        i = s.indice(ev["primeira_compra"])
        if i is None:
            continue
        linha = {
            "stock": ev["stock"],
            "mes_referencia": ev["mes_referencia"],
            "cargos": int(ev["cargos"]),
            "cluster": bool(ev["cluster"]),
            "primeira_compra": ev["primeira_compra"].date(),
            "dia0_pregao": s.datas[i].date(),
            "dia0_deslocado": bool(s.datas[i] != ev["primeira_compra"]),
            **s.janelas(i),
        }
        linhas.append(linha)
    detalhe = pd.DataFrame(linhas)
    detalhe.to_csv(PASTA / "insider_clusters_dia_compra_eventos.csv", index=False)
    print(
        f"eventos com pregao na janela: {len(detalhe)} "
        f"(cluster {int(detalhe['cluster'].sum())}, "
        f"isolada {int((~detalhe['cluster']).sum())}); "
        f"dia 0 deslocado (fim de semana/feriado): "
        f"{int(detalhe['dia0_deslocado'].sum())}"
    )

    rng = np.random.default_rng(SEMENTE)
    leituras, placebos = [], []
    for nome, sub in [
        ("cluster 2+ cargos", detalhe[detalhe["cluster"]]),
        ("compra isolada 1 cargo", detalhe[~detalhe["cluster"]]),
    ]:
        for rotulo, coluna in [
            ("pre-63 (63 pregoes antes)", "pre_63"),
            ("dia 0", "dia0"),
            *[(f"pos-{h} desde a compra", f"pos_{h}") for h in HORIZONTES],
        ]:
            leituras.append({"grupo": nome, "leitura": rotulo,
                             **resumir(sub[coluna])})
        for h in HORIZONTES:
            # Mesma elegibilidade do placebo: pre-63 e pos-h completos.
            elegiveis = sub[sub["pre_63"].notna() & sub[f"pos_{h}"].notna()]
            real = elegiveis[f"pos_{h}"].mean()
            for tipo, modo in [
                ("datas aleatorias", "livre"),
                ("datas aleatorias, queda parecida", "queda"),
                ("datas aleatorias, mesmo ano", "ano"),
                ("datas aleatorias, mesmo ano e queda parecida", "ano_queda"),
            ]:
                dist = placebo(elegiveis, series, h, rng, modo)
                placebos.append({
                    "grupo": nome,
                    "horizonte_pregoes": h,
                    "placebo": tipo,
                    "n_eventos": len(elegiveis),
                    "real_media_pct": round(100 * real, 2),
                    "placebo_mediana_pct": round(100 * np.median(dist), 2),
                    "placebo_p5_pct": round(100 * np.percentile(dist, 5), 2),
                    "placebo_p95_pct": round(100 * np.percentile(dist, 95), 2),
                    "percentil_real": round(100 * (dist < real).mean(), 1),
                    "p_unilateral": round(
                        float((np.sum(dist >= real) + 1) / (REPETICOES + 1)), 3
                    ),
                })
    resumo = pd.DataFrame(leituras)
    resumo.to_csv(PASTA / "insider_clusters_dia_compra_resultado.csv", index=False)
    plac = pd.DataFrame(placebos)
    plac.to_csv(PASTA / "insider_clusters_dia_compra_placebo.csv", index=False)
    print(resumo.to_string(index=False))
    print(plac.to_string(index=False))

    # Grafico: caminho medio -63..+126 e barras pos-h com placebo.
    fig, eixos = plt.subplots(1, 2, figsize=(11.5, 4.4),
                              gridspec_kw={"width_ratios": [1.5, 1]})
    eixo_x = np.arange(-63, 127)
    for nome, sub, cor in [
        ("cluster 2+ cargos", detalhe[detalhe["cluster"]], "tab:blue"),
        ("compra isolada", detalhe[~detalhe["cluster"]], "tab:orange"),
    ]:
        caminhos = []
        for _, ev in sub.iterrows():
            s = series[ev["stock"]]
            i = s.indice(pd.Timestamp(ev["dia0_pregao"]))
            if i is not None and i >= 63 and i + 127 <= len(s.valores):
                caminhos.append(s.caminho(i))
        media = np.nanmean(np.array(caminhos), axis=0) * 100
        # caminho(): ancorado no fechamento do dia 0, x=0 vale zero.
        eixos[0].plot(eixo_x, media, label=f"{nome} (n={len(caminhos)})", color=cor)
    eixos[0].axvline(0, color="black", linewidth=0.8)
    eixos[0].axhline(0, color="black", linewidth=0.8)
    eixos[0].set_xlabel("pregoes em relacao ao dia da primeira compra (0)")
    eixos[0].set_ylabel("excesso medio acumulado vs BOVA11 (%)")
    eixos[0].set_title("Caminho medio: queda antes, captura depois?")
    eixos[0].legend(fontsize=8)

    # Barras na mesma subamostra elegivel do placebo (pre-63 e pos-h
    # completos), para real e placebo serem comparaveis; a amostra
    # cheia de cada horizonte esta na tabela do relatorio.
    x = np.arange(len(HORIZONTES))
    largura = 0.27
    for desloc, rotulo, grupo in [
        (-largura, "cluster", "cluster 2+ cargos"),
        (0.0, "isolada", "compra isolada 1 cargo"),
    ]:
        sub_plac = plac[
            (plac["grupo"] == grupo)
            & (plac["placebo"] == "datas aleatorias, mesmo ano e queda parecida")
        ].set_index("horizonte_pregoes")
        vals = [sub_plac.loc[h, "real_media_pct"] for h in HORIZONTES]
        eixos[1].bar(x + desloc, vals, largura, label=rotulo)
        for i, v in enumerate(vals):
            eixos[1].text(i + desloc, v, f"{v:.2f}%", ha="center",
                          va="bottom" if v >= 0 else "top", fontsize=8)
    plac_cluster = plac[
        (plac["grupo"] == "cluster 2+ cargos")
        & (plac["placebo"] == "datas aleatorias, mesmo ano e queda parecida")
    ].set_index("horizonte_pregoes")
    mediana = [plac_cluster.loc[h, "placebo_mediana_pct"] for h in HORIZONTES]
    erro = [
        [plac_cluster.loc[h, "placebo_mediana_pct"] - plac_cluster.loc[h, "placebo_p5_pct"]
         for h in HORIZONTES],
        [plac_cluster.loc[h, "placebo_p95_pct"] - plac_cluster.loc[h, "placebo_mediana_pct"]
         for h in HORIZONTES],
    ]
    eixos[1].bar(x + largura, mediana, largura, label="placebo ano+queda",
                 color="grey", alpha=0.7)
    eixos[1].errorbar(x + largura, mediana, yerr=erro, fmt="none",
                      ecolor="black", capsize=3, linewidth=0.8)
    eixos[1].set_xticks(x, [f"{h} pregoes" for h in HORIZONTES])
    eixos[1].set_ylabel("excesso medio bruto vs BOVA11 (%)")
    eixos[1].set_title("Pos-compra (subamostra do placebo)")
    eixos[1].axhline(0, color="black", linewidth=0.8)
    eixos[1].legend(fontsize=8)
    fig.suptitle(
        "Insiders desde o dia da compra (CVM VLMO) — estudo de evento, "
        "sem caixa, custos zero no bruto; nao e estrategia operavel",
        fontsize=10,
    )
    fig.tight_layout()
    fig.savefig(PASTA / "insider_clusters_dia_compra.png", dpi=150)
    print("grafico salvo")


if __name__ == "__main__":
    main()
