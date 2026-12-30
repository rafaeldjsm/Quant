"""Suporte/resistencia matematicos: KDE de extremos contra placebo.

Pergunta de Rafael em 23/12/2026: como determinar suporte e
resistencia matematicamente, e os niveis assim definidos revertem
mais que niveis placebo deslocados?

Desenho sem lookahead
---------------------
Universo: as 70 empresas do corte 2026 (corte_2026.csv), precos
ajustados do yfinance. Janelas rolantes nao sobrepostas: niveis
calculados com os 250 pregoes anteriores e testados nos 60
seguintes, a partir de abr/2020 ate abr/2026.

Metodos de nivel (tres variantes, mesma regua de evento):
1. kde_extremos: extremos locais (maximo/minimo de janela de 5
   pregoes, usando maxima/minima do dia) dos 250 dias de treino;
   densidade de kernel gaussiano sobre o log dos precos dos
   extremos, largura de banda h = 0,01 (1% em log); picos da
   densidade separados por pelo menos 2h e com densidade de pelo
   menos 40% do pico maximo sao os niveis (no maximo 6).
2. perfil_volume: histograma do log do fechamento ponderado por
   volume nos 250 dias, 50 faixas; picos locais com pelo menos
   40% do maximo sao os niveis (no maximo 6).
3. fractais_williams: fractais de Williams (maxima maior que as
   duas de cada lado; minima idem) agrupados em clusters de 1%;
   clusters com pelo menos 2 fractais viram nivel (no maximo 6,
   os de mais toques).

Evento: no periodo de teste, fechamento a ate 0,5% do nivel.
Se a media dos 5 fechamentos anteriores esta acima do nivel, e
toque em suporte (preco descendo ate ele); se abaixo, toque em
resistencia. So o primeiro toque por nivel a cada 10 pregoes
conta, para nao multiplicar o mesmo episodio.

Medida: retorno do fechamento do toque ate 5 e 10 pregoes depois.
Reversao = retorno positivo apos suporte, negativo apos
resistencia. Retorno "assinado de reversao" = +retorno no
suporte, -retorno na resistencia; positivo em media indica que
o nivel segura o preco.

Placebo: os mesmos niveis deslocados multiplicativamente por
exp(delta), delta sorteado por papel-janela entre 2% e 5% em
modulo, sinal aleatorio; 100 repeticoes geram a distribuicao
nula da media do retorno assinado e da taxa de reversao.
p-valor = fracao dos placebos com media >= a real.

Ressalvas: eventos de papeis e janelas diferentes nao sao
independentes (mesmo pregão afeta muitos papeis), entao o
p-valor do placebo e a referencia principal, nao um teste t.
Precos ajustados por proventos/splits; nivel em preco ajustado
nao e o numero redondo que o mercado ve na tela, o que pode
enfraquecer o efeito de coordenacao em relacao ao nivel "real".
"""
import numpy as np
import pandas as pd
import yfinance as yf

rng = np.random.default_rng(20261223)
TREINO, TESTE, PASSO = 250, 60, 60
TOL = 0.005            # toque: fechamento a ate 0,5% do nivel
H_KDE = 0.01           # largura de banda do KDE em log (1%)
COOLDOWN = 10          # pregoes entre toques no mesmo nivel
N_PLACEBO = 100
HORIZONTES = (5, 10)
INICIO_TESTE = pd.Timestamp('2020-04-15')
FIM = pd.Timestamp('2026-04-15')

corte = pd.read_csv(
    '/home/hatch/workspace/your_files/notebooks-check/corte_2026.csv')
universo = corte.sort_values('liquidez', ascending=False).stock.tolist()
bruto = yf.download([f'{t}.SA' for t in universo],
                    start='2019-01-01', end='2026-04-16',
                    auto_adjust=True, progress=False, threads=True)
dados = {campo: bruto[campo].rename(columns=lambda c: c.replace('.SA', ''))
         for campo in ['High', 'Low', 'Close', 'Volume']}


def picos(grade: np.ndarray, densidade: np.ndarray,
          max_niveis: int = 6) -> np.ndarray:
    """Picos locais da densidade, separados e fortes o bastante."""
    cand = [i for i in range(1, len(grade) - 1)
            if densidade[i] >= densidade[i - 1]
            and densidade[i] >= densidade[i + 1]
            and densidade[i] >= 0.4 * densidade.max()]
    cand.sort(key=lambda i: -densidade[i])
    escolhidos: list[int] = []
    for i in cand:
        if all(abs(grade[i] - grade[j]) >= 2 * H_KDE
               for j in escolhidos):
            escolhidos.append(i)
        if len(escolhidos) >= max_niveis:
            break
    return np.exp(grade[sorted(escolhidos)])


def niveis_kde(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    """KDE gaussiano sobre o log dos extremos locais de 5 pregoes."""
    extremos = []
    for i in range(2, len(high) - 2):
        if high[i] == high[i - 2:i + 3].max():
            extremos.append(high[i])
        if low[i] == low[i - 2:i + 3].min():
            extremos.append(low[i])
    if len(extremos) < 10:
        return np.array([])
    x = np.log(np.array(extremos))
    grade = np.linspace(x.min(), x.max(), 400)
    dens = np.exp(-0.5 * ((grade[:, None] - x[None, :]) / H_KDE) ** 2
                  ).mean(axis=1)
    return picos(grade, dens)


def niveis_volume(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """Picos do perfil de volume (log do preco, 50 faixas)."""
    x = np.log(close)
    hist, bordas = np.histogram(x, bins=50, weights=volume)
    centros = (bordas[:-1] + bordas[1:]) / 2
    # Suaviza com media movel de 3 faixas antes de procurar picos.
    suave = np.convolve(hist, np.ones(3) / 3, mode='same')
    return picos(centros, suave)


def niveis_fractais(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    """Fractais de Williams agrupados em clusters de 1%."""
    pontos = []
    for i in range(2, len(high) - 2):
        if high[i] > high[i - 2:i + 3].max() or (
                high[i] == high[i - 2:i + 3].max()
                and (high[i - 2:i + 3] == high[i]).sum() == 1):
            pontos.append(high[i])
        if low[i] == low[i - 2:i + 3].min() and (
                low[i - 2:i + 3] == low[i]).sum() == 1:
            pontos.append(low[i])
    if not pontos:
        return np.array([])
    pontos = np.sort(np.log(np.array(pontos)))
    clusters: list[list[float]] = [[pontos[0]]]
    for p in pontos[1:]:
        if p - np.mean(clusters[-1]) <= 0.01:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    fortes = [c for c in clusters if len(c) >= 2]
    fortes.sort(key=len, reverse=True)
    return np.exp([np.mean(c) for c in fortes[:6]])


def eventos(close: np.ndarray, niveis: np.ndarray,
            ini: int, fim: int) -> list[tuple[int, int]]:
    """Toques no periodo [ini, fim): (indice do dia, +1 suporte/-1 res.).

    O sinal vem de onde o preco estava antes: media dos 5
    fechamentos anteriores acima do nivel = suporte.
    """
    achados = []
    trecho = close[ini:fim]
    # Media dos 5 fechamentos anteriores a cada dia do trecho.
    csum = np.concatenate([[0.0], np.cumsum(close)])
    dias = np.arange(ini, fim)
    antes = (csum[dias] - csum[np.maximum(dias - 5, 0)]) / np.minimum(dias, 5)
    for nivel in niveis:
        hits = dias[np.abs(trecho / nivel - 1) <= TOL]
        ultimo = -COOLDOWN - 1
        for t in hits:
            if t - ultimo <= COOLDOWN:
                continue
            achados.append((int(t), 1 if antes[t - ini] > nivel else -1))
            ultimo = t
    return achados


_CACHE: dict = {}


def coletar(metodo: str, deslocamento: dict | None = None
            ) -> pd.DataFrame:
    """Eventos de todos os papeis/janelas para um metodo de nivel.

    deslocamento: dict (papel, janela) -> fator multiplicativo
    placebo aplicado aos niveis; None = niveis reais.
    """
    linhas = []
    for papel in universo:
        serie = dados['Close'][papel].dropna()
        if len(serie) < TREINO + TESTE:
            continue
        idx = serie.index
        close = serie.to_numpy()
        high = dados['High'][papel].reindex(idx).to_numpy()
        low = dados['Low'][papel].reindex(idx).to_numpy()
        volume = dados['Volume'][papel].reindex(idx).fillna(0).to_numpy()
        # Janelas: teste comeca apos 250 dias e nao antes de abr/2020.
        ini = TREINO
        while ini + TESTE <= len(close):
            if idx[ini] >= INICIO_TESTE and idx[ini] <= FIM:
                chave = (metodo, papel, ini)
                if chave not in _CACHE:
                    tr = slice(ini - TREINO, ini)
                    if metodo == 'kde_extremos':
                        _CACHE[chave] = niveis_kde(high[tr], low[tr])
                    elif metodo == 'perfil_volume':
                        _CACHE[chave] = niveis_volume(close[tr],
                                                       volume[tr])
                    else:
                        _CACHE[chave] = niveis_fractais(high[tr],
                                                         low[tr])
                niveis = _CACHE[chave]
                if deslocamento is not None:
                    niveis = niveis * deslocamento.get((papel, ini), 1.0)
                for t, sinal in eventos(close, niveis, ini,
                                        min(ini + TESTE, len(close))):
                    if idx[t] > FIM:
                        continue
                    linha = {'papel': papel, 'data': idx[t],
                             'tipo': 'suporte' if sinal > 0
                             else 'resistencia'}
                    for h in HORIZONTES:
                        linha[f'ret_{h}d'] = (
                            close[t + h] / close[t] - 1
                            if t + h < len(close) else np.nan)
                    linhas.append(linha)
            ini += PASSO
    return pd.DataFrame(linhas)


def resumo(ev: pd.DataFrame, h: int) -> dict:
    """Media do retorno assinado de reversao e taxa de reversao."""
    ev = ev.dropna(subset=[f'ret_{h}d'])
    assinado = np.where(ev['tipo'] == 'suporte',
                        ev[f'ret_{h}d'], -ev[f'ret_{h}d'])
    return {'n': len(ev), 'media_assinada_%': 100 * assinado.mean(),
            'taxa_reversao_%': 100 * (assinado > 0).mean()}


resultados = []
for metodo in ['kde_extremos', 'perfil_volume', 'fractais_williams']:
    real = coletar(metodo)
    print(f'{metodo}: {len(real)} eventos '
          f'({(real.tipo == "suporte").sum()} suporte, '
          f'{(real.tipo == "resistencia").sum()} resistencia)')
    # Placebos: um deslocamento por papel-janela, 100 repeticoes.
    chaves = [(p, i) for p in universo
              for i in range(TREINO, 3000, PASSO)]
    placebo = {h: [] for h in HORIZONTES}
    placebo_taxa = {h: [] for h in HORIZONTES}
    for rep in range(N_PLACEBO):
        desl = {k: float(np.exp(rng.choice([-1, 1])
                                 * rng.uniform(0.02, 0.05)))
                for k in chaves}
        ev_p = coletar(metodo, desl)
        for h in HORIZONTES:
            r = resumo(ev_p, h)
            placebo[h].append(r['media_assinada_%'])
            placebo_taxa[h].append(r['taxa_reversao_%'])
    for h in HORIZONTES:
        r = resumo(real, h)
        sup = real[real.tipo == 'suporte'][f'ret_{h}d'].dropna()
        res = real[real.tipo == 'resistencia'][f'ret_{h}d'].dropna()
        pl = np.array(placebo[h])
        resultados.append({
            'metodo': metodo, 'horizonte_dias': h,
            'n_eventos': r['n'], 'n_suporte': len(sup),
            'n_resistencia': len(res),
            'ret_medio_suporte_%': 100 * sup.mean(),
            'ret_medio_resistencia_%': 100 * res.mean(),
            'media_assinada_reversao_%': r['media_assinada_%'],
            'taxa_reversao_%': r['taxa_reversao_%'],
            'placebo_media_%': pl.mean(),
            'placebo_p95_%': np.percentile(pl, 95),
            'placebo_taxa_media_%': np.mean(placebo_taxa[h]),
            'p_valor_placebo': (pl >= r['media_assinada_%']).mean(),
        })
        print(f'  {h}d: assinado {r["media_assinada_%"]:+.3f}% '
              f'taxa {r["taxa_reversao_%"]:.1f}% | placebo '
              f'{pl.mean():+.3f}% p95 {np.percentile(pl, 95):+.3f}% '
              f'p={(pl >= r["media_assinada_%"]).mean():.3f}')

saida = pd.DataFrame(resultados)
saida.to_csv('suporte_resistencia_kde.csv', index=False)
print(saida.to_string(index=False))
