"""Eleição do múltiplo com dados reais point-in-time da CVM.

Pergunta: o que explica o mercado pagar mais ou menos por unidade de
EBIT? Alvo = earnings_yield (EBIT/EV) — alto significa ação "barata"
em relação ao EBIT; baixo, "cara".

Base: reaproveita a infraestrutura do backtest da Fórmula Mágica
(magic_backtest_cvm.py): DFP versão 1 recebida antes de 15 de abril de
cada ano, financeiras fora, uma classe por empresa, liquidez > R$ 1 mi.
Empilha os cortes anuais de 2019 a 2026 (empresa-ano) e residualiza
alvo e candidatas por setor E por ano, para a eleição enxergar só a
variação dentro do setor no mesmo ano — sem isso, o ciclo de juros
domina o múltiplo e a eleição elege o calendário.

Candidatas: só variáveis SEM valor de mercado/preço na composição
(roc, roe, margens, alavancagem, crescimento, tamanho, liquidez).
Incluir P/L ou P/VP como candidata para explicar EBIT/EV seria
vazamento disfarçado: os dois lados contêm o preço.

Limitações: universo da lista atual de papéis (sobrevivência residual);
setor da brapi é grosseiro; empresa-ano repetida não é observação
independente — por isso a leitura é consenso/estabilidade, não p-valor.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

LAB = Path.home() / "workspace/your_files/backtest-lab"
sys.path.insert(0, str(LAB))
sys.path.insert(0, str(Path(__file__).parent))

from magic_backtest_cvm import baixar_precos, extrair_dfp, mapa_tickers, montar_universo  # noqa: E402
from exemplo_valor_acao import eleger, setor_importa  # noqa: E402
from crescimento_exponencial import COLUNAS_CRESCIMENTO, adicionar_crescimentos  # noqa: E402

CANDIDATAS = ["roc", "roe", "mrg_ebit", "mrg_liq", "div_liq_ebit",
              "cresc_receita", "log_receita", "log_liquidez",
              "patrimonio_ativo_circ"] + COLUNAS_CRESCIMENTO
ALVO = "earnings_yield"


def montar_painel(anos=range(2019, 2027)) -> pd.DataFrame:
    """Cortes anuais de abril empilhados, com crescimento vs. DFP anterior."""
    mapa = mapa_tickers()
    fechamento, _, volume = baixar_precos(sorted(mapa["stock"].unique()))
    cortes = []
    for ano in anos:
        universo = montar_universo(pd.Timestamp(f"{ano}-04-15"),
                                   extrair_dfp(ano - 1), mapa,
                                   fechamento, volume)
        anterior = extrair_dfp(ano - 2)[["CD_CVM", "receita"]].rename(
            columns={"receita": "receita_ant"})
        universo = universo.merge(anterior, on="CD_CVM", how="left")
        universo["ano"] = ano
        cortes.append(universo)
        print(f"{ano}: {len(universo)} empresas")
    painel = pd.concat(cortes, ignore_index=True)

    painel["div_liq_ebit"] = ((painel["divida_bruta"] - painel["caixa_total"])
                              / painel["ebit"])
    painel["cresc_receita"] = painel["receita"] / painel["receita_ant"] - 1
    painel["log_receita"] = np.log(painel["receita"].clip(lower=1))
    painel["log_liquidez"] = np.log(painel["liquidez"].clip(lower=1))
    painel["patrimonio_ativo_circ"] = (painel["patrimonio"]
                                       / painel["ativo_circ"])
    painel = painel.rename(columns={"sector": "setor"})
    # Crescimento médio de receita e lucro por regressão exponencial
    # de 5 DFPs, com versão penalizada por quedas intermediárias.
    painel = adicionar_crescimentos(painel)

    # earnings yield acima de 100% é artefato de EV quase zero
    # (empresa em distress), não "barateza": sai da eleição
    painel = painel[painel[ALVO] <= 1.0]
    # winsoriza alvo e candidatas no painel inteiro (percentis 1/99):
    # indicador fundamentalista tem cauda brutal e um outlier elege
    # variável sozinho; por ano, com ~50 empresas, o percentil 99
    # é quase o máximo e não protege nada
    for coluna in [ALVO] + CANDIDATAS:
        painel[coluna] = painel[coluna].clip(
            lower=painel[coluna].quantile(0.01),
            upper=painel[coluna].quantile(0.99))
    return painel.dropna(subset=[ALVO] + CANDIDATAS)


if __name__ == "__main__":
    painel = montar_painel()
    print(f"\nPainel: {len(painel)} empresa-ano, "
          f"{painel['CD_CVM'].nunique()} empresas, "
          f"{painel['setor'].nunique()} setores")
    print(painel.groupby("setor")[ALVO].agg(["count", "median"]).round(3))

    print("\nSetor importa para o earnings yield?",
          {k: round(float(v), 4) for k, v in
           setor_importa(painel, ALVO, CANDIDATAS).items()})

    # residualiza por ano antes; eleger() residualiza por setor
    painel_ano = painel.copy()
    for coluna in [ALVO] + CANDIDATAS:
        painel_ano[coluna] = (painel[coluna]
                              - painel.groupby("ano")[coluna].transform("mean"))
    tabela = eleger(painel_ano, ALVO, CANDIDATAS, k=5)
    print("\nEleição dentro do setor e do ano (alvo: EBIT/EV):")
    print(tabela[["votos", "consenso", "escore", "estabilidade"]].round(2))
    tabela.to_csv(Path(__file__).parent / "eleicao_multiplo_resultado.csv")
    painel.to_csv(Path(__file__).parent / "painel_cvm_eleicao.csv", index=False)
