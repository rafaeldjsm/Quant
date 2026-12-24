"""Estabilidade temporal da eleição do múltiplo e fator tamanho/liquidez.

Continuação direta de `feature_selection_ivest_documentado.ipynb`
(16/12/2026), que terminou com duas perguntas abertas:

1. A eleição é instável só entre 2019-2022 e o painel completo, ou
   muda de forma sistemática em janelas móveis?
2. `log_receita` e `log_liquidez` (correlação residualizada de 0,76,
   coeficientes grandes de sinais opostos) funcionam melhor como um
   único fator?

Desenho, sem mudar a régua da rodada anterior:

- Mesma base: `painel_cvm_eleicao.csv` (399 empresa-ano, cortes de
  abril de 2019 a 2026, alvo `earnings_yield` = EBIT/EV, candidatas
  sem preço/valor de mercado na composição).
- Mesma residualização: média do ano removida antes; `eleger()`
  remove também a média do setor dentro de cada janela.
- Janelas móveis de 4 anos (2019-2022 ... 2023-2026), eleição
  completa de 12 métodos em cada uma, k=5. A leitura é a trajetória
  dos votos e a sobreposição do top 5 entre janelas consecutivas
  (Jaccard), não um p-valor: janelas vizinhas compartilham 3 dos 4
  anos, então alguma persistência é mecânica.
- Fator único: média dos escores-z de `log_receita` e `log_liquidez`
  residualizados (pesos iguais; com correlação de 0,76, o primeiro
  componente principal é quase essa média — o script confere).
  O fator entra (a) como candidata no lugar das duas, na eleição do
  painel completo e na do treino 2019-2022; (b) em regressões com
  efeitos fixos de setor e ano, comparando top 5 original, top 5 com
  fator, só receita, só liquidez e nenhuma das duas; (c) na validação
  temporal 2019-2022 -> 2023-2026, com médias/desvios do fator
  estimados só no treino.

Limitações herdadas: universo atual de papéis (sobrevivência
residual), setor grosseiro da brapi, empresa repetida entre anos e
`div_liq_ebit` parcialmente mecânica (dívida líquida entra no EV).
Nada aqui é sinal de retorno: o alvo continua sendo o preço
contemporâneo, não o retorno futuro.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.decomposition import PCA
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from exemplo_valor_acao import eleger, residualizar_por_setor

PASTA = Path(__file__).parent
ALVO = "earnings_yield"  # EBIT/EV
CANDIDATAS = [
    "roc", "roe", "mrg_ebit", "mrg_liq", "div_liq_ebit",
    "cresc_receita", "log_receita", "log_liquidez",
    "patrimonio_ativo_circ",
]
FATOR = "fator_tamanho_liquidez"
CANDIDATAS_FATOR = [c for c in CANDIDATAS
                    if c not in ("log_receita", "log_liquidez")] + [FATOR]


def carregar_painel() -> pd.DataFrame:
    """Painel com a média de cada ano removida de alvo e candidatas."""
    painel = pd.read_csv(PASTA / "painel_cvm_eleicao.csv")
    painel_ano = painel.copy()
    for coluna in [ALVO] + CANDIDATAS:
        painel_ano[coluna] = (
            painel[coluna]
            - painel.groupby("ano")[coluna].transform("mean")
        )
    return painel_ano


def adicionar_fator(dados: pd.DataFrame,
                    referencia: pd.DataFrame | None = None) -> pd.DataFrame:
    """Acrescenta o fator como média dos escores-z das duas variáveis.

    `referencia` fixa média/desvio de padronização: na validação
    temporal ela é o treino, para o teste não vazar para o fator.
    As colunas de entrada já devem estar residualizadas por ano e
    setor (é nessa escala que a correlação de 0,76 foi medida).
    """
    base = dados if referencia is None else referencia
    saida = dados.copy()
    escores = []
    for coluna in ("log_receita", "log_liquidez"):
        escores.append((dados[coluna] - base[coluna].mean())
                       / base[coluna].std())
    saida[FATOR] = (escores[0] + escores[1]) / 2
    return saida


def eleicao_janelas_moveis(painel_ano: pd.DataFrame) -> pd.DataFrame:
    """Eleição completa em janelas móveis de 4 anos; devolve os votos."""
    votos: dict[str, pd.Series] = {}
    for inicio in range(2019, 2024):
        janela = painel_ano[painel_ano["ano"].between(inicio, inicio + 3)]
        tabela = eleger(janela, ALVO, CANDIDATAS, k=5)
        rotulo = f"{inicio}-{inicio + 3}"
        votos[rotulo] = tabela["votos"]
        print(f"\nJanela {rotulo} ({len(janela)} empresa-ano) — top 5: "
              f"{list(tabela.index[:5])}")
        print(tabela[["votos", "consenso", "estabilidade"]]
              .round(2).to_string())
    matriz = pd.DataFrame(votos).reindex(CANDIDATAS)
    print("\nVotos por janela:")
    print(matriz.to_string())

    # Sobreposição do top 5 entre janelas vizinhas (Jaccard) e
    # correlação de postos dos votos: persistência além do esperado
    # pelo compartilhamento de 3 dos 4 anos seria sinal de estrutura.
    tops = {rotulo: set(matriz[rotulo].nlargest(5).index)
            for rotulo in matriz.columns}
    rotulos = list(matriz.columns)
    for anterior, atual in zip(rotulos, rotulos[1:]):
        jaccard = (len(tops[anterior] & tops[atual])
                   / len(tops[anterior] | tops[atual]))
        rho = matriz[anterior].corr(matriz[atual], method="spearman")
        print(f"{anterior} -> {atual}: Jaccard top5 = {jaccard:.2f} | "
              f"correlação de postos dos votos = {rho:.2f}")
    print("\nFrequência no top 5 das 5 janelas:")
    frequencia = pd.Series(
        {variavel: sum(variavel in tops[r] for r in rotulos)
         for variavel in CANDIDATAS}).sort_values(ascending=False)
    print(frequencia.to_string())
    return matriz


def regressoes_com_fator(painel: pd.DataFrame) -> None:
    """Efeitos fixos de setor e ano: o que muda ao fundir as duas."""
    dados = painel.copy()
    # Fator na escala bruta (média dos escores-z), para a regressão
    # com efeitos fixos fazer a residualização ela mesma.
    dados = adicionar_fator(dados)
    # Contraste: metade da diferença dos escores-z. Se o sinal do par
    # for a diferença (grande mas ilíquida vs. pequena mas líquida) e
    # não o componente comum, é ele — e não o fator — que preserva o R2.
    z_receita = ((dados["log_receita"] - dados["log_receita"].mean())
                 / dados["log_receita"].std())
    z_liquidez = ((dados["log_liquidez"] - dados["log_liquidez"].mean())
                  / dados["log_liquidez"].std())
    dados["contraste_receita_liquidez"] = (z_receita - z_liquidez) / 2
    variaveis_modelo = ["div_liq_ebit", "log_receita", "log_liquidez",
                        FATOR, "contraste_receita_liquidez", "roe", "mrg_ebit"]
    for variavel in variaveis_modelo:
        dados[variavel] = ((dados[variavel] - dados[variavel].mean())
                           / dados[variavel].std())
    modelos = {
        "top5_original": ["div_liq_ebit", "log_receita", "log_liquidez",
                          "roe", "mrg_ebit"],
        "top5_com_fator": ["div_liq_ebit", FATOR, "roe", "mrg_ebit"],
        "top5_com_contraste": ["div_liq_ebit", "contraste_receita_liquidez",
                               "roe", "mrg_ebit"],
        "so_receita": ["div_liq_ebit", "log_receita", "roe", "mrg_ebit"],
        "so_liquidez": ["div_liq_ebit", "log_liquidez", "roe", "mrg_ebit"],
        "sem_tamanho_liquidez": ["div_liq_ebit", "roe", "mrg_ebit"],
    }
    for nome, variaveis in modelos.items():
        formula = ALVO + " ~ " + " + ".join(variaveis) + " + C(setor) + C(ano)"
        modelo = smf.ols(formula, dados).fit(
            cov_type="cluster", cov_kwds={"groups": dados["CD_CVM"]})
        print(f"\n{nome}: R2={modelo.rsquared:.3f} | "
              f"R2 ajustado={modelo.rsquared_adj:.3f}")
        resumo = pd.DataFrame({
            "coef_pontos_percentuais": modelo.params[variaveis] * 100,
            "p_valor": modelo.pvalues[variaveis],
        })
        print(resumo.round(4).to_string())


def eleicao_e_validacao_com_fator(painel_ano: pd.DataFrame) -> None:
    """Fator como candidata e validação temporal sem vazamento."""
    relativos = residualizar_por_setor(painel_ano, [ALVO] + CANDIDATAS)
    relativos = adicionar_fator(relativos)

    # Confere a justificativa dos pesos iguais: com correlação alta, o
    # primeiro componente principal deve ser quase a média simples.
    par = relativos[["log_receita", "log_liquidez"]]
    par_z = (par - par.mean()) / par.std()
    pca = PCA(n_components=2).fit(par_z)
    print(f"\nPCA do par: PC1 explica {pca.explained_variance_ratio_[0]:.1%} "
          f"da variância, cargas {np.round(pca.components_[0], 3)}")
    print("Correlação fator x PC1:",
          round(float(np.corrcoef(relativos[FATOR],
                                  pca.transform(par_z)[:, 0])[0, 1]), 4))

    tabela = eleger(relativos, ALVO, CANDIDATAS_FATOR, k=5,
                    dentro_do_setor=False)
    print(f"\nEleição com fator (painel completo) — top 5: "
          f"{list(tabela.index[:5])}")
    print(tabela[["votos", "consenso", "estabilidade"]].round(2).to_string())

    # Treino e teste residualizados separadamente: a média setorial do
    # treino não pode usar anos do teste (o notebook residualizava o
    # painel inteiro antes de dividir; aqui a régua fica mais honesta,
    # por isso os R2 de referência são recalculados, não copiados).
    treino_bruto = painel_ano[painel_ano["ano"] <= 2022]
    teste_bruto = painel_ano[painel_ano["ano"] >= 2023]
    treino = adicionar_fator(
        residualizar_por_setor(treino_bruto, [ALVO] + CANDIDATAS))
    teste = adicionar_fator(
        residualizar_por_setor(teste_bruto, [ALVO] + CANDIDATAS),
        referencia=treino)
    for dados in (treino, teste):
        dados["contraste_receita_liquidez"] = (
            (dados["log_receita"] - treino["log_receita"].mean())
            / treino["log_receita"].std()
            - (dados["log_liquidez"] - treino["log_liquidez"].mean())
            / treino["log_liquidez"].std()) / 2

    votos_treino = eleger(treino, ALVO, CANDIDATAS_FATOR, k=5,
                          dentro_do_setor=False)
    print(f"\nEleição com fator (treino 2019-2022) — top 5: "
          f"{list(votos_treino.index[:5])}")
    print(votos_treino[["votos", "consenso", "estabilidade"]]
          .round(2).to_string())

    def avaliar(nome: str, variaveis: list[str]) -> None:
        modelo = make_pipeline(StandardScaler(), LinearRegression())
        modelo.fit(treino[variaveis], treino[ALVO])
        predicao = modelo.predict(teste[variaveis])
        print(f"{nome}: R2 teste={r2_score(teste[ALVO], predicao):.3f} | "
              f"MAE={mean_absolute_error(teste[ALVO], predicao) * 100:.2f} "
              f"p.p. | R2 treino={modelo.score(treino[variaveis], treino[ALVO]):.3f}")

    # Conjuntos fixos isolam o efeito de fundir o par, sem confundir
    # com mudança de seleção: top 5 do treino da rodada anterior, o
    # mesmo com fator no lugar do par, e o mesmo com o contraste.
    print("\nValidação temporal 2019-2022 -> 2023-2026:")
    avaliar("top5 do treino (par separado)",
            ["roe", "mrg_liq", "patrimonio_ativo_circ",
             "log_receita", "log_liquidez"])
    avaliar("top5 do treino com fator",
            ["roe", "mrg_liq", "patrimonio_ativo_circ", FATOR])
    avaliar("top5 do treino com contraste",
            ["roe", "mrg_liq", "patrimonio_ativo_circ",
             "contraste_receita_liquidez"])
    avaliar("top5 eleito com fator", list(votos_treino.index[:5]))
    avaliar("todas com fator (OLS)", CANDIDATAS_FATOR)


if __name__ == "__main__":
    painel_ano = carregar_painel()
    print(f"{len(painel_ano)} empresa-ano | "
          f"{painel_ano['CD_CVM'].nunique()} empresas | "
          f"anos {painel_ano['ano'].min()}-{painel_ano['ano'].max()}")

    matriz_votos = eleicao_janelas_moveis(painel_ano)
    matriz_votos.to_csv(PASTA / "eleicao_janelas_moveis_votos.csv")

    # Regressões usam o painel bruto (efeitos fixos residualizam);
    # recarrega sem a remoção da média anual.
    regressoes_com_fator(pd.read_csv(PASTA / "painel_cvm_eleicao.csv"))
    eleicao_e_validacao_com_fator(painel_ano)
