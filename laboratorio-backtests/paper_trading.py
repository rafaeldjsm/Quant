"""Paper trading fictício, combinado com Rafael em 18/12/2026.

DESENHO VIGENTE desde 01/01/2027 (decisão de Rafael em
30/12/2026, PROTOCOLO_PAPER_DESCASAMENTO_2027.md): descasamento
preço-lucro, corte anual de janeiro, principal top 10
equiponderado (AXIA3, YDUQ3, MOTV3, HAPV3, RIAA3, DASA3, RAIL3,
RADL3, NATU3, VULC3) e agressiva top 5 equiponderado (os cinco
primeiros), capital fictício de R$ 100 mil por carteira, custo
de 10 bps por ponta, caixa a 10%/ano, proventos líquidos na
data-ex, rebalanceamento anual no corte de janeiro, sem timing
nem troca discricionária. Montagem inicial em 01/01/2027
(feriado) pelos fechamentos de 30/12/2026, declarada em
transicao_paper_descasamento_2027-01-01.md; estado/histórico da
principal em paper_trading_estado.json/paper_trading_historico.csv
e da agressiva em paper_agressiva_estado.json/
paper_agressiva_historico.csv. O paper consenso 2/3 anterior foi
encerrado e arquivado (paper_consenso_*_arquivado_2026-12-30.*,
fechamento_paper_2026.md) e o pré-registro do consenso ficou
interrompido por decisão do dono. Os parágrafos abaixo registram
os desenhos anteriores como histórico — não são a regra atual.

Desenho de 28/12/2026 a 30/12/2026 (decisão de Rafael, adoção
antecipada do consenso pré-registrado): consenso 2 de 3 (decisão de Rafael, adoção
antecipada do consenso pré-registrado): do corte
de abril/2026 — papéis no top 10 de ao menos 2 das três
estratégias (descasamento preço-lucro por taxa suavizada, GB
evoluído log(EV), GB log(valor de mercado) sem corte),
equiponderados, vaga de 1/n por papel (n=7, cerca de 14,29%),
exposição total, SEM filtro técnico/logística. Composição:
ALLD3, RIAA3, CASH3, HAPV3 (3 votos), MGLU3, CSED3, TASA4
(2 votos); escores, ranks e votos em
consenso_corte2026_escores.csv (script consenso_corte2026.py).
Transição local executada em 28/12/2026 aos preços de fechamento
de 23/12/2026 (28/12 ainda sem fechamento na hora da rodada,
declarado): vendas de POSI3, LJQQ3 e AUAU3 antes das compras de
completar a vaga dos 7 mantidos, custo de 10 bps por operação,
caixa residual zero; detalhe em
transicao_paper_consenso_2026-12-28.md. A ADVFN não foi alterada
nesta rodada local. O critério de sucesso do pré-registro
(PREREGISTRO_CONSENSO_2027.md) segue o mesmo; a adoção no paper
é antecipada e não substitui o corte de 15/04/2027. Os
parágrafos abaixo registram os desenhos anteriores (GB log(EV)
top 10 desde 22/12/2026 e, antes, desconto de equity +
logística) e suas correções, como histórico — não são a regra
atual.

Desenho de 22/12/2026 a 27/12/2026 (decisão de Rafael): top 10
por desconto percentual de EV do GB evoluído
(GB+DY+dívida bruta/patrimônio), vaga de 10% por papel, exposição
total, SEM filtro técnico/logística. Seleção: ALLD3, RIAA3, CASH3,
LJQQ3, HAPV3, AUAU3, POSI3, CSED3, TASA4, MGLU3. A transição já
foi executada na ADVFN (Paper_Trade) na madrugada de 23/12/2026;
a transição do paper local na rodada seguinte é acerto atrasado e
não deve ser replicada na ADVFN.

Carteira fictícia de R$ 100 mil a partir de 21/12/2026: top 10 do
Gradient Boosting log(EV) do corte de abril/2026, vaga de 10% por
papel, exposição modulada pelo sinal diário da regressão logística
(entra prob >= 0,55, sai < 0,45), caixa a 10%/ano, custo de 10 bps
por operação. Estado em paper_trading_estado.json; histórico em
paper_trading_historico.csv. Sem dinheiro real.

Correção de 18/12/2026 (antes da estreia): a primeira versão reusava
``walk_forward_ml``, cuja tabela de probabilidades termina onde o
rótulo futuro ainda não é conhecido (últimos 5 pregões fora, e o fold
anual parcial descartado). Para operar ao vivo isso daria sinal
defasado em uma semana. Aqui os folds anuais walk-forward são os
mesmos do backtest, mas o fold corrente é estendido até o pregão mais
recente (features são conhecidas; só o rótulo é futuro), e a
hysteresis roda sobre a sequência inteira de probabilidades, como no
backtest. Conferido em 18/12/2026: 9 sinais positivos e JSLG3
negativo, igual ao combinado. Também há trava de data de início e
idempotência por pregão: rodar antes de 21/12/2026 ou duas vezes no
mesmo pregão não opera.

Correção de 20/12/2026 (antes da estreia, aprovada por Rafael): as
vendas da rodada são processadas antes das compras. Na versão
anterior, compras e vendas seguiam a ordem da lista TOP10, então
numa troca no mesmo pregão a entrada podia ficar limitada ao caixa
antigo (subdimensionada para sempre, pois posição aberta não é
completada) só porque o ticker que entra vinha antes do que sai.
Com vendas primeiro, a vaga nova é 10% do patrimônio atual, limitada
apenas pelo caixa depois das saídas da rodada.

Verificação de proventos, pedida por Rafael em 20/12/2026: cada
rodada confere datas-com/ex anunciadas das 10 empresas e sinaliza
eventos próximos no retorno e no histórico, para uma queda ex-provento
não ser lida como sinal do modelo. As features usam preços ajustados
(``auto_adjust=True``), que já neutralizam a queda mecânica da data-ex
no sinal; o alerta é de leitura e de registro, não muda a regra.
Eventos anunciados conhecidos ficam em ``PROVENTOS_ANUNCIADOS``
(atualizar a cada anúncio; conferido em 20/12/2026: JSLG3 data-com
23/12/2026, ex 28/12, JCP bruto de R$ 0,3633; ALLD3 data-com
08/01/2027, ex 11/01, JCP bruto de R$ 0,4689; nenhum outro top 10 com
data-com anunciada na semana do Natal nas fontes consultadas).
Decisão de Rafael em 20/12/2026: creditar o provento LÍQUIDO no
caixa na data-ex, como cairia para pessoa física (JCP com IR retido
na fonte de 17,5% desde 2026; dividendo sem retenção nesta
contabilização). O crédito na data-ex é apropriação contábil para o
patrimônio não cair sem contrapartida; o pagamento real pode ser
meses depois. Direito registrado pela posição ao fim da data-com,
mesmo se o papel for vendido antes da data-ex.

Proteção de 21/12/2026 (antes da estreia): papel sem histórico
suficiente para o treino mínimo de 3 anos (caso da BRST3, cuja
série no yfinance começa em 16/01/2025) gera série de
probabilidades vazia. No backtest vetorizado isso virava
``fillna(0)``, caixa, silenciosamente; aqui, a consulta pontual
do último valor levantava ``IndexError`` e derrubaria a rodada
inteira. Agora ``sinal_atual`` retorna sinal 0 (caixa, fiel ao
backtest) e probabilidade NaN (ausente, não zero) nesse caso.
Rafael aprovou em 21/12/2026 trocar a BRST3 pela HBOR3 (12ª do
corte, pois a 11ª, AUAU3, também não tem histórico); a proteção
fica para nenhum papel futuro derrubar a rodada por falta de sinal.

Correção de 21/12/2026 (decisão de Rafael, após auditoria de
saltos): a série da RAIZ55 no yfinance emenda três regimes sem
ajustar a troca RAIZ4 -> RAIZ55 com fator de cotação de 100 ações
em 03/11/2026, gerando retornos artificiais de +3.511% em
03/11/2026 e +118% em 09/11/2026 que contaminam as features.
``corrigir_emenda_raiz55`` reconstrói o preço por ação só para o
cálculo do sinal; preço de execução, marcação e P&L seguem na
convenção original por 100, sem alteração. Detalhe em
``correcao_raiz55_2026-12-21.md``. As outras emendas detectadas
(UGPA3, DASA3, NATU3) não estão no top 10 e não foram corrigidas
aqui; correção genérica automática foi descartada por risco de
"corrigir" fato real.

Ajuste de 21/12/2026 às 17:34 (decisão de Rafael, antes da rotina
das 19h20): a auditoria preço x ações do painel de treino
(``auditoria_painel_preco_acoes_2026-12-21.md``) corrigiu a
seleção do corte 2026. O paper passa ao top 10 corrigido do mesmo
seletor (GB+DY+div/patrimônio): ALLD3, HAPV3, RIAA3, POSI3,
CASH3, JALL3, TASA4, LJQQ3, BRAV3, CSED3. Saem RAIZ55, JSLG3 e
HBOR3; entram CASH3, TASA4 e CSED3. A seleção anterior da estreia
(ALLD3, RAIZ55, LJQQ3, HAPV3, JALL3, POSI3, JSLG3, RIAA3, BRAV3,
HBOR3) fica registrada aqui e em
``ajuste_paper_selecoes_corrigidas_2026-12-21.md`` como seleção
corrigida por auditoria, sem reescrever o histórico. Sinais
intradiários de 21/12/2026 dos nomes novos: CSED3 dentro (prob.
0,452), CASH3 fora (0,470), TASA4 fora (0,430); a rotina das
19h20 recalcula com o fechamento e monta as posições.
"""

import json
from pathlib import Path

import pandas as pd
import yfinance as yf
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import numpy as np

from ml_classifier import HORIZON, HURDLE, build_features, hysteresis_signal

PASTA = Path(__file__).parent
ESTADO = PASTA / "paper_trading_estado.json"
HISTORICO = PASTA / "paper_trading_historico.csv"
TOP10 = ["AXIA3", "YDUQ3", "MOTV3", "HAPV3", "RIAA3",
         "DASA3", "RAIL3", "RADL3", "NATU3", "VULC3"]  # descasamento top10 corte jan/2027, decisao Rafael 30/12/2026
AGRESSIVA = TOP10[:5]  # descasamento top5, missao declarada de recuperar a perda antiga
ESTADO_AGRESSIVA = PASTA / "paper_agressiva_estado.json"
HISTORICO_AGRESSIVA = PASTA / "paper_agressiva_historico.csv"
INICIO = pd.Timestamp("2027-01-01")
CAPITAL_INICIAL = 100_000.0
CUSTO = 0.001  # 10 bps por operação
CAIXA_DIA = 1.10 ** (1 / 252) - 1
IR_JCP = 0.175  # retenção na fonte do JCP desde 2026 (pessoa física)

# Proventos anunciados das empresas da seleção (data-com, data-ex, tipo,
# valor bruto por ação). Atualizar a cada anúncio novo; a rotina
# sinaliza eventos com data-ex entre 7 dias antes e 14 dias depois
# da rodada. Conferido em 20/12/2026 nas fontes de mercado/CVM.
PROVENTOS_ANUNCIADOS: dict[str, list[tuple[str, str, str, float]]] = {
    # Conferido em 01/01/2027 no calendário do yfinance dos 10
    # papéis do descasamento: nenhuma data-ex futura anunciada
    # (últimas datas-ex todas em 2026 ou antes). Fonte fraca:
    # atualizar a cada anúncio novo (CVM/mercado) antes da data-com.
    # ALLD3 (JCP ex 11/01/2027) saiu com o encerramento do consenso.
}


def alertas_proventos(hoje: pd.Timestamp) -> list[str]:
    """Eventos de provento próximos, para não ler ex como sinal.

    Janela: data-ex de 7 dias corridos antes até 14 dias depois da
    rodada. Retorna textos prontos para o relatório e o histórico.
    """
    alertas = []
    for ticker, eventos in PROVENTOS_ANUNCIADOS.items():
        for data_com, data_ex, tipo, valor in eventos:
            ex = pd.Timestamp(data_ex)
            if hoje - pd.Timedelta(days=7) <= ex <= hoje + pd.Timedelta(days=14):
                alertas.append(
                    f"{ticker} {tipo} R$ {valor:.4f}/ação, data-com "
                    f"{data_com}, ex {data_ex}")
    return alertas


def valor_liquido(tipo: str, valor_bruto: float) -> float:
    """Provento líquido por ação, como cai para pessoa física."""
    if tipo.upper() == "JCP":
        return valor_bruto * (1 - IR_JCP)
    return valor_bruto


def processar_proventos(estado: dict, hoje: pd.Timestamp) -> list[str]:
    """Registra direito na data-com e credita líquido na data-ex.

    O direito nasce da posição ao fim da data-com e fica guardado em
    ``estado["proventos_a_receber"]``, então vender o papel entre a
    data-com e a data-ex não apaga o crédito. Na data-ex (ou na
    primeira rodada depois dela), o valor líquido entra no caixa e o
    evento sai da lista, sem crédito duplicado.
    """
    a_receber: list[dict] = estado.setdefault("proventos_a_receber", [])
    registrados = {(p["ticker"], p["data_ex"]) for p in a_receber}
    for ticker, eventos in PROVENTOS_ANUNCIADOS.items():
        for data_com, data_ex, tipo, valor in eventos:
            if (pd.Timestamp(data_com) <= hoje < pd.Timestamp(data_ex)
                    and ticker in estado["posicoes"]
                    and (ticker, data_ex) not in registrados):
                a_receber.append({
                    "ticker": ticker, "data_com": data_com,
                    "data_ex": data_ex, "tipo": tipo,
                    "valor_bruto": valor,
                    "quantidade": estado["posicoes"][ticker]})
    notas = []
    restantes = []
    for prov in a_receber:
        if hoje >= pd.Timestamp(prov["data_ex"]):
            liquido = (prov["quantidade"]
                       * valor_liquido(prov["tipo"], prov["valor_bruto"]))
            estado["caixa"] += liquido
            notas.append(
                f"PROVENTO {prov['ticker']} {prov['tipo']} líquido "
                f"R$ {liquido:,.2f} creditado no caixa (ex "
                f"{prov['data_ex']})")
        else:
            restantes.append(prov)
    estado["proventos_a_receber"] = restantes
    return notas


def corrigir_emenda_raiz55(close: pd.Series) -> pd.Series:
    """Preço por ação da RAIZ55, só para features do sinal.

    Regimes da série bruta do yfinance (auditoria de 21/12/2026):
    até 30/10/2026, preço por ação; de 03 a 06/11/2026, cerca de
    metade da cotação por 100; de 09/11/2026 em diante, cotação
    por 100. Normalização: trecho intermediário multiplicado por
    2/100 e trecho final dividido por 100. Não usar para execução
    nem marcação, que seguem na convenção por 100.
    """
    corrigido = close.copy()
    intermediario = (corrigido.index >= "2026-11-03") & (
        corrigido.index <= "2026-11-06")
    final = corrigido.index >= "2026-11-09"
    corrigido.loc[intermediario] = corrigido.loc[intermediario] * 2 / 100
    corrigido.loc[final] = corrigido.loc[final] / 100
    return corrigido


def sinal_atual(close: pd.Series, volume: pd.Series) -> tuple[int, float]:
    """Sinal de hysteresis e probabilidade do pregão mais recente.

    Replica os folds do backtest (treino expansivo, teste de 252
    pregões, purga do horizonte), estendendo o fold corrente às
    linhas de features ainda sem rótulo, para o sinal ser de hoje e
    não da semana passada.
    """
    feats = build_features(close, volume).dropna()
    rotulo = (close.shift(-HORIZON) / close - 1 > HURDLE).astype(float)
    rotulados = feats.join(rotulo.rename("y")).dropna()
    probs = pd.Series(np.nan, index=feats.index)
    inicio_teste = 3 * 252  # min_train_years do walk_forward_ml
    while inicio_teste < len(rotulados):
        treino = rotulados.iloc[:inicio_teste - HORIZON]
        fim = min(inicio_teste + 252, len(rotulados))
        if fim == len(rotulados):  # fold corrente: até hoje
            teste = feats.loc[rotulados.index[inicio_teste]:]
        else:
            teste = rotulados.iloc[inicio_teste:fim]
        modelo = make_pipeline(
            StandardScaler(), LogisticRegression(C=0.1, max_iter=1000))
        modelo.fit(treino[feats.columns], treino["y"])
        probs.loc[teste.index] = modelo.predict_proba(
            teste[feats.columns])[:, 1]
        inicio_teste += 252
    probs = probs.dropna()
    if probs.empty:  # sem historico p/ treino: sinal ausente = caixa, como no backtest
        return 0, float("nan")
    return int(hysteresis_signal(probs).iloc[-1]), float(probs.iloc[-1])


def _estado_inicial() -> dict:
    """Estado zerado da carteira fictícia, antes da estreia."""
    return {"inicio": str(INICIO.date()), "caixa": CAPITAL_INICIAL,
            "posicoes": {}, "ultima_data": None, "bova11_inicio": None}


def _atualizar_carteira(estado_path, historico_path,
                        selecao: list[str], rotulo: str) -> dict:
    """Marca uma carteira (principal ou agressiva) e salva estado.

    Sem timing: posição da seleção sempre ligada. Troca de seleção
    só no corte anual de janeiro, por script de transição datado
    (vendas de quem saiu e compras de quem entrou a vaga 1/n);
    nas rodadas diárias posição aberta não é completada nem
    rebalanceada.
    """
    estado = (json.loads(estado_path.read_text()) if estado_path.exists()
              else _estado_inicial())
    # Inclui posições fora da seleção vigente, para precificar a
    # venda de quem saiu numa troca de seleção.
    tickers = selecao + [t for t in estado["posicoes"] if t not in selecao]
    bruto = yf.download([f"{t}.SA" for t in tickers] + ["BOVA11.SA"],
                        start="2015-01-01", auto_adjust=True,
                        progress=False, threads=True)
    fechamento = bruto["Close"].rename(columns=lambda c: c.replace(".SA", ""))
    volume = bruto["Volume"].rename(columns=lambda c: c.replace(".SA", ""))
    hoje = fechamento["BOVA11"].dropna().index[-1]

    if hoje < INICIO:
        return {"data": str(hoje.date()), "status": "aguardando_inicio",
                "inicio": str(INICIO.date()), "operacoes": ""}
    # Sem fechamento novo (ex.: rodar em 28/12/2026 antes do
    # fechamento, com a transição já datada de 28/12 aos preços de
    # 23/12) não opera nem regride ultima_data/histórico.
    if (estado["ultima_data"]
            and hoje <= pd.Timestamp(estado["ultima_data"])):
        return {"data": str(hoje.date()), "status": "ja_atualizado",
                "ultima_data": estado["ultima_data"], "operacoes": ""}

    operacoes = []
    # Rendimento do caixa desde a última atualização (dias úteis).
    if estado["ultima_data"]:
        dias = len(fechamento.loc[estado["ultima_data"]:]) - 1
        estado["caixa"] *= (1 + CAIXA_DIA) ** max(dias, 0)

    def patrimonio_atual() -> float:
        return estado["caixa"] + sum(
            q * float(fechamento[t].dropna().iloc[-1])
            for t, q in estado["posicoes"].items())

    patrimonio = patrimonio_atual()
    # 1) Sinais de todos os papéis, sem operar ainda.
    sinais: dict[str, tuple[int, float, float]] = {}
    probabilidades = {}
    for ticker in selecao:
        close = fechamento[ticker].dropna()
        # Sinal usa série corrigida na RAIZ55; execução/marcação
        # usam o preço original (close.iloc[-1] abaixo).
        close_sinal = (corrigir_emenda_raiz55(close)
                       if ticker == "RAIZ55" else close)
        # Sem filtro tecnico desde 22/12/2026: posicao sempre ligada.
        sinal, prob = 1, float("nan")
        probabilidades[ticker] = round(prob, 3)
        sinais[ticker] = (sinal, prob, float(close.iloc[-1]))

    # 2) Vendas antes das compras (correção de 20/12/2026): o caixa
    # liberado pelas saídas da rodada financia as entradas da mesma
    # rodada, sem depender da ordem dos tickers na lista selecao.
    for ticker in list(estado["posicoes"]):
        if ticker not in selecao:  # saiu da selecao: vende
            preco = float(fechamento[ticker].dropna().iloc[-1]) if ticker in fechamento else 0
            if preco:
                valor = estado["posicoes"].pop(ticker) * preco
                estado["caixa"] += valor * (1 - CUSTO)
                operacoes.append(f"VENDA {ticker} R$ {valor:,.0f} a {preco:.2f} (saiu da selecao)")
    for ticker in selecao:
        sinal, prob, preco = sinais[ticker]
        if ticker in estado["posicoes"] and not sinal:
            valor = estado["posicoes"].pop(ticker) * preco
            estado["caixa"] += valor * (1 - CUSTO)
            operacoes.append(
                f"VENDA {ticker} R$ {valor:,.0f} a {preco:.2f} "
                f"(prob {prob:.2f})")

    # 3) Compras: vaga equiponderada de 1/n do patrimônio do início
    # da rodada (n = papéis da seleção vigente; descasamento
    # n=10 principal e n=5 agressiva desde 01/01/2027), sem deixar
    # o caixa negativo depois do custo de
    # 10 bps. Posição já aberta não é completada nas rodadas
    # diárias; o completar a vaga dos mantidos foi só a transição
    # de adoção do consenso, registrada à parte.
    for ticker in selecao:
        sinal, prob, preco = sinais[ticker]
        if ticker not in estado["posicoes"] and sinal:
            valor = min(patrimonio / len(selecao),
                        estado["caixa"] / (1 + CUSTO))
            if valor > 100:
                estado["posicoes"][ticker] = valor / preco
                estado["caixa"] -= valor * (1 + CUSTO)
                operacoes.append(
                    f"COMPRA {ticker} R$ {valor:,.0f} a {preco:.2f} "
                    f"(descasamento {rotulo})")

    # 4) Proventos: direito pela posição ao fim da data-com, crédito
    # líquido no caixa na data-ex (decisão de Rafael, 20/12/2026).
    operacoes.extend(processar_proventos(estado, hoje))

    patrimonio = patrimonio_atual()
    bova = float(fechamento["BOVA11"].dropna().iloc[-1])
    if estado["bova11_inicio"] is None:
        estado["bova11_inicio"] = bova
    estado["ultima_data"] = str(hoje.date())
    estado_path.write_text(json.dumps(estado, indent=2))
    alertas = alertas_proventos(hoje)
    linha = {"data": str(hoje.date()), "patrimonio": patrimonio,
             "caixa": estado["caixa"], "posicoes": len(estado["posicoes"]),
             "bova11": bova, "operacoes": "; ".join(operacoes),
             "alertas_proventos": "; ".join(alertas)}
    pd.DataFrame([linha]).to_csv(
        historico_path, mode="a", header=not historico_path.exists(), index=False)
    return {**linha, "status": "atualizado",
            "probabilidades": probabilidades,
            "retorno_%": 100 * (patrimonio / CAPITAL_INICIAL - 1),
            "bova11_%": 100 * (bova / estado["bova11_inicio"] - 1)}


def atualizar() -> dict:
    """Atualiza principal top10 e agressiva top5 do descasamento."""
    return {
        "principal": _atualizar_carteira(
            ESTADO, HISTORICO, TOP10, "principal top10"),
        "agressiva": _atualizar_carteira(
            ESTADO_AGRESSIVA, HISTORICO_AGRESSIVA, AGRESSIVA,
            "agressiva top5"),
    }


if __name__ == "__main__":
    print(atualizar())
