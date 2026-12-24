import numpy as np
import pandas as pd
import pytest

from selecao_variaveis import (backward_stepwise, estabilidade_bootstrap,
                               forward_stepwise, sistema_de_votos)


@pytest.fixture
def dados():
    rng = np.random.default_rng(7)
    n = 200
    reais = rng.normal(size=(n, 3))
    ruido = rng.normal(size=(n, 17))
    y = 2 * reais[:, 0] - 1.5 * reais[:, 1] + reais[:, 2] \
        + rng.normal(scale=1.5, size=n)
    colunas = [f"real_{i}" for i in range(3)] + [f"ruido_{i}" for i in range(17)]
    df = pd.DataFrame(np.hstack([reais, ruido]), columns=colunas)
    df["y"] = y
    return df, colunas


def test_forward_sklearn_encontra_as_reais(dados):
    df, colunas = dados
    r = forward_stepwise(df, colunas, "y")
    assert {"real_0", "real_1", "real_2"} <= set(r.selecionadas)


def test_backward_sklearn_encontra_as_reais(dados):
    df, colunas = dados
    r = backward_stepwise(df, colunas, "y")
    assert {"real_0", "real_1", "real_2"} <= set(r.selecionadas)


def test_votos_reais_no_topo(dados):
    df, colunas = dados
    tabela = sistema_de_votos(df, colunas, "y", k=5)
    assert set(tabela.index[:3]) == {"real_0", "real_1", "real_2"}
    assert tabela.loc["real_0", "consenso"] >= 0.7


def test_votos_estrutura(dados):
    df, colunas = dados
    tabela = sistema_de_votos(df, colunas, "y", k=5,
                              metodos=["kbest_f", "lasso"])
    assert list(tabela.columns[-3:]) == ["votos", "consenso", "escore"]
    assert tabela["escore"].between(0, 1).all()


def test_estabilidade_reais_acima_do_ruido(dados):
    df, colunas = dados
    freq = estabilidade_bootstrap(df, colunas, "y", k=5, n_rodadas=10)
    assert freq[["real_0", "real_1", "real_2"]].min() > 0.8
    assert freq[[c for c in colunas if c.startswith("ruido")]].max() < 0.8


def test_nomes_com_espaco_e_acento(dados):
    df, colunas = dados
    df = df.rename(columns={"real_0": "margem líquida %"})
    candidatas = ["margem líquida %"] + colunas[1:]
    tabela = sistema_de_votos(df, candidatas, "y", k=5, metodos=["kbest_f"])
    assert tabela.index[0] == "margem líquida %"


def test_coluna_ausente_levanta_erro(dados):
    df, colunas = dados
    with pytest.raises(KeyError):
        sistema_de_votos(df, colunas + ["inexistente"], "y")


def test_mrmr_e_probe_votam_nas_reais(dados):
    df, colunas = dados
    tabela = sistema_de_votos(df, colunas, "y", k=5,
                              metodos=["mrmr", "probe"])
    assert tabela.loc[["real_0", "real_1"], "votos"].min() >= 1


def test_knockoffs_controla_falsas_descobertas(dados):
    df, colunas = dados
    tabela = sistema_de_votos(df, colunas, "y", k=5, metodos=["knockoffs"])
    selecionadas = tabela.index[tabela["knockoffs"] == 1]
    # com FDR de 10%, quase tudo selecionado deve ser variável real
    # knockoffs são conservadores em n pequeno: podem não selecionar
    # nada, mas o que selecionarem deve ser (quase) só variável real
    assert sum(s.startswith("real") for s in selecionadas) >= len(selecionadas) - 1
