"""Empresas atuais parecidas com Grendene/Taesa/Equatorial de 2014-2018.

Perfil histórico: DFPs consolidadas da CVM 2014-2018 (cache local),
média das variáveis por empresa e média das três.
Universo atual: corte_2026_corrigido.csv (70 empresas, DFP 2025).
Distância de Mahalanobis com covariância regularizada do universo atual,
mesmo procedimento de mahalanobis_top10.py (winsorização 1-99%, imputação
pela média, regularização de 10% da variância média na diagonal).
Sem DY/earnings yield: exigiriam preço histórico das três, fora do painel.
"""
import io
import zipfile

import numpy as np
import pandas as pd
from scipy.spatial.distance import mahalanobis

CACHE = "/home/hatch/workspace/your_files/notebooks-check/resultados_magic/cvm_cache"
ALVOS = {"019615": "GRND3", "020257": "TAEE11", "020010": "EQTL3"}
CONTAS = {  # demonstrativo -> {CD_CONTA: nome}
    "DRE": {"3.01": "receita", "3.05": "ebit", "3.11": "lucro"},
    "BPA": {"1.01": "ativo_circ", "1.01.01": "caixa", "1.01.02": "aplicacoes"},
    "BPP": {"2.01": "passivo_circ", "2.01.04": "divida_cp",
            "2.02.01": "divida_lp", "2.03": "patrimonio"},
}
FEATS = ["roe", "mrg_ebit", "mrg_liq", "div_liq_ebit", "div_bruta_patrimonio",
         "liquidez_corrente", "log_receita", "cresc_receita"]


def extrair_ano(ano: int) -> pd.DataFrame:
    """Lê as contas dos alvos no zip DFP consolidado do ano."""
    linhas = {}
    with zipfile.ZipFile(f"{CACHE}/dfp_{ano}.zip") as z:
        for demo, contas in CONTAS.items():
            nome = f"dfp_cia_aberta_{demo}_con_{ano}.csv"
            df = pd.read_csv(io.BytesIO(z.read(nome)), sep=";", encoding="latin1",
                             dtype={"CD_CVM": str, "CD_CONTA": str})
            df["CD_CVM"] = df["CD_CVM"].str.zfill(6)
            df = df[df["CD_CVM"].isin(ALVOS) & df["CD_CONTA"].isin(contas)
                    & (df["ORDEM_EXERC"] == "ÚLTIMO")]
            for _, r in df.iterrows():
                escala = 1000 if r["ESCALA_MOEDA"] == "MIL" else 1
                linhas.setdefault(ALVOS[r["CD_CVM"]], {})[contas[r["CD_CONTA"]]] = \
                    float(r["VL_CONTA"]) * escala
    out = pd.DataFrame(linhas).T
    out["ano_dfp"] = ano
    return out.reset_index(names="stock")


def derivar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["roe"] = df["lucro"] / df["patrimonio"]
    df["mrg_ebit"] = df["ebit"] / df["receita"]
    df["mrg_liq"] = df["lucro"] / df["receita"]
    div_bruta = df["divida_cp"].fillna(0) + df["divida_lp"].fillna(0)
    caixa = df["caixa"].fillna(0) + df["aplicacoes"].fillna(0)
    df["div_liq_ebit"] = (div_bruta - caixa) / df["ebit"]
    df["div_bruta_patrimonio"] = div_bruta / df["patrimonio"]
    df["liquidez_corrente"] = df["ativo_circ"] / df["passivo_circ"]
    df["log_receita"] = np.log(df["receita"])
    return df


hist = pd.concat([extrair_ano(a) for a in range(2014, 2019)], ignore_index=True)
hist = derivar(hist).sort_values(["stock", "ano_dfp"])
hist["cresc_receita"] = hist.groupby("stock")["receita"].pct_change()
print("anos por empresa:\n", hist.groupby("stock")["ano_dfp"].apply(list).to_string())
print(hist[["stock", "ano_dfp"] + FEATS].round(3).to_string())

perfil_empresa = hist.groupby("stock")[FEATS].mean()
perfil_medio = perfil_empresa.mean()
print("\nperfil médio 2014-2018 por empresa:\n", perfil_empresa.round(3).to_string())
print("\nperfil médio das três:\n", perfil_medio.round(3).to_string())

atual = pd.read_csv("/home/hatch/workspace/your_files/notebooks-check/corte_2026_corrigido.csv")
atual = derivar(atual)  # cresc_receita já existe no corte
X = atual[FEATS].replace([np.inf, -np.inf], np.nan)
X = X.clip(X.quantile(.01), X.quantile(.99), axis=1)
media = X.mean()
X = X.fillna(media)
cov = np.cov(X.T)
cov_reg = cov + np.eye(len(FEATS)) * np.trace(cov) / len(FEATS) * 0.1
inv = np.linalg.inv(cov_reg)

# referência: distância típica entre duas empresas do universo atual
rng = np.random.default_rng(42)
amostra = X.to_numpy()
dists = [mahalanobis(amostra[i], amostra[j], inv)
         for i in range(len(amostra)) for j in range(i + 1, len(amostra))]
print(f"\ndistância típica universo 2026: mediana {np.median(dists):.2f}, "
      f"p10 {np.quantile(dists, .1):.2f}")

resultados = []
for rotulo, perfil in [("PERFIL_MEDIO_3", perfil_medio)] + \
        [(t, perfil_empresa.loc[t]) for t in ["GRND3", "TAEE11", "EQTL3"]]:
    # perfil histórico winsorizado nos limites do universo atual
    p = perfil.clip(X.min(), X.max())
    d = [mahalanobis(p.to_numpy(), X.iloc[i].to_numpy(), inv) for i in range(len(atual))]
    tab = atual[["stock", "setor"]].copy()
    tab["referencia"] = rotulo
    tab["distancia"] = d
    tab = tab.sort_values("distancia").head(10)
    tab["rank"] = range(1, 11)
    resultados.append(tab)
    print(f"\nmais parecidas com {rotulo}:\n",
          tab[["rank", "stock", "setor", "distancia"]].round(2).to_string(index=False))

saida = pd.concat(resultados, ignore_index=True)
# anexa o perfil das referências como linhas de contexto no CSV
perfis = perfil_empresa.copy()
perfis.loc["PERFIL_MEDIO_3"] = perfil_medio
saida.to_csv("/home/hatch/workspace/your_files/backtest-lab/"
             "mahalanobis_grendene_taesa_equatorial.csv", index=False)
perfis.round(4).to_csv("/home/hatch/workspace/your_files/backtest-lab/"
                       "mahalanobis_grendene_taesa_equatorial_perfil.csv")
hist.to_csv("/home/hatch/workspace/your_files/backtest-lab/"
            "mahalanobis_grendene_taesa_equatorial_historico.csv", index=False)
print("\nCSVs salvos.")
