"""VMCM como termômetro de mercado e sinal de exposição.

Ideia original registrado no Fórum Pense Rico (2018-2021): ajustar a
constante k do PSBe maximizando a correlação com o valor de mercado
(VMCM, nome dado por djunqueira; 5,891 em abr/2019 e 6,819 em
fev/2021 nos posts originais). Aqui a pergunta é outra: o nível dessa
calibração, e a razão agregada entre valor de mercado e base PSBe,
funcionam como termômetro de valuation do mercado inteiro, capaz de
modular exposição?

Duas leituras do termômetro, nos cortes anuais de abril do painel
point-in-time CVM (2016-2025, financeiras fora, liquidez > R$ 1 mi):
1. k* de máxima correlação em log entre PSBe(k) e valor de mercado
   (o VMCM original, na nossa base menor: 17-62 empresas por corte,
   contra 200+ no Fundamentus na base original).
2. Razão VM/PSBe(k=7,65 fixo): mediana entre empresas e agregada
   (soma VM / soma PSBe). É o "quanto o mercado paga pela base".

Depois, série mensal do termômetro (razão mediana): fundamentos do
último corte de abril, valor de mercado mensal = ações do painel x
fechamento bruto do mês. Testes:
- Correlação do termômetro com retorno futuro do universo
  equiponderado e do BOVA11 em 1, 3 e 12 meses (janelas sobrepostas
  em 3/12m: significância apenas indicativa).
- Regras de exposição com z-score expansivo do log do termômetro
  (mínimo de 24 meses, sem olhar o futuro): binária (100% se z<0,
  caixa se z>=0) e linear (exposição = clip(0,5 - 0,5z, 0, 1)).
  Caixa a 10% ao ano, custo de 25 bps sobre a mudança de exposição.
  Benchmarks: universo e BOVA11 sempre investidos, mesma janela.

Limitações: universo da lista atual (sobrevivência), base pequena nos
primeiros cortes, ações constantes entre cortes (emissões/recompras
ignoradas no VM mensal), uma única década e um único regime de
juros dominante. Resultado exploratório, não regra pronta.
"""

import numpy as np
import pandas as pd
from scipy import stats

import psbe_valor_intrinseco as psbe
import valor_intrinseco_backtest as valor
from magic_backtest_cvm import baixar_precos

CAIXA_MES = 1.10 ** (1 / 12) - 1
CUSTO = 0.0025


def base_psbe(grupo: pd.DataFrame, k: float = 7.65) -> np.ndarray:
    """PSBe com RNO aproximado, como no notebook registrado."""
    rno = grupo["lucro"] / (1 - psbe.ETR) - grupo["ebit"]
    return np.array([psbe.valor_psbe(pl, rl, ll, r, k) for pl, rl, ll, r
                     in zip(grupo["patrimonio"], grupo["receita"],
                            grupo["lucro"], rno)])


def cortes_anuais(painel: pd.DataFrame) -> pd.DataFrame:
    """k* (VMCM), correlação máxima e razões VM/PSBe por corte."""
    linhas = []
    for ano, grupo in painel.groupby("ano"):
        vm = grupo["valor_mercado"].to_numpy()
        melhor_k, melhor_corr = np.nan, -np.inf
        for k in np.arange(2.0, 14.01, 0.05):
            base = base_psbe(grupo, k)
            valido = (base > 0) & (vm > 0)
            if valido.sum() < 10:
                continue
            corr = np.corrcoef(np.log(base[valido]),
                               np.log(vm[valido]))[0, 1]
            if corr > melhor_corr:
                melhor_k, melhor_corr = k, corr
        base = base_psbe(grupo, 7.65)
        valido = (base > 0) & (vm > 0)
        linhas.append({
            "ano": int(ano), "n": int(valido.sum()),
            "vmcm_k": melhor_k, "corr_max": melhor_corr,
            "razao_mediana": float(np.median(vm[valido] / base[valido])),
            "razao_agregada": float(vm[valido].sum() / base[valido].sum()),
            "margem_mediana": float((grupo["lucro"]
                                     / grupo["receita"]).median()),
        })
    return pd.DataFrame(linhas)


def serie_mensal(painel: pd.DataFrame) -> pd.DataFrame:
    """Termômetro mensal e retornos futuros do universo e do BOVA11."""
    fechamento, ajustado, _ = baixar_precos(
        sorted(painel["stock"].unique()))
    meses = pd.date_range("2016-04-30", "2026-04-30", freq="ME")
    linhas = []
    for mes in meses:
        ano_corte = mes.year if mes.month >= 4 else mes.year - 1
        grupo = painel[painel["ano"] == ano_corte]
        if grupo.empty:
            continue
        base = base_psbe(grupo, 7.65)
        razoes, retornos = [], {}
        for (stock, acoes), base_i in zip(
                zip(grupo["stock"], grupo["acoes"]), base):
            if base_i <= 0 or stock not in fechamento.columns:
                continue
            precos = fechamento[stock].loc[:mes].dropna()
            if precos.empty:
                continue
            razoes.append(acoes * precos.iloc[-1] / base_i)
            adj = ajustado[stock].dropna()
            p0 = adj.loc[:mes]
            if len(p0):
                for h in (1, 3, 12):
                    alvo = mes + pd.offsets.MonthEnd(h)
                    p1 = adj.loc[:alvo]
                    if len(p1) and p1.index[-1] > p0.index[-1]:
                        retornos.setdefault(h, []).append(
                            p1.iloc[-1] / p0.iloc[-1] - 1)
        linha = {"mes": mes, "ano_corte": ano_corte, "n": len(razoes),
                 "termometro": float(np.median(razoes))}
        for h in (1, 3, 12):
            linha[f"universo_{h}m"] = (float(np.mean(retornos[h]))
                                       if retornos.get(h) else np.nan)
            bova = ajustado["BOVA11"].dropna()
            p0, p1 = bova.loc[:mes], bova.loc[:mes
                                              + pd.offsets.MonthEnd(h)]
            linha[f"bova11_{h}m"] = (p1.iloc[-1] / p0.iloc[-1] - 1
                                     if len(p0) and len(p1) else np.nan)
        linhas.append(linha)
    return pd.DataFrame(linhas).set_index("mes")


def metricas_mensais(retornos: pd.Series) -> dict:
    """CAGR, vol, Sharpe sobre caixa e drawdown de série mensal."""
    r = retornos.dropna()
    curva = (1 + r).cumprod()
    excesso = r - CAIXA_MES
    return {
        "cagr": curva.iloc[-1] ** (12 / len(r)) - 1,
        "vol": r.std() * np.sqrt(12),
        "sharpe_caixa": (excesso.mean() / r.std() * np.sqrt(12)
                         if r.std() > 0 else np.nan),
        "drawdown": float((curva / curva.cummax() - 1).min()),
        "meses": len(r),
    }


def regras_exposicao(serie: pd.DataFrame) -> pd.DataFrame:
    """Exposição pelo z expansivo do termômetro, universo e BOVA11."""
    log_t = np.log(serie["termometro"])
    media = log_t.expanding(min_periods=24).mean()
    desvio = log_t.expanding(min_periods=24).std()
    z = (log_t - media) / desvio
    exposicoes = {
        "binaria": (z < 0).astype(float).where(z.notna()),
        "linear": (0.5 - 0.5 * z).clip(0, 1),
    }
    linhas = []
    for ativo in ("universo_1m", "bova11_1m"):
        ret = serie[ativo]
        janela = z.notna() & ret.notna()
        m = metricas_mensais(ret[janela])
        linhas.append({"ativo": ativo, "regra": "sempre_investido",
                       "exposicao_media": 1.0, **m})
        for nome, expo in exposicoes.items():
            giro = expo.diff().abs().fillna(0)
            r = (expo * ret + (1 - expo) * CAIXA_MES
                 - giro * CUSTO)[janela]
            m = metricas_mensais(r)
            linhas.append({"ativo": ativo, "regra": nome,
                           "exposicao_media": float(expo[janela].mean()),
                           **m})
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    painel = valor.carregar_painel()
    anual = cortes_anuais(painel)
    anual.to_csv("vmcm_cortes_anuais.csv", index=False)
    print("Cortes anuais (abril):")
    print(anual.round(3).to_string(index=False))

    serie = serie_mensal(painel)
    serie.to_csv("vmcm_serie_mensal.csv")
    print(f"\nSérie mensal: {serie.index.min():%Y-%m} a "
          f"{serie.index.max():%Y-%m}, {len(serie)} meses")
    print("Termômetro: mediana histórica "
          f"{serie['termometro'].median():.3f}, "
          f"último {serie['termometro'].iloc[-1]:.3f} "
          f"({serie.index[-1]:%Y-%m}), mínimo "
          f"{serie['termometro'].min():.3f} em "
          f"{serie['termometro'].idxmin():%Y-%m}, máximo "
          f"{serie['termometro'].max():.3f} em "
          f"{serie['termometro'].idxmax():%Y-%m}")

    print("\nCorrelação termômetro x retorno futuro "
          "(Spearman; 3/12m sobrepostos):")
    for h in (1, 3, 12):
        for ativo in (f"universo_{h}m", f"bova11_{h}m"):
            par = serie[["termometro", ativo]].dropna()
            rho, p = stats.spearmanr(par["termometro"], par[ativo])
            print(f"  {ativo:14s} n={len(par):3d} rho={rho:+.3f} p={p:.3f}")

    regras = regras_exposicao(serie)
    regras.to_csv("vmcm_regras_exposicao.csv", index=False)
    print("\nRegras de exposição (z expansivo, caixa 10% a.a., "
          "custo 25 bps):")
    print(regras.round(3).to_string(index=False))
