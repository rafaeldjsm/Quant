"""Teste da linha de acumulação do Tesouro Prefixado (sem cupom).

Ideia do Rafael (24/12/2026), formalizada em
``workspace/proactivity/tesouro-linha-acumulacao/tesouro_linha_acumulacao.md``:
comprar quando o preço de mercado está abaixo da linha exponencial que
liga o preço ao valor final (R$ 1.000) à taxa contratada, vender quando
passa dela. Como preço abaixo da linha equivale a taxa implícita de
mercado acima da taxa contratada, a regra é implementada em taxa:

- compra: taxa de compra do título-alvo >= âncora + margem;
- venda: taxa de venda do título detido <= âncora - margem.

Desenho fixado antes de rodar (margens e limiares varridos inteiros e
reportados todos, para não escolher parâmetro depois de ver o resultado):

- Dados: CSV oficial diário do Tesouro Transparente ("Taxas dos Títulos
  Ofertados pelo Tesouro Direto"), PU/taxa de compra e de venda da manhã.
  O spread de compra/venda entra pelos próprios PUs.
- Recorte: 04/01/2010 até a última data do CSV. Capital fictício de
  R$ 100 mil, sem dinheiro real.
- Título-alvo do prefixado: sem cupom, vencimento mais próximo de 3 anos
  na data da compra (faixa aceita de 1,5 a 5 anos).
- Caixa: Tesouro Selic de vencimento mais distante disponível na compra
  (duration ~0 por ser flutuante), rolado só perto do vencimento. Não é
  taxa fixa assumida: rende o que o Selic rendeu, com os mesmos custos.
- Custos: custódia de 0,20% a.a. sobre o saldo (apropriação diária sobre
  a quantidade), spread pelos PUs de compra/venda e IR regressivo sobre
  o ganho realizado a cada venda/resgate (22,5% até 180 dias, 20% até
  360, 17,5% até 720, 15% acima). Prejuízo realizado não compensa ganho
  futuro (conservador, declarado). Isenção de custódia do Selic até
  R$ 10 mil ignorada (capital do teste é maior).
- Estratégias:
  * ``segurar_rolando`` (benchmark): compra o alvo e segura até o
    vencimento (resgate de R$ 1.000 por título), depois compra novo alvo.
  * ``selic`` (benchmark): sempre em Tesouro Selic.
  * ``fixa_margem_X``: âncora fixa na taxa da primeira compra, para
    sempre; margens X em {0; 0,5; 1; 2} p.p. de taxa.
  * ``fixa_reancora_margem_X``: âncora refeita a cada compra do
    prefixado; mesmas margens.
  * ``movel_limiar_Y``: âncora móvel como limiar absoluto de taxa;
    compra com taxa >= Y, vende com taxa <= Y - 1 p.p. (histerese fixa
    de 1 p.p.); Y em {8; 10; 12; 14}% a.a.
  * Versões ``_sem_custos`` de ``fixa_reancora_margem_1`` e
    ``movel_limiar_12``: PU base (sem spread), sem custódia e sem IR,
    só para isolar quanto os custos cobram do giro.
- Métricas: CAGR geométrico no período cheio, sem o episódio de alta de
  juros de 2021-2022 (retornos diários encadeados fora da janela), em
  2010-2019 e em 2020 em diante; excesso em p.p. contra os dois
  benchmarks; drawdown máximo sobre a marcação diária a PU de venda
  líquida do IR provisionado se vendesse naquele dia (sem isso, o IR
  pago no resgate apareceria como queda artificial de um dia);
  volatilidade anualizada dos retornos diários dessa marcação;
  giros, tempo em prefixado, IR e custódia pagos. No fim do recorte a
  posição é liquidada a PU de venda com IR, para o CAGR ser realizável.

Saídas: ``tesouro_linha_acumulacao_resultado.csv``,
``tesouro_linha_acumulacao_trades.csv`` e
``tesouro_linha_acumulacao_curvas.csv`` ao lado deste script.
O CSV bruto oficial é regenerável e fica fora do pacote (cache em /tmp);
o script baixa de novo se o cache não existir.
"""

from __future__ import annotations

import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

URL_CSV = (
    "https://www.tesourotransparente.gov.br/ckan/dataset/"
    "df56aa42-484a-4a59-8184-7676580c81e3/resource/"
    "796d2059-14e9-44e3-80c9-2d9e30b405c1/download/"
    "precotaxatesourodireto.csv"
)
CACHE_CSV = Path("/tmp/PrecoTaxaTesouroDireto.csv")
INICIO = pd.Timestamp("2010-01-04")
CAPITAL = 100_000.0
CUSTODIA_AA = 0.0020
PRAZO_ALVO_ANOS = 3.0
JANELA_ALTA = (pd.Timestamp("2021-01-01"), pd.Timestamp("2022-12-31"))


def aliquota_ir(dias: int) -> float:
    """Alíquota regressiva do IR sobre ganho em renda fixa."""
    if dias <= 180:
        return 0.225
    if dias <= 360:
        return 0.20
    if dias <= 720:
        return 0.175
    return 0.15


def carregar_dados(inicio: pd.Timestamp = INICIO) -> pd.DataFrame:
    """Baixa (se preciso) e lê o CSV oficial do Tesouro Transparente."""
    if not CACHE_CSV.exists():
        urllib.request.urlretrieve(URL_CSV, CACHE_CSV)
    df = pd.read_csv(
        CACHE_CSV, sep=";", decimal=",", dayfirst=True,
        parse_dates=["Data Vencimento", "Data Base"],
    )
    df = df[df["Data Base"] >= inicio]
    df = df[df["Tipo Titulo"].isin(["Tesouro Prefixado", "Tesouro Selic"])]
    return df.sort_values("Data Base").reset_index(drop=True)


@dataclass
class Posicao:
    """Posição única da carteira: ou prefixado, ou Selic (caixa)."""

    tipo: str  # "PRE" ou "SELIC"
    vencimento: pd.Timestamp
    quantidade: float
    custo_total: float
    data_compra: pd.Timestamp
    ultimo_pu_venda: float


@dataclass
class Resultado:
    """Curva diária e contadores de uma estratégia."""

    nome: str
    datas: list[pd.Timestamp] = field(default_factory=list)
    patrimonio: list[float] = field(default_factory=list)
    em_prefixado: list[bool] = field(default_factory=list)
    trades: list[dict] = field(default_factory=list)
    ir_total: float = 0.0
    custodia_total: float = 0.0
    patrimonio_final_liquidado: float = 0.0


class Simulador:
    """Simula uma estratégia dia a dia sobre os PUs oficiais."""

    def __init__(self, df: pd.DataFrame, com_custos: bool = True) -> None:
        self.com_custos = com_custos
        self.datas = sorted(df["Data Base"].unique())
        # (tipo, vencimento, data) -> linha; e candidatos por data.
        self.linhas: dict[tuple, pd.Series] = {}
        self.por_data: dict[pd.Timestamp, pd.DataFrame] = {}
        for data, grupo in df.groupby("Data Base"):
            self.por_data[pd.Timestamp(data)] = grupo
        for linha in df.to_dict("records"):
            chave = (linha["Tipo Titulo"], linha["Data Vencimento"],
                     pd.Timestamp(linha["Data Base"]))
            self.linhas[chave] = linha

    def linha(self, tipo: str, vencimento: pd.Timestamp,
              data: pd.Timestamp) -> pd.Series | None:
        nome = "Tesouro Prefixado" if tipo == "PRE" else "Tesouro Selic"
        return self.linhas.get((nome, vencimento, data))

    def pu_compra(self, linha: pd.Series) -> float:
        return float(linha["PU Compra Manha"] if self.com_custos
                     else linha["PU Base Manha"])

    def pu_venda(self, linha: pd.Series) -> float:
        return float(linha["PU Venda Manha"] if self.com_custos
                     else linha["PU Base Manha"])

    def alvo_prefixado(self, data: pd.Timestamp) -> pd.Series | None:
        """Prefixado sem cupom com vencimento mais próximo de 3 anos."""
        grupo = self.por_data.get(data)
        if grupo is None:
            return None
        cand = grupo[grupo["Tipo Titulo"] == "Tesouro Prefixado"].copy()
        cand["prazo"] = (cand["Data Vencimento"] - data).dt.days / 365.25
        cand = cand[(cand["prazo"] >= 1.5) & (cand["prazo"] <= 5.0)]
        if cand.empty:
            return None
        idx = (cand["prazo"] - PRAZO_ALVO_ANOS).abs().idxmin()
        return cand.loc[idx]

    def alvo_selic(self, data: pd.Timestamp) -> pd.Series | None:
        """Selic de vencimento mais distante disponível na data."""
        grupo = self.por_data.get(data)
        if grupo is None:
            return None
        cand = grupo[grupo["Tipo Titulo"] == "Tesouro Selic"]
        cand = cand[cand["Data Vencimento"] > data + pd.Timedelta(days=180)]
        if cand.empty:
            return None
        return cand.loc[cand["Data Vencimento"].idxmax()]

    def comprar(self, tipo: str, linha: pd.Series, caixa: float,
                data: pd.Timestamp) -> Posicao:
        pu = self.pu_compra(linha)
        return Posicao(
            tipo=tipo,
            vencimento=linha["Data Vencimento"],
            quantidade=caixa / pu,
            custo_total=caixa,
            data_compra=data,
            ultimo_pu_venda=self.pu_venda(linha),
        )

    def vender(self, pos: Posicao, data: pd.Timestamp, res: Resultado,
               motivo: str, pu: float | None = None) -> float:
        """Vende/resgata a posição, paga IR e devolve o caixa líquido."""
        if pu is None:
            linha = self.linha(pos.tipo, pos.vencimento, data)
            pu = self.pu_venda(linha) if linha is not None \
                else pos.ultimo_pu_venda
        bruto = pos.quantidade * pu
        ganho = bruto - pos.custo_total
        dias = (data - pos.data_compra).days
        ir = 0.0
        if self.com_custos and ganho > 0:
            ir = ganho * aliquota_ir(dias)
        res.ir_total += ir
        res.trades.append({
            "estrategia": res.nome, "data": data.date(),
            "tipo": pos.tipo, "vencimento": pos.vencimento.date(),
            "motivo": motivo, "dias_detido": dias,
            "bruto": round(bruto, 2), "custo": round(pos.custo_total, 2),
            "ganho": round(ganho, 2), "ir": round(ir, 2),
        })
        return bruto - ir

    def rodar(self, nome: str, regra: str,
              margem_pp: float = 0.0, limiar_pp: float = 0.0) -> Resultado:
        """Roda uma regra: segurar, selic, fixa, fixa_reancora ou movel."""
        res = Resultado(nome=nome)
        pos: Posicao | None = None
        ancora_pp: float | None = None  # taxa contratada de referência
        data_anterior: pd.Timestamp | None = None

        for data_np in self.datas:
            data = pd.Timestamp(data_np)
            # Custódia diária sobre a quantidade detida.
            if pos is not None and data_anterior is not None \
                    and self.com_custos:
                dt = (data - data_anterior).days
                fracao = 1.0 - (1.0 - CUSTODIA_AA) ** (dt / 365.25)
                res.custodia_total += pos.quantidade * fracao \
                    * pos.ultimo_pu_venda
                pos.quantidade *= (1.0 - fracao)
            data_anterior = data

            # Vencimento do prefixado: resgate a R$ 1.000.
            if pos is not None and pos.tipo == "PRE" \
                    and data >= pos.vencimento:
                caixa = self.vender(pos, data, res, "vencimento", pu=1000.0)
                pos = None
                if regra == "segurar":
                    alvo = self.alvo_prefixado(data)
                    if alvo is not None:
                        pos = self.comprar("PRE", alvo, caixa, data)
                else:
                    alvo = self.alvo_selic(data)
                    if alvo is not None:
                        pos = self.comprar("SELIC", alvo, caixa, data)

            # Rolagem do Selic perto do vencimento.
            if pos is not None and pos.tipo == "SELIC" \
                    and (pos.vencimento - data).days < 90:
                caixa = self.vender(pos, data, res, "rolagem_selic")
                alvo = self.alvo_selic(data)
                pos = self.comprar("SELIC", alvo, caixa, data) \
                    if alvo is not None else None

            # Entrada inicial.
            if pos is None and not res.datas:
                if regra in ("segurar", "fixa", "fixa_reancora"):
                    alvo = self.alvo_prefixado(data)
                    pos = self.comprar("PRE", alvo, CAPITAL, data)
                    ancora_pp = float(alvo["Taxa Compra Manha"])
                else:
                    alvo = self.alvo_selic(data)
                    pos = self.comprar("SELIC", alvo, CAPITAL, data)

            # Sinais de giro (só depois do primeiro dia).
            if pos is not None and res.datas:
                if pos.tipo == "PRE" and regra in (
                        "fixa", "fixa_reancora", "movel"):
                    linha = self.linha("PRE", pos.vencimento, data)
                    if linha is not None:
                        teto = (ancora_pp - margem_pp) if regra != "movel" \
                            else (limiar_pp - 1.0)
                        if float(linha["Taxa Venda Manha"]) <= teto:
                            caixa = self.vender(pos, data, res,
                                                "venda_acima_da_linha")
                            alvo = self.alvo_selic(data)
                            pos = self.comprar("SELIC", alvo, caixa, data) \
                                if alvo is not None else None
                elif pos.tipo == "SELIC" and regra in (
                        "fixa", "fixa_reancora", "movel"):
                    alvo = self.alvo_prefixado(data)
                    if alvo is not None:
                        piso = (ancora_pp + margem_pp) \
                            if regra != "movel" else limiar_pp
                        if float(alvo["Taxa Compra Manha"]) >= piso:
                            caixa = self.vender(pos, data, res,
                                                "compra_abaixo_da_linha")
                            pos = self.comprar("PRE", alvo, caixa, data)
                            if regra == "fixa_reancora":
                                ancora_pp = float(alvo["Taxa Compra Manha"])

            # Marcação diária a PU de venda, líquida do IR provisionado.
            if pos is not None:
                linha = self.linha(pos.tipo, pos.vencimento, data)
                if linha is not None:
                    pos.ultimo_pu_venda = self.pu_venda(linha)
                bruto = pos.quantidade * pos.ultimo_pu_venda
                provisao = 0.0
                if self.com_custos and bruto > pos.custo_total:
                    dias = (data - pos.data_compra).days
                    provisao = (bruto - pos.custo_total) \
                        * aliquota_ir(dias)
                res.datas.append(data)
                res.patrimonio.append(bruto - provisao)
                res.em_prefixado.append(pos.tipo == "PRE")

        # Liquidação final a PU de venda, com IR: CAGR realizável.
        ultima = res.datas[-1]
        res.patrimonio_final_liquidado = self.vender(
            pos, ultima, res, "liquidacao_final")
        res.patrimonio[-1] = res.patrimonio_final_liquidado
        return res


def cagr_encadeado(datas: list[pd.Timestamp], valores: list[float],
                   mascara_intervalo) -> float:
    """CAGR geométrico encadeando só os intervalos aceitos pela máscara."""
    fator, dias = 1.0, 0
    for i in range(1, len(datas)):
        if mascara_intervalo(datas[i - 1], datas[i]):
            fator *= valores[i] / valores[i - 1]
            dias += (datas[i] - datas[i - 1]).days
    if dias == 0:
        return float("nan")
    return fator ** (365.25 / dias) - 1.0


def metricas(res: Resultado) -> dict:
    """Métricas da mesma régua: CAGR geométrico e excesso em p.p."""
    datas, valores = res.datas, res.patrimonio
    anos = (datas[-1] - datas[0]).days / 365.25
    cagr = (valores[-1] / CAPITAL) ** (1.0 / anos) - 1.0
    serie = pd.Series(valores, index=pd.DatetimeIndex(datas))
    retornos = serie.pct_change().dropna()
    drawdown = float((serie / serie.cummax() - 1.0).min())
    giros = sum(1 for t in res.trades
                if t["motivo"] == "venda_acima_da_linha")
    return {
        "estrategia": res.nome,
        "patrimonio_final": round(valores[-1], 2),
        "cagr_pct": round(100 * cagr, 2),
        "cagr_sem_alta_2021_2022_pct": round(100 * cagr_encadeado(
            datas, valores,
            lambda a, b: not (JANELA_ALTA[0] <= b <= JANELA_ALTA[1])), 2),
        "cagr_2010_2019_pct": round(100 * cagr_encadeado(
            datas, valores, lambda a, b: b < pd.Timestamp("2020-01-01")), 2),
        "cagr_2020_em_diante_pct": round(100 * cagr_encadeado(
            datas, valores, lambda a, b: a >= pd.Timestamp("2020-01-01")), 2),
        "drawdown_max_pct": round(100 * drawdown, 2),
        "vol_anual_pct": round(
            100 * float(retornos.std() * np.sqrt(252)), 2),
        "giros_venda_prefixado": giros,
        "tempo_em_prefixado_pct": round(
            100 * float(np.mean(res.em_prefixado)), 1),
        "ir_total": round(res.ir_total, 2),
        "custodia_total_aprox": round(res.custodia_total, 2),
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inicio", default=str(INICIO.date()),
                        help="data inicial AAAA-MM-DD (robustez)")
    parser.add_argument("--sufixo", default="",
                        help="sufixo dos CSVs de saída (robustez)")
    args = parser.parse_args()
    df = carregar_dados(pd.Timestamp(args.inicio))
    print(f"Dados: {len(df)} linhas, {df['Data Base'].min().date()} a "
          f"{df['Data Base'].max().date()}")
    sim = Simulador(df, com_custos=True)
    sim_sem = Simulador(df, com_custos=False)

    resultados = [
        sim.rodar("segurar_rolando", "segurar"),
        sim.rodar("selic", "selic"),
    ]
    for margem in (0.0, 0.5, 1.0, 2.0):
        rotulo = str(margem).replace(".", "_")
        resultados.append(sim.rodar(f"fixa_margem_{rotulo}", "fixa",
                                    margem_pp=margem))
        resultados.append(sim.rodar(f"fixa_reancora_margem_{rotulo}",
                                    "fixa_reancora", margem_pp=margem))
    for limiar in (8.0, 10.0, 12.0, 14.0):
        resultados.append(sim.rodar(f"movel_limiar_{int(limiar)}", "movel",
                                    limiar_pp=limiar))
    resultados.append(sim_sem.rodar("segurar_rolando_sem_custos",
                                    "segurar"))
    resultados.append(sim_sem.rodar("selic_sem_custos", "selic"))
    resultados.append(sim_sem.rodar("fixa_reancora_margem_1_0_sem_custos",
                                    "fixa_reancora", margem_pp=1.0))
    resultados.append(sim_sem.rodar("movel_limiar_12_sem_custos", "movel",
                                    limiar_pp=12.0))

    tabela = pd.DataFrame([metricas(r) for r in resultados])
    base_segurar = float(tabela.loc[
        tabela["estrategia"] == "segurar_rolando", "cagr_pct"].iloc[0])
    base_selic = float(tabela.loc[
        tabela["estrategia"] == "selic", "cagr_pct"].iloc[0])
    tabela["excesso_vs_segurar_pp"] = (
        tabela["cagr_pct"] - base_segurar).round(2)
    tabela["excesso_vs_selic_pp"] = (
        tabela["cagr_pct"] - base_selic).round(2)

    pasta = Path(__file__).parent
    tabela.to_csv(
        pasta / f"tesouro_linha_acumulacao_resultado{args.sufixo}.csv",
        index=False)
    pd.DataFrame([t for r in resultados for t in r.trades]).to_csv(
        pasta / f"tesouro_linha_acumulacao_trades{args.sufixo}.csv",
        index=False)
    curvas = pd.DataFrame({"data": resultados[0].datas})
    for r in resultados:
        curvas[r.nome] = r.patrimonio
    curvas.to_csv(
        pasta / f"tesouro_linha_acumulacao_curvas{args.sufixo}.csv",
        index=False)
    pd.set_option("display.width", 250)
    print(tabela.to_string(index=False))


if __name__ == "__main__":
    main()
