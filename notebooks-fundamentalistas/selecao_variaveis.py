#!/usr/bin/env python3
"""
Seleção de variáveis: métodos consolidados + sistema de votos.

Origem: os notebooks originais (scrap23_fund, feature selection,
feature selection_ivest, strava_nov23_select_features) usavam, espalhados
e sem consolidação: stepwise feito à mão, SequentialFeatureSelector,
RFE/RFECV, SelectKBest (f_regression, mutual_info, chi2), Boruta,
Lasso/ElasticNet, importância de Random Forest, correlação e VIF.

Versão 2 (14/12/2026), a pedido:
- Eleitores adicionais sugeridos e aprovados por ele: MRMR e Probe
  Feature Selection (Feature-engine) e knockoffs (knockpy), ver a
  documentação de cada eleitor abaixo para ideia, parâmetros de ajuste
  e modos de falha.
- O stepwise manual foi substituído pelo `SequentialFeatureSelector`
  do scikit-learn (núcleo em Cython, validação cruzada embutida,
  paralelismo com n_jobs). Não faz sentido manter implementação própria
  do que a biblioteca conceituada já faz melhor.
- Todos os métodos viram "eleitores" de um sistema de votos:
  `sistema_de_votos` roda cada método, registra em quais variáveis cada
  um votou e devolve a tabela de votação com escore ponderado.
- `estabilidade_bootstrap` mede a frequência de seleção em subamostras:
  variável que só é escolhida na amostra cheia é suspeita.

Aviso metodológico: voto não é verdade. Métodos correlacionados
(stepwise, RFE e SFS são primos) votam em bloco e podem eleger ruído
com aparência de consenso. O sistema serve para triangular e expor
discordância, não para substituir validação fora da amostra: a seleção
inteira, votos incluídos, precisa acontecer dentro do treino quando o
objetivo é estimar desempenho preditivo.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.feature_selection import (RFECV, SelectFromModel, SelectKBest,
                                       SequentialFeatureSelector,
                                       f_regression, mutual_info_regression)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LassoCV, LinearRegression, RidgeCV
from sklearn.model_selection import KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


@dataclass
class ResultadoSelecao:
    selecionadas: list[str]
    historico: list[dict] = field(default_factory=list)
    criterio: str = ""
    valor_final: float = float("nan")


def _preparar(dados: pd.DataFrame, candidatas: list[str],
              alvo: str) -> tuple[np.ndarray, np.ndarray]:
    faltando = [c for c in candidatas + [alvo] if c not in dados.columns]
    if faltando:
        raise KeyError(f"Colunas ausentes: {faltando}")
    df = dados[candidatas + [alvo]].dropna()
    if len(df) < len(candidatas) + 5:
        raise ValueError("Observações insuficientes para o nº de candidatas")
    return df[candidatas].to_numpy(float), df[alvo].to_numpy(float)


# ---------------------------------------------------------------- stepwise
# Substituído pelo SequentialFeatureSelector do scikit-learn: mesma ideia
# (adicionar/remover uma variável por vez), mas com CV, paralelismo e
# núcleo compilado. `n_features_to_select="auto"` + `tol` reproduz o
# critério de parada "só continua se melhorar" das funções originais.

def forward_stepwise(dados, candidatas, alvo, tol: float = 1e-4,
                     cv: int = 5) -> ResultadoSelecao:
    X, y = _preparar(dados, candidatas, alvo)
    seletor = SequentialFeatureSelector(
        LinearRegression(), n_features_to_select="auto", tol=tol,
        direction="forward", cv=KFold(cv, shuffle=True, random_state=42),
        n_jobs=-1).fit(X, y)
    selecionadas = [c for c, m in zip(candidatas, seletor.get_support()) if m]
    return ResultadoSelecao(selecionadas, criterio="sfs_forward_cv")


def backward_stepwise(dados, candidatas, alvo, tol: float = 1e-4,
                      cv: int = 5) -> ResultadoSelecao:
    X, y = _preparar(dados, candidatas, alvo)
    seletor = SequentialFeatureSelector(
        LinearRegression(), n_features_to_select="auto", tol=tol,
        direction="backward", cv=KFold(cv, shuffle=True, random_state=42),
        n_jobs=-1).fit(X, y)
    selecionadas = [c for c, m in zip(candidatas, seletor.get_support()) if m]
    return ResultadoSelecao(selecionadas, criterio="sfs_backward_cv")


# ---------------------------------------------------------------- eleitores
# Cada eleitor recebe (X, y, candidatas, k) e devolve a lista em que vota.
# k é o tamanho-alvo para os métodos que exigem número fixo.

def _voto_sfs_forward(X, y, candidatas, k):
    s = SequentialFeatureSelector(
        LinearRegression(), n_features_to_select=k, direction="forward",
        cv=KFold(5, shuffle=True, random_state=42), n_jobs=-1).fit(X, y)
    return [c for c, m in zip(candidatas, s.get_support()) if m]


def _voto_sfs_backward(X, y, candidatas, k):
    s = SequentialFeatureSelector(
        LinearRegression(), n_features_to_select=k, direction="backward",
        cv=KFold(5, shuffle=True, random_state=42), n_jobs=-1).fit(X, y)
    return [c for c, m in zip(candidatas, s.get_support()) if m]


def _voto_rfecv(X, y, candidatas, k):
    s = RFECV(LinearRegression(),
              cv=KFold(5, shuffle=True, random_state=42),
              n_jobs=-1).fit(X, y)
    return [c for c, m in zip(candidatas, s.support_) if m]


def _voto_kbest_f(X, y, candidatas, k):
    s = SelectKBest(f_regression, k=k).fit(X, y)
    return [c for c, m in zip(candidatas, s.get_support()) if m]


def _voto_mutual_info(X, y, candidatas, k):
    s = SelectKBest(
        lambda A, b: mutual_info_regression(A, b, random_state=42),
        k=k).fit(X, y)
    return [c for c, m in zip(candidatas, s.get_support()) if m]


def _voto_lasso(X, y, candidatas, k):
    Xs = StandardScaler().fit_transform(X)
    modelo = LassoCV(cv=5, random_state=42, n_jobs=-1).fit(Xs, y)
    return [c for c, coef in zip(candidatas, modelo.coef_) if coef != 0]


def _voto_ridge(X, y, candidatas, k):
    # Ridge não zera coeficientes: vota nas k maiores magnitudes padronizadas
    Xs = StandardScaler().fit_transform(X)
    modelo = RidgeCV(alphas=np.logspace(-2, 3, 50), cv=5).fit(Xs, y)
    ordem = np.argsort(np.abs(modelo.coef_))[::-1][:k]
    return [candidatas[i] for i in ordem]


def _voto_boruta(X, y, candidatas, k):
    from boruta import BorutaPy
    floresta = RandomForestRegressor(n_estimators=300, n_jobs=-1,
                                     random_state=42)
    s = BorutaPy(floresta, n_estimators="auto", random_state=42,
                 verbose=0).fit(X, y)
    return [c for c, m in zip(candidatas, s.support_) if m]


def _voto_rf_permutacao(X, y, candidatas, k):
    floresta = RandomForestRegressor(n_estimators=300, n_jobs=-1,
                                     random_state=42).fit(X, y)
    imp = permutation_importance(floresta, X, y, n_repeats=5,
                                 random_state=42, n_jobs=-1)
    ordem = np.argsort(imp.importances_mean)[::-1]
    return [candidatas[i] for i in ordem[:k]
            if imp.importances_mean[i] > 0]


def _voto_mrmr(X, y, candidatas, k):
    """MRMR (Feature-engine): relevância máxima, redundância mínima.

    Ideia: escolhe variáveis muito relacionadas ao alvo e pouco
    relacionadas entre si. É o único eleitor que penaliza redundância
    explicitamente — dois indicadores quase idênticos não entram juntos
    só porque ambos correlacionam com y.
    Ajustes: `method="MIQ"` usa informação mútua (captura relação não
    linear); alternativas "MID", "FCQ", "FCD" usam correlação F.
    `max_features=k` fixa o tamanho do voto.
    Falha quando: variáveis são cópias transformadas uma da outra com
    relação não monotônica que a informação mútua estima mal em
    amostras pequenas.
    """
    from feature_engine.selection import MRMR
    df = pd.DataFrame(X, columns=candidatas)
    seletor = MRMR(method="MIQ", max_features=k, regression=True,
                   scoring="r2", random_state=42).fit(df, y)
    return list(seletor.get_feature_names_out())


def _voto_probe(X, y, candidatas, k):
    """Probe Feature Selection (Feature-engine): primo do Boruta.

    Ideia: adiciona variáveis-sonda aleatórias ao conjunto e mantém só
    as variáveis reais cuja importância supera a das sondas. Responde
    "melhor que ruído?", não "qual o menor subconjunto?".
    Ajustes: `n_probes` maior torna o limiar mais estável (e mais
    lento); `threshold="mean"` ou "max" controla o rigor.
    Falha quando: o estimador base é fraco para o problema — a
    importância medida é a do modelo, não da variável em si.
    """
    from feature_engine.selection import ProbeFeatureSelection
    df = pd.DataFrame(X, columns=candidatas)
    seletor = ProbeFeatureSelection(
        RandomForestRegressor(n_estimators=300, n_jobs=-1, random_state=42),
        scoring="r2", n_probes=3, cv=3, random_state=42).fit(df, y)
    return list(seletor.get_feature_names_out())


def _voto_knockoffs(X, y, candidatas, k):
    """Knockoffs (knockpy): controle formal de falsas descobertas.

    Ideia: cria cópias sintéticas ("knockoffs") que imitam a estrutura
    de correlação das variáveis reais sem ter relação com y, e seleciona
    só variáveis que vencem a própria cópia por margem suficiente para
    manter a fração esperada de falsos positivos abaixo de `fdr`.
    É o eleitor mais rigoroso: responde "quais variáveis são reais?",
    não "quais predizem melhor?".
    Ajustes: `fdr=0.10` é o nível tolerado de falsas descobertas;
    menor = mais conservador e menos poder.
    Falha quando: n é pequeno em relação a p, ou as variáveis fogem
    muito da gaussianidade assumida pelo amostrador padrão. Por ser o
    mais lento e exigente, pode ser excluído via `metodos=` em
    explorações rápidas.
    """
    from knockpy import KnockoffFilter
    filtro = KnockoffFilter(fstat="lasso", ksampler="gaussian")
    rejeicoes = filtro.forward(X=X, y=y, fdr=0.10)
    return [c for c, m in zip(candidatas, rejeicoes) if m]


ELEITORES = {
    "sfs_forward": _voto_sfs_forward,
    "sfs_backward": _voto_sfs_backward,
    "rfecv": _voto_rfecv,
    "kbest_f": _voto_kbest_f,
    "mutual_info": _voto_mutual_info,
    "lasso": _voto_lasso,
    "ridge": _voto_ridge,
    "boruta": _voto_boruta,
    "rf_permutacao": _voto_rf_permutacao,
    "mrmr": _voto_mrmr,
    "probe": _voto_probe,
    "knockoffs": _voto_knockoffs,
}

# Pesos padrão: métodos com validação interna e critério de parada próprio
# pesam mais que filtros univariados, que ignoram correlação entre variáveis.
PESOS_PADRAO = {
    "sfs_forward": 2.0, "sfs_backward": 2.0, "rfecv": 2.0,
    "kbest_f": 1.0, "mutual_info": 1.0,
    "lasso": 1.5, "ridge": 1.0, "boruta": 2.0, "rf_permutacao": 1.5,
    # MRMR traz informação nova (redundância); Probe é primo do Boruta,
    # peso menor para não formar bloco; knockoffs controlam FDR, peso alto.
    "mrmr": 1.5, "probe": 1.0, "knockoffs": 2.0,
}


def sistema_de_votos(dados: pd.DataFrame, candidatas: list[str], alvo: str,
                     k: int = 10, metodos: list[str] | None = None,
                     pesos: dict[str, float] | None = None) -> pd.DataFrame:
    """Roda os eleitores e devolve a tabela de votação por variável.

    Colunas: um voto (0/1) por método, `votos` (contagem), `escore`
    (soma ponderada normalizada pelo peso total) e `consenso`
    (fração dos métodos que votaram).
    """
    X, y = _preparar(dados, candidatas, alvo)
    k = min(k, len(candidatas))
    metodos = metodos or list(ELEITORES)
    pesos = {**PESOS_PADRAO, **(pesos or {})}
    tabela = pd.DataFrame(index=candidatas)
    for metodo in metodos:
        try:
            votos = ELEITORES[metodo](X, y, candidatas, k)
        except Exception as erro:  # eleitor que falha não derruba a eleição
            print(f"[aviso] {metodo} falhou: {erro}")
            votos = []
        tabela[metodo] = [1 if c in votos else 0 for c in candidatas]
    tabela["votos"] = tabela[metodos].sum(axis=1)
    tabela["consenso"] = tabela["votos"] / len(metodos)
    peso_total = sum(pesos[m] for m in metodos)
    tabela["escore"] = sum(tabela[m] * pesos[m] for m in metodos) / peso_total
    return tabela.sort_values(["escore", "votos"], ascending=False)


def estabilidade_bootstrap(dados: pd.DataFrame, candidatas: list[str],
                           alvo: str, k: int = 10, n_rodadas: int = 20,
                           fracao: float = 0.7,
                           metodos: tuple[str, ...] = ("lasso", "kbest_f",
                                                        "rf_permutacao"),
                           seed: int = 42) -> pd.Series:
    """Frequência de seleção em subamostras, média entre os métodos rápidos.

    Variável estável aparece em quase todas as rodadas; ruído aparece
    esporadicamente. É o antídoto direto contra seleção que só existe
    na amostra cheia.
    """
    X, y = _preparar(dados, candidatas, alvo)
    rng = np.random.default_rng(seed)
    contagem = pd.Series(0.0, index=candidatas)
    for _ in range(n_rodadas):
        idx = rng.choice(len(y), size=int(fracao * len(y)), replace=False)
        for metodo in metodos:
            try:
                votos = ELEITORES[metodo](X[idx], y[idx], candidatas,
                                          min(k, len(candidatas)))
            except Exception:
                votos = []
            contagem[votos] += 1.0 / len(metodos)
    return (contagem / n_rodadas).sort_values(ascending=False)


if __name__ == "__main__":
    # Verdade conhecida: 3 variáveis reais + 17 de ruído.
    rng = np.random.default_rng(7)
    n = 200
    reais = rng.normal(size=(n, 3))
    ruido = rng.normal(size=(n, 17))
    y = 2 * reais[:, 0] - 1.5 * reais[:, 1] + reais[:, 2] \
        + rng.normal(scale=1.5, size=n)
    colunas = [f"real_{i}" for i in range(3)] + [f"ruido_{i}" for i in range(17)]
    dados = pd.DataFrame(np.hstack([reais, ruido]), columns=colunas)
    dados["y"] = y

    tabela = sistema_de_votos(dados, colunas, "y", k=5)
    print(tabela.round(2).to_string())
    print("\nEstabilidade (bootstrap):")
    print(estabilidade_bootstrap(dados, colunas, "y", k=5).round(2).to_string())
