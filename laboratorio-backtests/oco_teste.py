"""Teste completo da estrategia ombro-cabeca-ombro (OCO de topo).

Pergunta de Rafael em 23/12/2026: a figura OCO, detectada
matematicamente com parametros fixos declarados antes, preve queda
apos o rompimento da linha de pescoco nas 70 empresas do universo,
abr/2020-abr/2026, precos ajustados do yfinance?

Detector (fixo)
---------------
Pivos por find_peaks com proeminencia minima de 3% do preco mediano
da serie e distancia minima de 5 pregoes, alternados topo/fundo.
Padrao de 5 pivos consecutivos: ombro E, vale, cabeca, vale,
ombro D, com cabeca acima dos dois ombros, ombros diferindo no
maximo 4%, vales diferindo no maximo 4%, simetria temporal entre
os lados (cabeca-ombroE)/(ombroD-cabeca) entre 0,5 e 2 e amplitude
cabeca/vale de pelo menos 5%.

Sem lookahead
-------------
find_peaks enxerga a serie inteira, entao um pivo so e "conhecido"
depois de confirmado. Tratamento adotado: o ombro direito so e
considerado confirmado no primeiro pregao em que o fechamento cai
pelo menos 3% abaixo dele (a mesma proeminencia do detector). O
rompimento so conta a partir dessa confirmacao. Padroes cujo
rompimento ocorreria antes da confirmacao nao viram evento, porque
na pratica ninguem saberia que a figura existia.

Rompimento e variantes
----------------------
Base: primeiro fechamento abaixo da linha de pescoco (reta pelos
dois vales, extrapolada) em ate 30 pregoes apos o ombro direito.
Variante margem: fechamento pelo menos 1% abaixo da linha.
Variante volume: rompimento base com volume do dia acima da media
dos 20 pregoes anteriores.

Medidas apos o rompimento
-------------------------
Retorno do fechamento do rompimento ate 10 e 20 pregoes depois
(esperado negativo), taxa de queda (retorno negativo), e se o alvo
classico e atingido antes de o preco voltar acima do ombro
direito, em ate 60 pregoes. Alvo classico: linha de pescoco no
rompimento menos a altura da figura (cabeca menos linha de pescoco
na altura da cabeca).

Placebo
-------
Os mesmos 5 pivos com todas as restricoes EXCETO cabeca mais alta
(cabeca abaixo ou igual ao maior ombro), mesmo rompimento e mesma
confirmacao. Se a figura importa, o OCO de verdade deve cair mais
que esse placebo geometricamente parecido. p-valor por bootstrap:
reamostra os eventos placebo no tamanho da amostra real, 1000
vezes, e conta quantas medias sao tao negativas quanto a real.
"""
import numpy as np
import pandas as pd
import yfinance as yf
from scipy.signal import find_peaks

rng = np.random.default_rng(20261223)
INICIO_EVENTOS = pd.Timestamp("2020-04-01")


def pivos(close: np.ndarray) -> list[tuple[int, float, str]]:
    """Topos e fundos alternados, proeminencia >= 3% do preco mediano."""
    prom = np.median(close) * 0.03
    topos, _ = find_peaks(close, prominence=prom, distance=5)
    fundos, _ = find_peaks(-close, prominence=prom, distance=5)
    pv = sorted([(i, close[i], "T") for i in topos]
                + [(i, close[i], "F") for i in fundos])
    alt: list[tuple[int, float, str]] = []
    for i, p, t in pv:
        if alt and alt[-1][2] == t:
            if (t == "T" and p > alt[-1][1]) or (t == "F" and p < alt[-1][1]):
                alt[-1] = (i, p, t)
        else:
            alt.append((i, p, t))
    return alt


def pescoco(pv5, j: int) -> float:
    """Valor da linha de pescoco (reta pelos vales) no pregao j."""
    (i2, v1, _), (i4, v2, _) = pv5[1], pv5[3]
    return v1 + (v2 - v1) * (j - i2) / max(i4 - i2, 1)


def eventos_papel(close, volume, datas, placebo=False):
    """Eventos OCO (ou placebo) de um papel, com as tres variantes."""
    pv = pivos(close)
    out = []
    for k in range(len(pv) - 4):
        pad = pv[k:k + 5]
        if [t for _, _, t in pad] != ["T", "F", "T", "F", "T"]:
            continue
        (i1, o1, _), (i2, v1, _), (i3, cab, _), (i4, v2, _), (i5, o2, _) = pad
        cabeca_alta = cab > o1 and cab > o2
        if placebo == cabeca_alta:
            continue  # real exige cabeca alta; placebo exige o contrario
        if abs(o1 / o2 - 1) > 0.04 or abs(v1 / v2 - 1) > 0.04:
            continue
        if not (0.5 < (i3 - i1) / max(i5 - i3, 1) < 2.0):
            continue
        if cab / min(v1, v2) - 1 < 0.05:
            continue
        # confirmacao do ombro direito: queda de 3% a partir dele
        conf = next((j for j in range(i5 + 1, len(close))
                     if close[j] <= o2 * 0.97), None)
        if conf is None:
            continue
        for variante, margem, exige_volume in [
                ("base", 0.0, False), ("margem_1pct", 0.01, False),
                ("volume", 0.0, True)]:
            rompe = None
            for j in range(conf, min(i5 + 31, len(close))):
                if close[j] >= pescoco(pad, j) * (1 - margem):
                    continue
                if exige_volume and not (
                        j >= 20 and volume[j] > np.mean(volume[j - 20:j])):
                    continue
                rompe = j
                break
            if rompe is None or datas[rompe] < INICIO_EVENTOS:
                continue
            if rompe + 20 >= len(close):
                continue
            altura = cab - pescoco(pad, i3)
            alvo = pescoco(pad, rompe) - altura
            atingiu = False
            for j in range(rompe + 1, min(rompe + 61, len(close))):
                if close[j] <= alvo:
                    atingiu = True
                    break
                if close[j] > o2:
                    break
            out.append({
                "variante": variante,
                "data_rompimento": datas[rompe],
                "ret_10d_%": 100 * (close[rompe + 10] / close[rompe] - 1),
                "ret_20d_%": 100 * (close[rompe + 20] / close[rompe] - 1),
                "alvo_atingido": atingiu,
            })
    return out


def coletar(tickers, placebo=False):
    bruto = yf.download([f"{t}.SA" for t in tickers], start="2019-01-01",
                        end="2026-04-16", auto_adjust=True,
                        progress=False, threads=True)
    linhas = []
    for t in tickers:
        try:
            sub = pd.DataFrame({
                "close": bruto["Close"][f"{t}.SA"],
                "volume": bruto["Volume"][f"{t}.SA"]}).dropna()
        except KeyError:
            continue
        if len(sub) < 300:
            continue
        for ev in eventos_papel(sub["close"].values, sub["volume"].values,
                                sub.index, placebo=placebo):
            linhas.append({"ticker": t, **ev})
    return pd.DataFrame(linhas)


def resumo(ev: pd.DataFrame, placebo: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for variante in ["base", "margem_1pct", "volume"]:
        e = ev[ev["variante"] == variante]
        p = placebo[placebo["variante"] == variante]
        linha = {"variante": variante, "n_eventos": len(e),
                 "n_placebo": len(p)}
        for h in [10, 20]:
            col = f"ret_{h}d_%"
            linha[f"ret_medio_{h}d_%"] = e[col].mean()
            linha[f"ret_mediano_{h}d_%"] = e[col].median()
            linha[f"taxa_queda_{h}d_%"] = 100 * (e[col] < 0).mean()
            linha[f"placebo_ret_medio_{h}d_%"] = p[col].mean()
            if len(e) and len(p):
                boots = [rng.choice(p[col].values, len(e)).mean()
                         for _ in range(1000)]
                linha[f"p_placebo_{h}d"] = float(
                    np.mean(np.array(boots) <= e[col].mean()))
        linha["alvo_atingido_%"] = 100 * e["alvo_atingido"].mean()
        linha["placebo_alvo_atingido_%"] = 100 * p["alvo_atingido"].mean()
        linhas.append(linha)
    return pd.DataFrame(linhas)


if __name__ == "__main__":
    universo = pd.read_csv(
        "/home/hatch/workspace/your_files/notebooks-check/"
        "corte_2026_corrigido.csv")
    tickers = universo["stock"].tolist()
    print(f"{len(tickers)} empresas")
    ev = coletar(tickers)
    pl = coletar(tickers, placebo=True)
    print(f"eventos reais: {len(ev)} | placebo: {len(pl)}")
    tab = resumo(ev, pl)
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    tab.to_csv("/home/hatch/workspace/your_files/backtest-lab/"
               "oco_teste.csv", index=False)
    ev.to_csv("/home/hatch/workspace/your_files/backtest-lab/"
              "oco_teste_eventos.csv", index=False)
