# Trade RAF v4 (2021) revisitado

Notebook encontrado no Drive: **Trade RAF v4.ipynb** (40 células, última
modificação em 12/07/2021), evolução de Trade RAF, v2 e v3. É um scanner
diário de 17 ações com quatro setups, cada um com parâmetros otimizados
por ação nos 3 anos anteriores:

1. EMA única com marcas de máxima/mínima (`CrMP` + `BFIT`, período 4–21);
2. **cruzamento de duas EMAs** (`xEMA` + `BFITX/BFITX2`, grade rápida
   6–14 × lenta 12–42 = 279 pares por ação);
3. Bandas de Bollinger com otimização contínua via Nelder-Mead
   (`TrBB` + `bst_par_bb`);
4. seguir tendência mensal (`tradeTT` + `bestperTT`).

A saída era o "status do dia" (Compra/Venda/Neutro) por ação e setup.

## Problemas encontrados, em ordem de gravidade

1. **Bug na escolha do par ótimo.** `BFITX` e `BFITX2` calculam
   `bestfitl` (retornos da grade de pares), mas retornam
   `prdct[bestfit.index(np.max(bestfit))]` — usando `bestfit`, a lista
   da otimização de EMA única, de outra célula. O par "ótimo" do
   cruzamento era, na prática, um índice vindo de outro problema.
2. **Otimização e avaliação nos mesmos dados.** Os parâmetros maximizavam
   o retorno total dos mesmos 3 anos exibidos como resultado. Com 279
   pares × 17 ações + Bollinger contínuo, o melhor resultado é em grande
   parte sorte de amostragem (curve-fitting / múltiplas comparações).
3. **Objetivo errado:** retorno bruto, sem risco. Nada de Sharpe,
   drawdown ou número de trades na função objetivo. O "retorno médio dos
   dias exposto" anualiza só os dias dentro e não é comparável ao
   buy & hold.
4. **Sem custos, sem caixa, sem imposto.** Turnover de cruzamento curto
   é alto; custo zero infla justamente os parâmetros mais rápidos.
5. **Preços não ajustados por dividendos** (`yf.download` padrão da
   época): penaliza ações pagadoras e distorce comparações.
6. **Viés de sobrevivência:** o universo de 17 ações foi escolhido em
   2021; hoje 5 delas (LCAM3, NEOE3, MRFG3, ENAT3, OMGE3) nem retornam
   dados no Yahoo. Testar só nas sobreviventes infla o resultado.
7. **Stop loss calculado e nunca usado** — e com escala errada:
   `Vol dfm` fixo em 0,5 gera stop a ~2% do preço; na versão calculada,
   é desvio-padrão do nível de preço, não do retorno.
8. **Fragilidades de código:** `except: pass` escondendo falhas, status
   por posição de coluna (`iloc[-1,10:12]`), EMA em loop Python com
   indexação encadeada, parâmetros ótimos hardcoded em `listBB/listX`
   sem registro de quando/como foram obtidos.

## O que já era bom

- Comparação com buy & hold e percentual de acerto por trade;
- retorno acumulado dia a dia com marcação de exposição (`Dentro`),
  com entrada rendendo a partir do dia seguinte;
- ideia de scanner multi-ação e multi-setup com status consolidado;
- gráficos de entrada/saída para inspeção visual.

## Reexecução honesta do cruzamento de EMAs

`ema_crossover.py`: mesmo universo (12 ações com dados) e mesma grade,
mas walk-forward (otimiza 3 anos por Sharpe sobre o caixa, testa o ano
seguinte), custos de 10 bps, caixa a 10%/ano, preços ajustados, carteira
equiponderada, fora da amostra 2019–2026:

| Variante | CAGR | Vol. | Sharpe s/ caixa | Max DD |
|---|---|---|---|---|
| Fixo 9/21 | 13,80% | 12,4% | 0,34 | −17,1% |
| Otimizado por ação (walk-forward) | 16,57% | 12,5% | 0,53 | −18,0% |
| Otimizado com platô (vizinhança) | 15,86% | 12,5% | 0,48 | −18,3% |
| Um par para todas (pooled) | 14,73% | 12,6% | 0,40 | −17,9% |
| Buy & hold equiponderado | 18,80% | 21,1% | 0,47 | −37,8% |

Leitura:

- **Otimizar por ação ajudou de verdade fora da amostra** (Sharpe 0,53
  contra 0,34 do fixo), o que não era óbvio. Mas os pares escolhidos
  mudam muito de ano para ano e a lenta bate no teto da grade (40–42)
  com frequência: a grade original era estreita demais do lado lento.
- Contra o buy & hold, o cruzamento entrega menos retorno com metade
  do drawdown — o mesmo perfil "sobrevivência" das outras estratégias
  do laboratório.
- O viés de sobrevivência (5 ações sumidas) infla todos os números,
  inclusive o buy & hold. Sem universo point-in-time, trate como
  evidência fraca.

## Como melhorar, baseado na análise dos notebooks

1. **Corrigir o bug e aposentar o notebook como scanner** — a versão
   mantida é o módulo `ema_crossover.py`, com testes e sem estado global.
2. **Objetivo risco-ajustado e platô, não pico:** escolher parâmetros
   pela vizinhança estável e encolher em direção ao par pooled
   (shrinkage), em vez do argmax puro por ação.
3. **Meta-labeling sobre os cruzamentos:** o cruzamento propõe, a
   logística filtra — reutiliza a v3 e ataca o excesso de trades em
   mercado lateral, que é onde o cruzamento sangra.
4. **Universo honesto:** composição histórica do Ibovespa ou lista
   point-in-time, incluindo ações que saíram; preços ajustados.
5. **Carteira, não 17 backtests soltos:** correlação entre sinais,
   limite de exposição simultânea, dimensionamento por volatilidade.
6. **Stop e saída como hipótese separada:** testar stop por ATR com
   walk-forward próprio, em vez de constante mágica não utilizada.
7. **Registro de decisão:** cada parâmetro salvo com data, janela e
   critério — o `listBB/listX` hardcoded sem proveniência é o tipo de
   coisa que torna o resultado irreprodutível.

## Grade da média lenta e eficiência de busca

`ema_grid_efficiency.py` testou expandir o teto da média lenta além de 42
e formas mais baratas de buscar. Fora da amostra 2019–2026, mesmo desenho:

| Busca | CAGR | Sharpe s/ caixa | Max DD | Combinações | Tempo de busca |
|---|---|---|---|---|---|
| Original (lenta 12–42) | 16,57% | 0,53 | −18,0% | 25.935 | 1,0 s |
| Expandida (lenta 12–120) | 15,77% | 0,46 | −17,5% | 92.625 | 3,3 s |
| Logarítmica (12–120) | 14,12% | 0,35 | −18,6% | 9.120 | 0,3 s |
| Coarse-to-fine | 13,77% | 0,33 | −18,7% | 17.546 | 0,6 s |

Variando só o teto: 42 -> Sharpe 0,53; 50 -> 0,49; 60 -> 0,49; 80 -> 0,50;
100/120 -> 0,46; 160 -> 0,41. A mediana da lenta escolhida fica em ~28–30
mesmo com teto 120, e só 2% das escolhas batem no novo teto.

Leitura: expandir a grade **piora** fora da amostra — mais combinações =
mais graus de liberdade para overfitting no treino, sem sinal novo. A
grade original funcionava também como regularização. E a eficiência
computacional não é o gargalo neste tamanho: com EMAs pré-computadas e
avaliação vetorizada, 92 mil combinações levam ~3 s. O notebook original
era lento porque recalculava DataFrames em loop Python por par. Buscas
aproximadas (log, coarse-to-fine) economizam tempo mas perdem desempenho
porque a superfície do Sharpe é "espinhosa" — o que por si só é um sinal
de alerta sobre a robustez dos picos escolhidos. A forma certa de
economizar é estatística, não computacional: grade contida, platô e
shrinkage para o par pooled.
