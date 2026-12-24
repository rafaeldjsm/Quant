"""Como usar o sistema de votos para achar as variáveis relevantes
na determinação do valor de uma ação.

Desenho recomendado (três eleições, três perguntas diferentes):

1. ELEIÇÃO DO TAMANHO — alvo = log(valor de mercado).
   Pergunta: "o que explica uma empresa valer mais que outra?"
   Resposta esperada: variáveis de escala (receita, lucro, patrimônio).
   Útil como sanidade, pouco útil para investir: empresa grande vale
   mais, tautologia. O log é essencial — valor de mercado em nível é
   dominado por meia dúzia de gigantes e qualquer regressão vira
   "explicar Petrobras e Vale".

2. ELEIÇÃO DO PREÇO RELATIVO — alvo = múltiplo invertido
   (EBIT/EV, lucro/preço, patrimônio/preço) ou o próprio múltiplo.
   Pergunta: "o que o mercado paga por unidade de fundamento, e o que
   explica pagar mais por uma empresa que por outra?"
   É aqui que qualidade (ROIC, margem, crescimento) deve aparecer.
   Cuidado com vazamento: se o alvo é lucro/preço, lucro e preço não
   podem ser candidatas; idem para qualquer variável que contenha o
   valor de mercado na composição (foi o cuidado que já existia
   no scrap23_fund ao retirar essas features).

3. ELEIÇÃO DO RETORNO FUTURO — alvo = retorno dos próximos 12 meses.
   Pergunta: "o que prevê retorno?", que é diferente de "o que explica
   preço". Exige dados point-in-time (fundamento só depois de publicado)
   e validação temporal. É a eleição do laboratório de backtest.

Setor entra de três formas, em ordem de preferência:
  a) RESIDUALIZAR (within): subtrair a média do setor de y e de cada X
     antes da eleição. A eleição passa a responder "dentro do mesmo
     setor, o que diferencia as empresas?" — sem gastar graus de
     liberdade com 10 dummies votando como candidatas.
  b) DUMMIES FORÇADAS: setor entra sempre no modelo final, mas não
     participa da eleição das demais variáveis.
  c) ELEIÇÕES SEPARADAS por setor: só com n grande por setor; com
     15-30 empresas por setor, a eleição vira ruído.
Antes disso, teste se setor importa: Kruskal-Wallis do alvo entre
setores + R² incremental ao adicionar dummies (função abaixo).

Regras de higiene:
- Uma linha por empresa (uma classe de ação), financeiras separadas:
  para banco, "dívida" e "EBIT" não significam o mesmo.
- Winsorizar indicadores extremos (percentis 1/99) antes de votar.
- A eleição inteira acontece dentro do período de treino; o período
  de teste só avalia o modelo final com as variáveis eleitas.
- Consenso alto + estabilidade bootstrap alta = variável relevante.
  Consenso alto só de métodos correlacionados = bloco, desconfie.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import cross_val_score

from selecao_variaveis import estabilidade_bootstrap, sistema_de_votos


def residualizar_por_setor(df: pd.DataFrame, colunas: list[str],
                           setor: str = "setor") -> pd.DataFrame:
    """Remove a média do setor de cada coluna (transformação within).

    Depois disso, a eleição enxerga só a variação dentro do setor:
    é a forma limpa de "considerar a diferença entre setores" sem
    transformar setor em candidata.
    """
    saida = df.copy()
    for coluna in colunas:
        saida[coluna] = df[coluna] - df.groupby(setor)[coluna].transform("mean")
    return saida


def setor_importa(df: pd.DataFrame, alvo: str,
                  candidatas: list[str], setor: str = "setor") -> dict:
    """Testa se o setor explica o alvo além das variáveis candidatas.

    Devolve o p-valor de Kruskal-Wallis (diferença de medianas do alvo
    entre setores) e o ganho de R² em validação cruzada ao adicionar
    dummies de setor ao modelo com as candidatas. Se o ganho for
    ~0, setor é ruído para este alvo e pode sair da análise.
    """
    grupos = [g[alvo].dropna() for _, g in df.groupby(setor) if len(g) >= 5]
    _, p_valor = stats.kruskal(*grupos)

    X = df[candidatas].fillna(df[candidatas].median())
    dummies = pd.get_dummies(df[setor], drop_first=True, dtype=float)
    r2_sem = cross_val_score(LinearRegression(), X, df[alvo], cv=5).mean()
    r2_com = cross_val_score(
        LinearRegression(), pd.concat([X, dummies], axis=1), df[alvo], cv=5
    ).mean()
    return {"kruskal_p": p_valor, "r2_sem_setor": r2_sem,
            "r2_com_setor": r2_com, "ganho_r2": r2_com - r2_sem}


def eleger(df: pd.DataFrame, alvo: str, candidatas: list[str],
           k: int = 8, dentro_do_setor: bool = True) -> pd.DataFrame:
    """Roda a eleição completa e junta consenso com estabilidade.

    `dentro_do_setor=True` residualiza alvo e candidatas pela média do
    setor antes de votar (recomendado). A coluna final de leitura é o
    par (consenso, estabilidade): relevante de verdade tem os dois altos.
    """
    dados = df.dropna(subset=[alvo]).copy()
    if dentro_do_setor:
        dados = residualizar_por_setor(dados, [alvo] + candidatas)
    tabela = sistema_de_votos(dados, candidatas, alvo, k=k)
    tabela["estabilidade"] = estabilidade_bootstrap(dados, candidatas, alvo, k=k)
    return tabela.sort_values(["consenso", "estabilidade"], ascending=False)


if __name__ == "__main__":
    # Demonstração sintética: 300 empresas, 4 setores, valor de mercado
    # gerado por lucro e ROIC, com prêmio setorial; demais indicadores
    # são ruído ou cópias correlacionadas.
    rng = np.random.default_rng(42)
    n = 300
    setor = rng.choice(["industria", "consumo", "utilidade", "saude"], n)
    premio = pd.Series(setor).map(
        {"industria": 0.0, "consumo": 0.4, "utilidade": -0.3, "saude": 0.6}
    ).to_numpy()
    lucro = rng.lognormal(3, 1, n)
    roic = rng.normal(0.12, 0.06, n)
    df = pd.DataFrame({
        "setor": setor,
        "log_vm": 2 + 0.8 * np.log(lucro) + 3 * roic + premio
                  + rng.normal(scale=0.4, size=n),
        "log_lucro": np.log(lucro),
        "roic": roic,
        "roe": roic * 1.4 + rng.normal(scale=0.05, size=n),  # primo do ROIC
        "margem": rng.normal(0.15, 0.08, n),
        "divida_pl": rng.lognormal(0, 0.7, n),
        "crescimento": rng.normal(0.08, 0.15, n),
        "liquidez": rng.lognormal(10, 1.5, n),
    })
    candidatas = ["log_lucro", "roic", "roe", "margem",
                  "divida_pl", "crescimento", "liquidez"]

    print("Setor importa?", setor_importa(df, "log_vm", candidatas))
    print(eleger(df, "log_vm", candidatas, k=4)[
        ["votos", "consenso", "escore", "estabilidade"]].round(2))
