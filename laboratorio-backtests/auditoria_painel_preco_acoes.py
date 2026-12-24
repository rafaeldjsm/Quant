"""Auditoria preço x ações de todo o painel de treino (21/12/2026).

Decisão registrada: auditar preço vezes ações de todo o painel e
reexecutar a cadeia, em vez de só registrar ressalva sobre UGPA3.

Diagnóstico (verificado nos arquivos):
- `preco` do painel é o Close do yfinance (cache precos.pkl,
  auto_adjust=False). O Yahoo retroajusta o Close por splits e
  bonificações posteriores à data: o preço de um corte antigo já vem
  dividido pelo fator acumulado dos eventos seguintes.
- `acoes` é contemporânea (DFP do ano anterior ao corte, ou
  lucro_controlador/LPA). Logo, preço retroajustado x ações
  contemporâneas subestima (split) ou superestima (grupamento) o
  valor de mercado pelo fator acumulado posterior ao corte.
- Units (ALUP11, KLBN11, TAEE11): preço é da unit (1 ON+2 PN;
  KLBN11 1 ON+4 PN) e `acoes` é o total de ações; o produto
  superestima o valor de mercado pelo número de ações por unit.
- Emendas de série sem split declarado: UGPA3 jun/2021 (trecho
  anterior escalado por ~1/2,1933 além do split de 2019), DASA3
  abr/2021 e NATU3 jul/2025 (sem linhas do painel no trecho
  afetado), RAIZ55 nov/2026 (corte 2026 é anterior, sem efeito).
  NATU3 set/2019: o split listado pelo Yahoo NÃO foi retroajustado
  (salto de -48,4% na série); o trecho 2016-2018 já está em preço
  contemporâneo e não recebe correção.

Correção na fonte, por linha:
    preco_corrigido = preco * fator_splits_posteriores
                      * fator_emenda / acoes_por_unit
    valor_mercado_corrigido = preco_corrigido * acoes
e EV, log(EV), earnings yield e P/L recalculados. Splits são os
declarados pelo yfinance até 15/12/2026 (data do cache de preços),
salvos em auditoria_painel_splits_yfinance.csv. Eventos com data
ex posterior ao cache não estão no preço e ficam fora.

Também auditado: a correção de escala x1000 de carregar_painel()
dispara em 2 linhas (ETER3 2021, PCAR3 2024) cujo número de ações
confere com o LPA; é falso positivo e excluía as 2 linhas. No
painel corrigido elas voltam, declaradas.

Saídas: auditoria_painel_preco_acoes.csv (todas as linhas, painel
2016-2025 + corte 2026), painel_valor_intrinseco_corrigido.csv e
corte_2026_corrigido.csv em notebooks-fundamentalistas/.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
NB = Path.home() / "workspace/your_files/notebooks-check"
DATA_CACHE = pd.Timestamp("2026-12-15")

# Ações por unit (composição B3): ALUP11/TAEE11 1 ON + 2 PN;
# KLBN11 1 ON + 4 PN.
ACOES_POR_UNIT = {"ALUP11": 3, "TAEE11": 3, "KLBN11": 5}

# Emendas sem split declarado: (ticker, data da emenda, fator que
# multiplica o trecho anterior para voltar ao nível contemporâneo,
# confiança). UGPA3: razão do salto de 28/06/2021 (19,19/8,749);
# preço contemporâneo de abr/2016 ~R$ 72 confirma fator total
# ~4,39 = split 2,0 x emenda 2,1933. DASA3/NATU3/RAIZ55 não têm
# linha de painel no trecho afetado; ficam só sinalizadas.
EMENDAS = [
    ("UGPA3", pd.Timestamp("2021-06-28"), 2.1933, "media"),
    ("DASA3", pd.Timestamp("2021-04-07"), 0.5, "media"),
]

# Split listado mas NÃO retroajustado na série (salto na data ex):
# não entra no fator, senão corrige duas vezes.
SPLITS_NAO_RETROAJUSTADOS = {("NATU3", pd.Timestamp("2019-09-18"))}


def fator_splits(splits: pd.DataFrame, stock: str,
                 corte: pd.Timestamp) -> tuple[float, str]:
    """Produto das razões de splits posteriores ao corte."""
    ev = splits[(splits["stock"] == stock) & (splits["data"] > corte)
                & (splits["data"] <= DATA_CACHE)]
    ev = ev[[(s, d) not in SPLITS_NAO_RETROAJUSTADOS
             for s, d in zip(ev["stock"], ev["data"])]]
    if ev.empty:
        return 1.0, ""
    detalhe = "; ".join(
        f"{d.date()} x{r:g}" for d, r in zip(ev["data"], ev["razao"]))
    return float(ev["razao"].prod()), detalhe


def auditar(dados: pd.DataFrame, splits: pd.DataFrame,
            origem: str) -> pd.DataFrame:
    """Uma linha de auditoria por empresa-ano, com correção."""
    linhas = []
    for _, r in dados.iterrows():
        corte = pd.Timestamp(f"{int(r['ano'])}-04-15")
        f_split, detalhe = fator_splits(splits, r["stock"], corte)
        f_emenda, conf_emenda = 1.0, ""
        for ticker, data, fator, conf in EMENDAS:
            if r["stock"] == ticker and corte < data:
                f_emenda, conf_emenda = fator, conf
        por_unit = ACOES_POR_UNIT.get(r["stock"], 1)
        preco_corr = r["preco"] * f_split * f_emenda / por_unit
        vm_corr = preco_corr * r["acoes"]
        # Conferência das ações contra LPA (quando disponível).
        lpa = r["lpa_on"] if r["lpa_on"] and r["lpa_on"] > 0 else r["lpa_pn"]
        razao_acoes_lpa = (r["acoes"] / (r["lucro_controlador"] / lpa)
                           if lpa and lpa > 0
                           and r["lucro_controlador"] > 0 else np.nan)
        afetada = (abs(np.log(f_split)) > 0.01 or f_emenda != 1.0
                   or por_unit != 1)
        linhas.append({
            "origem": origem, "ano": int(r["ano"]), "stock": r["stock"],
            "preco_original": r["preco"], "acoes": r["acoes"],
            "fator_splits_posteriores": f_split,
            "splits_posteriores": detalhe,
            "fator_emenda": f_emenda, "acoes_por_unit": por_unit,
            "preco_corrigido": preco_corr,
            "valor_mercado_original": r["valor_mercado"],
            "valor_mercado_corrigido": vm_corr,
            "razao_vm_corrigido_original": vm_corr / r["valor_mercado"],
            "razao_acoes_sobre_lpa": razao_acoes_lpa,
            "afetada": afetada,
            "confianca": ("media (emenda UGPA3)" if conf_emenda
                          else "alta" if afetada else "sem correcao"),
        })
    return pd.DataFrame(linhas)


def aplicar_correcao(dados: pd.DataFrame,
                     auditoria: pd.DataFrame) -> pd.DataFrame:
    """Devolve o painel com preço/VM/EV corrigidos, mesmas colunas."""
    saida = dados.copy()
    chave = auditoria.set_index(["ano", "stock"])
    idx = list(zip(saida["ano"].astype(int), saida["stock"]))
    saida["preco"] = [chave.loc[i, "preco_corrigido"] for i in idx]
    saida["valor_mercado"] = [chave.loc[i, "valor_mercado_corrigido"]
                              for i in idx]
    saida["divida_bruta"] = (saida["divida_cp"].fillna(0)
                             + saida["divida_lp"].fillna(0))
    saida["caixa_total"] = (saida["caixa"].fillna(0)
                            + saida["aplicacoes"].fillna(0))
    saida["ev"] = (saida["valor_mercado"] + saida["divida_bruta"]
                   - saida["caixa_total"])
    saida["earnings_yield"] = saida["ebit"] / saida["ev"]
    saida["pl"] = saida["valor_mercado"] / saida["lucro"]
    return saida


if __name__ == "__main__":
    splits = pd.read_csv(AQUI / "auditoria_painel_splits_yfinance.csv",
                         parse_dates=["data"])
    painel = pd.read_csv(NB / "painel_valor_intrinseco.csv")
    corte2026 = pd.read_csv(NB / "corte_2026.csv")
    aud = pd.concat([auditar(painel, splits, "painel"),
                     auditar(corte2026, splits, "corte_2026")],
                    ignore_index=True)
    aud.to_csv(AQUI / "auditoria_painel_preco_acoes.csv", index=False)
    aplicar_correcao(painel, aud[aud["origem"] == "painel"]).to_csv(
        NB / "painel_valor_intrinseco_corrigido.csv", index=False)
    aplicar_correcao(corte2026, aud[aud["origem"] == "corte_2026"]).to_csv(
        NB / "corte_2026_corrigido.csv", index=False)
    for origem, grupo in aud.groupby("origem"):
        print(origem, len(grupo), "linhas | afetadas",
              int(grupo["afetada"].sum()), "| tickers afetados",
              grupo.loc[grupo["afetada"], "stock"].nunique())
    print(aud.reindex(aud["razao_vm_corrigido_original"].sub(1).abs()
                      .sort_values(ascending=False).index)
          [["origem", "ano", "stock", "preco_original",
            "preco_corrigido", "razao_vm_corrigido_original",
            "confianca"]].head(20).to_string(index=False))
