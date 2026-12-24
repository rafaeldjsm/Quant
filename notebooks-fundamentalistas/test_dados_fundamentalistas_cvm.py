"""Testes do módulo CVM com dados sintéticos no formato da CVM."""
import numpy as np
import pandas as pd

from dados_fundamentalistas_cvm import (
    capital_giro, filtrar_consolidado, rolling_12m, ultimo_balanco)


def dre_sintetica():
    # empresa 1: consolidado + individual; empresa 2: só individual
    linhas = []
    for grupo in ["DF Consolidado", "DF Individual"]:
        linhas.append(("000001", grupo, "2025-09-30", "2025-01-01", "2025-09-30", 90))
        linhas.append(("000001", grupo, "2024-12-31", "2024-01-01", "2024-12-31", 100))
        linhas.append(("000001", grupo, "2024-09-30", "2024-01-01", "2024-09-30", 70))
    linhas.append(("000002", "DF Individual", "2025-09-30", "2025-01-01", "2025-09-30", 10))
    df = pd.DataFrame(linhas, columns=["CD_CVM", "GRUPO_DFP", "DT_REFER",
                                       "DT_INI_EXERC", "DT_FIM_EXERC", "VL_CONTA"])
    df["CD_CONTA"], df["DS_CONTA"] = "3.01", "Receita"
    df["Arquivo"] = ["itr_2025", "dfp_2024", "itr_2024"] * 2 + ["itr_2025"]
    for c in ["DT_REFER", "DT_INI_EXERC", "DT_FIM_EXERC"]:
        df[c] = pd.to_datetime(df[c])
    return df


def test_filtro_remove_individual_so_de_quem_tem_consolidado():
    df = filtrar_consolidado(dre_sintetica())
    assert set(df[df.CD_CVM == "000001"].GRUPO_DFP) == {"DF Consolidado"}
    assert len(df[df.CD_CVM == "000002"]) == 1  # só individual: fica


def test_rolling_12m_identidade():
    df = filtrar_consolidado(dre_sintetica())
    resultado = rolling_12m(df, 1)  # 90 (9m/25) + 100 (2024) - 70 (9m/24)
    assert resultado.loc[0, "Rolling_12M"] == 120


def test_capital_giro_e_ultimo_balanco():
    base = {"CD_CVM": ["000001"] * 2, "DT_REFER": pd.to_datetime(
        ["2025-09-30", "2024-12-31"]), "ORDEM_EXERC": ["ÚLTIMO", "ÚLTIMO"]}
    bpa = pd.DataFrame({**base, "CD_CONTA": ["1.01", "1.01"],
                        "VL_CONTA": [300.0, 200.0]})
    bpp = pd.DataFrame({**base, "CD_CONTA": ["2.01", "2.01"],
                        "VL_CONTA": [150.0, 100.0]})
    resultado = capital_giro(ultimo_balanco(bpa), ultimo_balanco(bpp), 1)
    assert resultado["capital_giro"] == 150.0
    assert resultado["liquidez_corrente"] == 2.0
