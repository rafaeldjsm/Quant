# Análise quantitativa

Diretório de estudo dos métodos quantitativos de investimento do Rafael:
artigos, notas e os testes que sustentam cada conclusão. Pesquisa sem
dinheiro real, sem recomendação de investimento.

## Três coisas diferentes

- **Análise quantitativa** é a técnica: seleção de modelos, backtest,
  teste nulo, auditoria de dados. É o que mora neste diretório.
- **Laboratório** (`../backtest-lab/`) é onde o código roda: scripts,
  CSVs de cada rodada, placar consolidado e pacotes datados.
- **Paper trade** é a simulação sem dinheiro, ao vivo e fora da
  amostra: carteiras fictícias acompanhadas dia a dia para testar, com
  dados que ninguém viu, o que o backtest sugeriu.

## Mapa do conteúdo

- `artigo_teste_nulo_selecao_2026-12-21.md` — artigo "Timing ou
  seleção? O teste nulo que cobra a escolha da técnica vencedora":
  por que a evidência de timing da logística (p = 0,022) não sobrevive
  quando a escolha da melhor entre sete técnicas entra no teste
  (p = 0,852).
- `testes-tecnicos-primarios/` — cópias dos scripts e CSVs dos testes
  de técnica pura, sem seleção fundamentalista, resumidos abaixo. Os
  originais continuam no laboratório; aqui é arquivo de estudo.
  Referenciados, não copiados: `cache_precos.csv` (base de preços do
  laboratório, grande e regenerável) e os CSVs de transcrição
  `resultados_2026-12-20.csv`, `resultados_tarde_2026-12-19.csv` e
  `resultados_pos_v5_2026-12-19.csv`, que ficam no laboratório e são a
  fonte dos números das varreduras e sazonalidades citados abaixo.

## Como ler os resultados

- **Critério padrão de "melhor": maior excesso** contra o benchmark,
  sempre dizendo benchmark, recorte e resultado com e sem 2020 quando
  relevante. Sharpe e drawdown são ressalva, não critério silencioso.
- **Retorno sempre em média geométrica (CAGR)**, nunca média
  aritmética.
- **Mesma régua** ao comparar métodos: mesmo universo, período, custo
  e caixa. Número de régua diferente não entra no mesmo placar.
- Caixa ilustrativo a 10%/ano e custo de 10 bps por mudança de
  exposição, salvo indicação contrária. Preços via yfinance, que não é
  fonte oficial da B3. Hiperparâmetros da logística fixos, sem
  otimização.

## Testes técnicos primários (sem seleção fundamentalista)

### Primeira família: regime no BOVA11 (12/12/2026)

`backtest_lab.py`, resultados em `resultados_bova11_caixa10/`.
Tendência por médias 20/100, reversão à média e combinada por
Efficiency Ratio de Kaufman, só comprado ou caixa, BOVA11 2015–2026,
custo de 10 bps, caixa a 10%/ano. Combinada: CAGR 9,52% contra
11,04% do buy & hold, drawdown −31,0% contra −46,9%, exposição de
39%. Conclusão honesta: sem alfa; o benefício foi redução de risco,
e o giro alto torna tudo sensível a custo.

### Logística de entradas (12/12/2026)

`ml_classifier.py`, resultados em `resultados_ml/`. Quinze
indicadores técnicos, rótulo de retorno de 5 pregões acima de
+0,20%, entra com probabilidade ≥ 0,55 e sai abaixo de 0,45,
walk-forward expansível com purga. BOVA11 fora da amostra 2019–2026:
AUC 0,537, CAGR 14,64% contra 8,02% do buy & hold, Sharpe sobre
caixa 0,30 contra 0,05, drawdown −40,6%. Bateu em PETR4/ITUB4,
perdeu em IVVB11/VALE3 com AUC perto de 0,50. Não é alfa provado —
e o artigo do teste nulo mostra o que acontece quando a escolha dela
entre as técnicas é cobrada.

### Meta-labeling (12/12/2026)

`meta_labeling.py`, resultados em `resultados_meta/`. A estratégia de
regime propõe, um modelo logístico veta. BOVA11 fora da amostra:
AUC do meta-modelo 0,576, CAGR 10,56% e drawdown −14,5%, contra
6,14% da primária sozinha e 7,93% do buy & hold. Boa parte do ganho
é mais tempo em caixa, concentrado nos períodos defensivos da
pandemia; AUC de 0,44 a 0,52 nos outros papéis.

### Cruzamento de EMAs (12/12/2026)

`ema_crossover.py`, `ema_grid_efficiency.py`, `analise_trade_raf.md`,
CSVs `resultados_ema_pares.csv` e `resultados_ema_grade.csv`.
Reexecução honesta do notebook Trade RAF v4, walk-forward 2019–2026,
12 ações sobreviventes: otimizado por ação CAGR 16,57%, Sharpe 0,53,
drawdown −18,0%; fixo 9/21, 13,80%; buy & hold 18,80%. Expandir a
grade piorou (15,77%): a grade contida funcionava como
regularização. Pares escolhidos instáveis ano a ano.

### Alinhamento preço e volume (15/12/2026)

`ema_alinhamento.py`. EMA 9/21 com inclinação de preço e de volume
por regressão em 20 pregões, cinco ativos equiponderados, 2016 em
diante. EMA pura CAGR 21,3%; só inclinação de preço positiva, 22,3%
e drawdown menor; alinhado preço e volume subindo, 16,6% com
exposição de 26%, mas bem acima do controle desalinhado (12,1%) em
exposição parecida. Volume informa sobre qualidade da tendência;
exigir volume subindo sempre custa retorno no período cheio e paga
a partir de 2022.

### Mesma régua, todos os técnicos (15/12/2026)

`comparacao_mesma_regua.py` e `.csv`. Dez ações sobreviventes,
2019 em diante, custo de 10 bps, caixa a 10%/ano. Buy & hold do
universo CAGR 20,3%; BOVA11, 8,5%. Logística 19,5% (excesso
−0,8 p.p. contra o universo, +11,0 contra o BOVA11), EMA otimizado
17,6%, EMA com inclinação 16,9%, EMA fixo 9/21 15,4%, reversão
z20 12,2%, combinada Kaufman 10,9%, tendência 20/100 10,6%.
Nenhum método bateu o buy & hold do universo em retorno absoluto; os
três primeiros empatam dentro do ruído, e o universo tem viés de
sobrevivência.

### Aceleração mês a mês (18/12/2026)

`estrategia_mes_a_mes_v2.py` e `.csv` (a v1 fica como registro).
Aceleração sobreposta fracionária: CAGR 17,3%, Sharpe sobre caixa
0,71, drawdown −12,4%, excesso −2,9 p.p. contra o buy & hold do
universo e +8,8 contra o BOVA11. É a mais eficiente por unidade de
risco da família técnica; a logística rende mais. "Melhor técnico"
sem critério é ambíguo — daí a regra do maior excesso.

### Fibonacci sistematizado com placebos (18/12/2026)

`fibonacci_sistematico.py` e `.csv`. Ressalva de régua: aplicado
sobre o top 10 fundamentalista, não é técnica pura de universo.
Janela de 60 pregões: placebo de 30% CAGR 17,3% e Sharpe 0,68;
38,2%, 16,4%; 50%, 14,2%; 61,8%, 11,7%. Nenhum nível de Fibonacci
vence os placebos vizinhos: é filtro genérico de pullback.

### Cauda de canguru de Elder (18–19/12/2026)

`cauda_canguru.py` e `.csv`, `varredura_universo.py`. Também sobre o
top 10 na versão original: 35 trades em seis carteiras, exposição
média abaixo de 1,1%, CAGR basicamente o caixa. Na varredura das 70
empresas sem filtro fundamentalista, vagas de 10% a 100%: CAGR de
9,7% a 14,2%, exposição de 4,0% a 27,1%, contra 16,9% do BOVA11.
Sinal raro demais; ampliar universo e vaga não salva.

### Varredura de todos os técnicos nas 70 empresas (19/12/2026)

`varredura_todos.py`, `varredura_logistica.py`. Sem filtro
fundamentalista, vaga de 10%, recorte abr/2020–abr/2026: tendência
20/100 CAGR 19,5% (excesso +2,6 p.p. contra o BOVA11), EMA 9/21
18,0%, logística 16,8%, Fibonacci 14,0%, cruzamento com inclinação
12,4%, aceleração 11,7%, cauda 9,7%, reversão z20 1,6%. Sem
seleção de empresas, técnica vira momentum diversificado, com
exposição de 89% a 95%; nenhuma chega aos 25,3% de GB top 10 +
logística no mesmo recorte.

### Técnicos em outros mercados (19/12/2026)

`outros_mercados.py`, 2019–2026. EMA 9/21 em bitcoin CAGR 42,6%
contra 32,5% do buy & hold, petróleo 20,5% contra 9,7%; tendência
20/100 em ouro 20,9% contra 20,0%. Nenhum método bateu o buy & hold
em S&P 500 nem em BOVA11. Tendência simples funciona onde há
tendência persistente; reversão z20 foi a pior em quase tudo.

### Sazonalidades e varejo festivo (20/12/2026)

`sazonalidades.py`, `varejo_festivo.py`, rascunho
`rascunho_post_mitos_sazonais.md`. BOVA11 2009–abr/2026, buy & hold
9,7%, sem custos de giro: sell in May CAGR 10,6% com 49% de
exposição, efeito janeiro 10,4%, Santa rally 10,1%, turn of month
14,8% com ressalvas de janela e custo não descontado. Maio é o pior
mês médio, julho o melhor. No varejo, o excesso de maio vem em boa
parte de o BOVA11 ir mal em maio, não de o varejo subir.

### Filtro de tendência com freio (20/12/2026)

`filtro_tendencia_freio.py`. Ressalva de régua: sobre GB top 10 +
logística. Exposição só com logística ligada, SMA50 subindo e
inclinação mínima de 0,05×ATR14: CAGR 12,6% (10,0% sem 2020),
exposição de ~14%, contra base de 26,6% (16,6% sem 2020). O freio
destrói o excesso: nas ações baratas e voláteis do top 10, a
recuperação começa antes de a SMA50 confirmar. Não adotado.

## Limitações

- Amostras pequenas: seis carteiras anuais na família
  fundamentalista, poucos anos fora da amostra na técnica.
- Sobrevivência residual: universos montados com empresas que ainda
  existem e têm dados no yfinance.
- yfinance não é fonte oficial; emendas de série existem, como a da
  RAIZ55 auditada em 21/12/2026 no laboratório.
- Custos simplificados, imposto de renda fora salvo indicação
  contrária, caixa a taxa ilustrativa constante.
- Vencedor escolhido depois de ver o resultado infla a evidência: é
  o tema do artigo do teste nulo e vale para todos os testes acima.

## Próximos passos

- Paper trade com braço controle, para isolar o efeito do filtro fora
  da amostra.
- Publicar as notas técnicas no site nichado, uma por método, com
  critério e recorte declarados.
- Fila de hipóteses registrada no placar do laboratório, sempre com
  a mesma régua antes de qualquer conclusão.
