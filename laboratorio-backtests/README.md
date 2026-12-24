# Laboratório de backtest — sem dinheiro real

Desenho inspirado nas ideias dos digests do Medium (sistema, regimes de
mercado, métricas, anti-curve-fitting), mas com regras para não se autoenganar.

## Hipótese pré-registrada

Estratégias opostas funcionam em regimes opostos:

- **Tendência** (média móvel 20 > 100): só comprado em tendência de alta.
- **Reversão à média** (z-score de 20 dias): compra a −1,5 desvio, sai ao voltar à média.
- **Combinada com regime**: Efficiency Ratio de Kaufman (20 dias, suavizado,
  troca de regime só com 3 dias de confirmação) decide qual estratégia vale;
  regime intermediário = caixa.
- Somente comprado ou caixa. Sem short, sem alavancagem.

## Regras anti-autoengano

1. Sinal do fechamento de *t* só rende em *t+1* (sem lookahead; há teste disso).
2. Custo de 10 bps por mudança de posição (sensibilidade: 0–50 bps).
3. Parâmetros fixos definidos antes de rodar nos dados reais.
4. Walk-forward: grade de parâmetros escolhida só com o passado (3 anos),
   avaliada no ano seguinte, 8 janelas.
5. Comparação com buy & hold e com cada estratégia isolada.
6. Caixa rende uma taxa constante configurável (`--cash-annual`), porque no
   Brasil caixa a 0% pune injustamente quem fica fora do mercado. O ideal,
   numa próxima versão, é a série diária real do CDI.

## Como rodar

```bash
python backtest_lab.py --demo                     # série sintética, só valida o código
pip install yfinance
python backtest_lab.py --ticker BOVA11.SA --cash-annual 0.10
python backtest_lab.py --csv precos.csv --cash-annual 0.10
python -m unittest -v                             # 5 testes
```

Saídas em `resultados*/`: `resumo.csv`, `walk_forward.csv`,
`sensibilidade_custos.csv`, `curvas_capital.csv`.

## Primeiro resultado real: BOVA11, 2015-01-02 a 2026-12-11

2.972 pregões, preços ajustados (Yahoo Finance), custo de 10 bps,
caixa a 10%/ano constantes (ilustrativo):

| Estratégia | CAGR | Vol. | Sharpe s/ caixa | Max DD | Exposição |
|---|---|---|---|---|---|
| Buy & hold | 11,04% | 23,9% | 0,16 | −46,9% | 100% |
| Tendência | 8,14% | 16,7% | −0,02 | −20,7% | 62% |
| Reversão à média | 9,99% | 16,0% | 0,08 | −40,7% | 30% |
| Combinada (regime) | 9,52% | 13,5% | 0,04 | −31,0% | 39% |

Leitura honesta:

- **Não há alfa aqui.** Nenhuma estratégia bate o buy & hold em retorno nem em
  Sharpe sobre o caixa. O que elas entregam é **redução de risco**: menos
  volatilidade e drawdown bem menor, ao custo de ficar de fora de altas fortes
  (no walk-forward de 2025–2026, a combinada fez +15,2% contra +49,9% do B&H).
- A reversão à média acerta 76% dos trades, mas o drawdown de −40,7% mostra a
  cauda: ganha pouco muitas vezes, perde muito quando a "lateralidade" vira queda.
- A combinada gira demais: turnover de ~18×/ano. A 25 bps de custo, o Sharpe
  sobre o caixa fica negativo. Turnover é o inimigo silencioso.
- Com caixa a 0%, os CAGRs caem para 2,9–4,3% — por isso a taxa do caixa
  precisa ser realista (CDI) em qualquer conclusão no Brasil.

## Critérios para matar ou promover a hipótese

Matar, se após os refinamentos abaixo ela continuar sem bater o buy & hold em
Sharpe sobre o CDI fora da amostra. Promover a paper trading somente se:

- walk-forward positivo em Sharpe sobre o CDI na maioria das janelas;
- resultado sobreviver a 25 bps de custo;
- vizinhança de parâmetros estável (não só um ponto ótimo isolado).

## Próximos refinamentos possíveis (cada um é hipótese nova, exige novo teste)

1. Caixa com CDI diário real em vez de taxa constante.
2. Reduzir turnover: rebalanceamento semanal, banda morta no z-score,
   confirmação maior de regime.
3. Testar em outros ativos (ações líquidas individuais, IVVB11, FIIs) —
   um único ativo é amostra pequena e sujeita a sorte de período.
4. Volatilidade-alvo (position sizing) em vez de tudo-ou-nada.
5. Imposto de renda sobre ganhos e come-cotas do caixa, ignorados até aqui.

Nada aqui é recomendação de investimento. É um laboratório para aprender
data science aplicada e descobrir, com números, onde as ideias do Medium
se sustentam e onde viram marketing.

## v2: classificador de entradas (regressão logística)

`ml_classifier.py` implementa a ideia de classificar entradas: features
técnicas (retornos, distância das médias, RSI, MACD normalizado, volatilidade,
z-score, Efficiency Ratio, drawdown, volume) alimentam modelos que estimam
P(retorno em 5 pregões > +0,20%). Entra com probabilidade >= 0,55, sai < 0,45.
Walk-forward expansivo com purga do horizonte do rótulo e scaler só no treino.

Resultado fora da amostra, BOVA11, 2019-01-18 a 2026-12-04, custo 10 bps,
caixa 10%/ano:

| Modelo | AUC | Precisão entrada | CAGR | Sharpe s/ caixa | Max DD | Turnover |
|---|---|---|---|---|---|---|
| Logística C=0,1 | 0,537 | 53,7% (base 50,6%) | 14,64% | 0,30 | −40,6% | 5,8×/ano |
| Random forest | 0,556 | 55,6% | 13,49% | 0,25 | −46,9% | 3,2×/ano |
| Gradient boosting | 0,532 | 52,6% | 15,32% | 0,37 | −23,6% | 19,9×/ano |
| Buy & hold | — | — | 8,02% | 0,05 | −46,9% | 0 |
| Combinada v1 | — | — | 6,23% | −0,19 | −31,0% | 19,2×/ano |

Checagens de robustez (mesmo desenho, sem reajustar nada):

- Custos: logística a 25 bps -> CAGR 13,65%; a 50 bps -> 12,00%. Sobrevive.
- Outros ativos (horizonte 5d): logística bate o buy & hold em PETR4
  (34,3% vs 26,8% CAGR, AUC 0,535) e ITUB4 (18,6% vs 9,1%, AUC 0,543);
  perde em IVVB11 (14,8% vs 21,3%, AUC 0,478) e VALE3 (1,0% vs 9,7%,
  AUC 0,498). Ou seja: onde o AUC fica ~0,50, não há sinal; o resultado do
  BOVA11 não generaliza automaticamente.
- Horizonte do rótulo: 1d AUC 0,521; 10d AUC 0,575; 20d AUC 0,628. AUC maior
  em horizonte longo é em parte mecânico (rótulos sobrepostos e persistência
  de tendência), não necessariamente mais alfa negociável.
- Fold de 2025–2026 no BOVA11: AUC 0,400, abaixo do acaso. O sinal some e
  volta; um ano ruim de classificação é esperado e precisa ser tolerado
  sem "consertar" o modelo olhando o teste.

Interpretação: AUC de 0,54 parece pouco, mas com exposição média de 75%,
turnover moderado e caixa rendendo, um viés pequeno e persistente compõe.
Isso ainda não é prova de alfa: é um único período, preços ajustados do
Yahoo, sem imposto, caixa a taxa constante e viés de seleção de ativo.
Próximos passos honestos: CDI diário real, painel de vários ativos
(cross-section), features fundamentalistas point-in-time e meta-labeling
(o ML decide se executa o sinal de uma estratégia primária, em vez de
prever direção do zero).

## v3: meta-labeling sobre a estratégia de regime

`meta_labeling.py`: o primário (combinada de regime da v1) propõe trades;
uma logística secundária, treinada só nos trades propostos, prevê se cada
um rende acima do caixa líquido de custos e pode vetar ou dimensionar.
Walk-forward com purga pelo rótulo (trade só treina se a saída já era
conhecida antes do teste). BOVA11 fora da amostra, 2019–2026, 10 bps,
caixa 10%/ano, 74 trades propostos:

| Variante | CAGR | Sharpe s/ caixa | Max DD | Exposição |
|---|---|---|---|---|
| Primária sozinha | 6,14% | −0,20 | −31,0% | 41% |
| Meta binário (aceita p>=0,5) | 10,56% | 0,10 | −14,5% | 25% |
| Meta dimensionado | 10,24% | 0,08 | −4,9% | 7% |
| Buy & hold | 7,93% | 0,04 | −46,9% | 100% |
| Logística direta (v2) | 14,64% | 0,30 | −40,6% | 75% |
| Caixa puro (referência) | 10,00% | — | 0% | 0% |

Diagnóstico: AUC nos trades 0,576; retorno médio dos aceitos +0,46% por
trade contra −0,77% dos vetados. O filtro separa de verdade no BOVA11.

Ressalvas que importam mais que o headline:

- Boa parte do "ganho" é ficar mais em caixa rendendo 10%. Contra o caixa
  puro, o meta binário entrega só +0,56 p.p. de CAGR com drawdown de
  −14,5%. Sharpe sobre o caixa de 0,10 é modesto.
- Em PETR4/ITUB4/IVVB11 o AUC do meta ficou entre 0,44 e 0,52 e aceitos
  renderam igual ou pior que vetados; mesmo assim CAGR/DD melhoraram vs a
  primária, por redução de exposição. Filtrar sem sinal vira só "operar
  menos", o que também ajuda quando a primária é ruim.
- Amostra pequena é o gargalo: ~10 trades/ano propostos, treino começando
  com 25 trades. Com primária de tendência (21 trades em 12 anos) nem há
  amostra para treinar o meta.
- Meta-labeling não cria vantagem do nada: ele amplifica/filtra a primária.
  A logística direta da v2 continua com retorno bem maior no BOVA11, ao
  custo de drawdown de −40,6%. São perfis diferentes: v2 busca retorno,
  meta busca sobrevivência.

Próxima hipótese natural: primária melhor (ex.: reversão à média sozinha,
onde o meta cortou o drawdown de −40,7% para −12,1% mantendo CAGR ~10%)
ou painel de ativos para multiplicar o número de trades de treino.

## v4: cruzamento de EMAs otimizado por ação (Trade RAF v4 revisitado)

`ema_crossover.py` é a reexecução honesta do notebook `Trade RAF v4.ipynb`
(2021): mesmo universo de 17 ações e mesma grade (rápida 6–14 × lenta
12–42), mas walk-forward (otimiza 3 anos por Sharpe sobre o caixa, testa
o ano seguinte), custos de 10 bps, caixa a 10%/ano, preços ajustados e
carteira equiponderada. A análise completa do notebook — incluindo o bug
em `BFITX/BFITX2`, que escolhia o par pela lista da EMA única
(`bestfit`) em vez da grade de pares (`bestfitl`) — está em
`analise_trade_raf.md`. Uso: `python ema_crossover.py`; pares escolhidos
por janela em `resultados_ema_pares.csv`.

Fora da amostra 2019–2026 (12 ações com dados; 5 do universo original já
não retornam no Yahoo, o que infla todos os números — viés de
sobrevivência):

| Variante | CAGR | Vol. | Sharpe s/ caixa | Max DD |
|---|---|---|---|---|
| Fixo 9/21 | 13,80% | 12,4% | 0,34 | −17,1% |
| Otimizado por ação (walk-forward) | 16,57% | 12,5% | 0,53 | −18,0% |
| Otimizado com platô (vizinhança) | 15,86% | 12,5% | 0,48 | −18,3% |
| Um par para todas (pooled) | 14,73% | 12,6% | 0,40 | −17,9% |
| Buy & hold equiponderado | 18,80% | 21,1% | 0,47 | −37,8% |

Leitura: otimizar por ação ajudou fora da amostra (Sharpe 0,53 contra
0,34 do fixo), mas os pares mudam muito de ano para ano e a lenta bate
no teto da grade (40–42) com frequência. Contra o buy & hold, menos
retorno com metade do drawdown — o mesmo perfil "sobrevivência" das
versões anteriores. Próximos passos candidatos, em ordem: meta-labeling
sobre os cruzamentos (reutiliza a v3), universo point-in-time sem viés
de sobrevivência, e shrinkage dos pares em direção ao pooled.

## Mapa dos arquivos (ordem de leitura sugerida)

1. `backtest_lab.py` — v1: tendência, reversão e combinada com regime;
   métricas e walk-forward que os outros módulos reutilizam.
2. `ml_classifier.py` — v2: regressão logística classificando entradas.
3. `meta_labeling.py` — v3: meta-modelo filtrando os trades da v1.
4. `ema_crossover.py` + `analise_trade_raf.md` — v4: cruzamento de EMAs
   otimizado por ação, revisitando o notebook de 2021.
5. `test_*.py` — testes de cada versão (`python -m unittest -v`).

## Decisão registrada (2026-12-12): hiperparâmetros fixos

Os hiperparâmetros das regressões **não** foram otimizados — nem por grade,
nem por busca randômica. São valores fixados a priori, por decisão
anti-overfitting: logística direta com `C=0,1` (principal) e `C=1,0` como
comparação, limiares de entrada/saída 0,55/0,45; meta-labeling só com
`C=0,1`; random forest e gradient boosting rasos (profundidade 3 e 2).
Ficou confirmado em 2026-12-12: manter os parâmetros fixos por enquanto,
sem grade aninhada. Se um dia a amostra crescer ou o sinal ficar mais
forte, o desenho a revisitar é grade aninhada dentro de cada janela de
treino do walk-forward (validação temporal interna com purga, grade
logarítmica pequena de `C`, métrica AUC/log-loss — nunca CAGR).
