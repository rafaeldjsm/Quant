# Placar consolidado — 18/12/2026

Objetivo: evitar chamar algo de "o melhor" sem dizer **melhor em quê,
em qual recorte e contra qual benchmark**. Este arquivo junta tabelas
que estavam separadas; ele não é um teste novo.

## Fundamentalista (escolha anual de ações, cortes de abril 2020–2025, top 10)

Fonte: `../notebooks-check/valor_intrinseco_resultado.csv` e
`../notebooks-check/psbe_variaveis_resultado.csv`. Custo de 25 bps
sobre o giro no rebalanceamento; sem imposto de renda.

| Critério | Método | CAGR | Sem a carteira de 2020 | Excesso vs. universo | Excesso vs. BOVA11 |
|---|---|---:|---:|---:|---:|
| Maior excesso no período cheio | Gradient Boosting estimando log(EV), 15 variáveis + setor | 28,8% | 8,8% | +14,3 p.p. | +12,0 p.p. |
| Maior CAGR sem o rebote de 2020 | Random Forest estimando log(EV) | 11,8% sem 2020 | 11,8% | +9,4 p.p. sem 2020 | +1,0 p.p. sem 2020 |
| Só variáveis do PSBe | Gradient Boosting (patrimônio, receita, lucro, RNO, margem) | 28,3% | 10,3% | +13,8 p.p. | +11,5 p.p. |
| Parcimonioso (noite de 18/12) | Gradient Boosting ou OLS com as 4 eleitas >60% dos votos (ROE, dívida líquida/EBIT, log liquidez, log receita) + log do VPL do DCF + setor | 28,7% (GB e OLS) | 9,2% (GB); 8,6% (OLS) | +14,2 p.p. (GB) | +11,8 p.p. (GB e OLS) |

Ressalva central: a carteira de abril/2020 a abril/2021 carrega o
período cheio. Sem ela, só o Random Forest bateu o BOVA11, e por
cerca de 1 p.p. ao ano.

## Técnico (exposição diária, 2019 até a data do teste, custo de 10 bps, caixa a 10%/ano)

Fontes: `comparacao_mesma_regua.csv` (15/12/2026) e
`estrategia_mes_a_mes_v2_resultado.csv` (18/12/2026). A aceleração
foi testada depois e **ainda não estava** na tabela de mesma régua;
por isso os dois "melhores" abaixo coexistem sem contradição, desde
que o critério seja dito.

| Critério | Método | CAGR | Sharpe sobre caixa | Drawdown | Excesso vs. B&H do universo | Excesso vs. BOVA11 |
|---|---|---:|---:|---:|---:|---:|
| Maior CAGR / maior excesso | Classificação logística de entrada | 19,5% | 0,66 | −21,9% | −0,8 p.p. | +11,0 p.p. |
| Maior Sharpe / menor drawdown entre os dois | Aceleração sobreposta fracionária (família mês a mês) | 17,3% | 0,71 | −12,4% | −2,9 p.p. | +8,8 p.p. |
| Referência | Buy & hold do universo | 20,3% | 0,56 | −37,1% | — | +11,9 p.p. |
| Referência | BOVA11 | 8,5% | 0,06 | −46,9% | −11,9 p.p. | — |

Leitura: a logística rende mais e tem maior excesso; a aceleração
fracionária é mais eficiente por unidade de risco e cai menos.
"Melhor técnico" sem critério é ambíguo.

## Combinação fundamentalista + técnico (18/12/2026)

Desenho: top 10 anual do Gradient Boosting log(EV), exposição diária
de cada ação modulada pelo sinal técnico, resto em caixa a 10%/ano,
custo de 10 bps por mudança de exposição. Script:
`fundamentalista_tecnico.py` (passou a salvar
`fundamentalista_tecnico_resultado.csv` ao rodar; os números abaixo
são os da execução de 18/12/2026 registrada no chat).

| Carteira | CAGR | Sem 2020 | Volatilidade | Sharpe sobre caixa | Drawdown |
|---|---:|---:|---:|---:|---:|
| Fundamentalista puro | 29,0% | 11,8% | 27,6% | 0,71 | −32,6% |
| Fundamentalista + logística | 25,7% | 15,6% | 16,0% | 0,91 | −17,0% |
| Fundamentalista + EMA 9/21 | 22,2% | 10,5% | 17,2% | 0,70 | −24,8% |
| Fundamentalista + aceleração | 19,2% | 10,8% | 15,7% | 0,59 | −22,4% |

Leitura: só a logística melhorou a eficiência da carteira
fundamentalista (Sharpe 0,71 → 0,91, drawdown pela metade, CAGR sem
2020 maior), ao custo de CAGR menor no período cheio. EMA e
aceleração reduziram risco cobrando retorno na mesma proporção ou
mais. Amostra pequena: seis carteiras anuais; não é prova de alfa
futuro nem recomendação de investimento.

## Cauda de canguru de Elder sobre o top 10 do GB (18/12/2026)

Proxy operacional em `cauda_canguru.py`: amplitude ≥ 2× a mediana
de 20 dias, pavio inferior ≥ metade da amplitude e fechamento no
terço superior; entrada no fechamento seguinte ao sinal, stop no
meio do pavio, vaga de 10% por papel e resto em caixa a 10%/ano.
Resultado completo em `cauda_canguru_resultado.csv`. O texto
explicativo não chegou ao Rafael na primeira entrega; ao conferir
o script, o timing e a contagem de trades foram corrigidos antes
de reportar (a posição rende só depois do fechamento de entrada e
só contam trades dentro das janelas anuais do top 10).

| Prazo | CAGR | Sem 2020 | Excesso vs. BOVA11 | Sharpe s/ caixa | Drawdown | Exposição média | Trades | Retorno médio/trade |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 dias | 10,2% | 10,0% | −6,6 p.p. | 0,12 | −0,9% | 0,5% | 35 | +0,33% |
| 5 dias | 9,4% | 9,3% | −7,3 p.p. | −0,35 | −0,9% | 0,7% | 34 | −0,88% |
| 10 dias | 9,1% | 8,9% | −7,6 p.p. | −0,44 | −1,0% | 1,1% | 34 | −1,30% |

Leitura: o sinal é raro demais para modular a carteira — 35
trades em seis carteiras anuais, exposição média abaixo de 1,1%,
então o CAGR é basicamente o caixa. Exigir divergência de alta do
MACD deixou um único trade, sem valor estatístico. Como gatilho
de entrada sobre as escolhas do GB, nesta definição, não compete
com a logística (CAGR 25,3%, Sharpe 0,90, exposição muito maior).

## Rodadas da noite de 18/12/2026 (pacotes v18–v23, consolidadas depois)

Mesma régua fundamentalista: cortes de abril 2020–2025, top 10 salvo
indicação contrária, custo de 25 bps sobre o giro, sem imposto de
renda. Fontes: `../notebooks-check/valor_com_vpl_dcf.csv`,
`valor_eleitas_60.csv`, `multiplo_setor_roic.csv`,
`multiplo_cluster_roic.csv`, `pares_descorrelacionados_resultado.csv`
e `qualidade_statusinvest_resultado.csv` (os quatro últimos CSVs
foram gerados na consolidação, reexecutando os scripts; os números
conferem com os reportados no chat).

| Teste | Melhor variante do teste | CAGR | Sem 2020 | Excesso vs. BOVA11 | Leitura |
|---|---|---:|---:|---:|---|
| Base 15 var. + log do VPL do DCF (nível) | Ridge 17,2% (único que ganha); GB cai para 26,6% e RF para 24,8% | — | 7,2% (GB) | +9,7 p.p. (GB) | VPL em nível é redundante (correlação 0,80 com log(EV)) e carrega ruído das premissas do DCF |
| Base 15 var. + desconto do DCF (VPL/preço) | Random Forest | 31,3% | 14,2% | +14,5 p.p. | **Não entra no placar de "melhor"**: o desconto contém o preço no denominador e o alvo log(EV) também, risco de vazamento mecânico |
| Eleitas >60% dos votos + log VPL DCF | GB e OLS empatados | 28,7% | 9,2% (GB) | +11,8 p.p. | Empata o modelo completo (28,8%) com 5 variáveis em vez de 15; candidato parcimonioso |
| EV/EBIT estimado dentro do setor (ROIC/ROE) | Regressão só ROIC, top 10 | 15,8% | 2,9% | −1,1 p.p. | Mediana de 3 empresas por setor-ano: regressão instável. A variante um-por-setor com ROIC fez 20,1% mas beta 4,16 e −10,2% sem 2020, não comparável |
| EV/EBIT dentro de 10 clusters, maior desconto de cada um | Regressão ROIC+ROE | 15,4% | 2,1% | −1,5 p.p. | Forçar um papel por cluster dilui o sinal de valor |
| 5 pares mais descorrelacionados do ano anterior (curiosidade) | — | 9,9% | 0,6% | −7,0 p.p. | Descorrelação passada é diversificação, não sinal de retorno |
| Checklist de qualidade estilo Status Invest (12 votos) | Top 10 por votos | 12,6% | −0,5% | −4,3 p.p. | Quanto mais qualidade, pior: 9+ votos 9,9%, 10+ votos 0,7%. Qualidade sem desconto é consenso precificado |

Conclusão da noite: nenhum teste novo superou os dois modelos
fundamentalistas da tabela inicial — o completo (GB, 15 variáveis,
28,8%, excesso +12,0 p.p. vs. BOVA11) e o parcimonioso (eleitas
>60% + log VPL do DCF, 28,7%, excesso +11,8 p.p.). O único número
acima deles, base + desconto do DCF (RF 31,3%), fica fora do placar
pela ressalva de vazamento mecânico acima. Sem a carteira de 2020,
o maior CAGR continua sendo o do Random Forest completo (11,8%),
único acima do BOVA11 nesse recorte (+1,0 p.p.).

## Rodadas finais da noite de 18/12/2026 (pacotes v24–v26, consolidadas depois)

| Teste | Resultado | Leitura |
|---|---|---|
| Transformações tipo Box-Cox e interações em OLS/Ridge (`../notebooks-check/transformacoes_boxcox.csv`) | Único ganho claro: base 15 variáveis, Ridge com todas as potências, CAGR 24,6% → 26,8%; nas eleitas, linear continua melhor (OLS 27,7%, Ridge 27,9%) | Não supera os dois modelos fundamentalistas (28,7–28,8%). Rafael quer estudar Box-Cox/Yeo-Johnson mais a fundo depois, não agora (18/12/2026) |
| Top 20 do GB, vaga de 10% por sinal até acabar o saldo (`fundamentalista_top20_10pct.csv`) | Logística 23,5% de CAGR, Sharpe 0,63, exposição média 82%, 8,2 posições médias | Ampliar o funil não ajudou a logística (top 10 com 10%: 25,3%, Sharpe 0,90): diluição pelos ranks 11–20 |
| Fundamentalista puro sem rebalancear para equiponderado, pesos derivando, venda só ao sair do top 20 (mesmo CSV, linha `pura_top5`) | CAGR 31,4%, sem 2020 11,6%, Sharpe 0,80, drawdown −35,9% | **Régua diferente** da tabela fundamentalista anual (execução diária da família fundamentalista+técnico, sem rebalanceamento anual): não substitui o "melhor fundamentalista" de 28,8% na régua anual; é o melhor número da família de execução diária e operacionalmente mais simples, ao custo de concentração nos vencedores |
| Fibonacci sistematizado com placebos (`fibonacci_sistematico.csv`, janela de 60 pregões) | Placebo 30%: 17,3%, Sharpe 0,68; 38,2%: 16,4%; 50%: 14,2%; 61,8%: 11,7% | Nenhum nível de Fibonacci vence os placebos vizinhos: é filtro genérico de pullback, abaixo da logística (Sharpe 0,90) |

Resumo entregue ao Rafael no fim da noite de 18/12/2026, com critério
e recorte: melhor fundamentalista na régua anual é o GB completo
(28,8%), empatado na prática com o parcimonioso (28,7%); melhor
combinação fundamentalista+técnico é GB top 10 + logística de
entrada com vaga de 10% (Sharpe 0,90–0,91, drawdown −17,0%); deixar
os pesos derivarem rendeu mais que rebalancear para equiponderado
na execução diária (31,4% vs. 29,0%), com a ressalva de concentração.

## Teste nulo de entradas GB + logística (19/12/2026)

Conceito trazido pelo Rafael a partir do `nulls.random_trade_null`
da biblioteca `overfit-audit` 0.4.0 (alpha, publicada em
18/12/2026, https://pypi.org/project/overfit-audit/): fixar as
regras da operação e sortear só as entradas, para separar timing
de deriva de mercado. A biblioteca não foi usada (alpha, código
não auditado aqui); o conceito foi implementado de forma própria
e auditável em `teste_nulo_entradas.py`, sobre o desenho já
existente da combinação GB top 10 + classificação logística de
entrada (vaga de 10% por papel, caixa a 10%/ano, custo de 10 bps
por mudança de exposição, cortes de abril 2020–2025).

Desenho do nulo: para cada papel e cada janela anual, a série de
exposição (0/1) é deslocada circularmente por um número aleatório
de pregões (uniforme entre 1 e n−1, independente por papel-ano,
seed 42, 1.000 repetições). Isso preserva exatamente os dias
expostos de cada papel-ano (logo a exposição média), a duração e
a ordem dos blocos de exposição e o número de transições (logo o
custo total de giro, calculado circularmente no nulo); quebra só
o alinhamento entre exposição e retornos. Limitação: o sorteio
independente por papel também quebra a sincronia de exposição
entre papéis, então o nulo é um pouco mais aleatório que um nulo
de timing puro com deslocamento comum no ano.

| Métrica | Real | Nulo: média | Nulo: mediana | Nulo: p5 | Nulo: p95 | Percentil do real | P-valor unilateral |
|---|---:|---:|---:|---:|---:|---:|---:|
| CAGR | 25,83% | 19,05% | 18,94% | 13,72% | 24,49% | 97,8 | 0,022 |
| Sharpe sobre caixa | 0,920 | 0,606 | 0,602 | 0,298 | 0,906 | 95,3 | 0,047 |
| Drawdown | −17,02% | −20,08% | −19,62% | −26,80% | −14,82% | 78,0 | 0,220 |
| Exposição média | 44,97% | 44,97% | 44,97% | 44,97% | 44,97% | — | — |

Fonte: `teste_nulo_entradas_resultado.csv` (distribuição completa
em `teste_nulo_entradas_distribuicao.csv`). A exposição média
idêntica prova a mesma dose de mercado: real e nulos diferem só
por onde os blocos de exposição caem no calendário. Nota de
reprodução: a reexecução de 19/12 deu CAGR 25,83% e Sharpe 0,920,
contra 25,32% e 0,896 registrados em 18/12
(`fundamentalista_tecnico_resultado.csv`), com drawdown idêntico
(−17,02%); a diferença pequena é compatível com revisão de
preços ajustados no yfinance entre as execuções, já que desenho,
escolhas e fórmulas são os mesmos.

Leitura honesta: há evidência moderada de timing de verdade na
logística sobre estas seis carteiras — entradas deslocadas ao
acaso, com a mesma exposição, renderam mediana de 18,94% de CAGR
e Sharpe 0,602, e só 2,2% dos nulos igualaram ou superaram o CAGR
real (4,7% no Sharpe). Ou seja, boa parte do resultado é deriva
mais seleção fundamentalista (o nulo já rende ~19% ao ano), mas o
alinhamento das entradas acrescentou cerca de 7 p.p. de CAGR
sobre a mediana do acaso neste recorte. O drawdown real, porém,
não é excepcional contra o acaso (p = 0,220): cair menos foi em
boa parte efeito de estar só 45% exposto, não de escolher os dias
certos. O que o teste não prova: não corrige a seleção da
logística entre as várias técnicas testadas nesta semana (quem
escolhe o vencedor depois do fato infla qualquer p-valor), não
amplia a amostra (seis carteiras anuais, com 2020 pesando), e não
diz nada sobre retorno futuro. Pesquisa sem dinheiro real, não é
recomendação de investimento.


## Rodadas da tarde de 19/12/2026 (consolidadas depois, pacote v5)

Fonte única desta seção: `resultados_tarde_2026-12-19.csv`
(transcrição dos valores reportados no chat em 19/12/2026, com o
script de cada teste; os scripts de varredura imprimem no terminal
e ainda não salvam CSV próprio). Recorte salvo indicação contrária:
abr/2020–abr/2026, caixa a 10%/ano, custo de 10 bps.

| Teste | Resultado | Leitura |
|---|---|---|
| Duração das operações da logística no top 10 GB (`duracao_operacoes.csv`) | Trade médio ~25 pregões, mediana ~14; 47–100 dias ativos/ano | O rótulo já é retorno total de 5 pregões > +0,20%, não ganho do dia; o peso operacional é olhar o sinal todo dia |
| Hurdle 0,5% vs. 0,2% no top 10 | 0,5% rende menos em 5 de 6 carteiras | 0,2% cobre caixa+custos em 5 pregões (~0,19%); subir o hurdle perde movimentos moderados |
| Hurdle no top 20 GB, vaga de 10% por sinal (`hurdle_top20.py`) | CAGR 23,6% (0,2%), 21,0% (0,5%), 15,2% (1,0%); sem 2020, 0,5% lidera por pouco (11,4% vs. 10,5%) | Pelo maior excesso no período cheio, 0,2% continua; dias ativos não caem (52–126/ano) |
| Campeãs mensais, 50 mais líquidas (`campeas_mensais_resultado.csv`) | Classificador CAGR −1,2% sem custos de giro; momentum 9,2%; universo 9,9%; BOVA11 14,8%; acertos 2,49/10 vs. 2,0 do acaso | Rótulo relativo e extremo premia volatilidade; sinalzinho de persistência sem valor econômico |
| Varredura da cauda de canguru nas 70 empresas, vagas de 10% a 100% (`varredura_universo.py`) | CAGR 9,7% → 14,2%; exposição 4,0% → 27,1%; BOVA11 16,9% | Ampliar universo e vaga não salva: sinal raro demais e, fora do filtro GB, de pior qualidade |
| Varredura de todos os técnicos nas 70, vaga de 10% (`varredura_todos.py`, `varredura_logistica.py`) | Tendência 20/100 19,5% (excesso +2,6 p.p. vs. BOVA11), EMA 9/21 18,0%, logística 16,8%, Fibonacci 14,0%, cruzamento+inclinação 12,4%, aceleração 11,7%, cauda 9,7%, reversão z20 1,6% | Sem filtro fundamentalista, técnica vira momentum diversificado (exposição 89–95%, exceto aceleração e cauda); nenhuma chega aos 25,3% de GB top 10 + logística |
| Varredura concentrada, vagas de 10%–100% (`varredura_todos_pesos.py`) | Melhor vaga por método: EMA 9/21 a 50% com 48,8%, Fibonacci a 100% com 37,2%, tendência a 20% com 25,2% | **Não entra no placar de "melhor"** sem o teste abaixo: vaga grande é dependência de caminho |
| Dependência de caminho da EMA 9/21 a 50% (`dependencia_caminho.py`) | Liquidez 48,1%; alfabética 10,1%; 30 filas aleatórias: mediana 12,2%, de −6,0% a +30,3% | Os 48,8% eram propriedade da fila por liquidez, não do método; o típico fica abaixo do BOVA11. O gráfico EMA 50% vs. BOVA11 (10,5x vs. 2,6x) mostra esse caminho específico |

Conclusão da tarde: nada desloca o placar anterior. Pelo maior
excesso, o melhor continua sendo GB top 10 + logística de entrada
com vaga de 10% (CAGR 25,3%, Sharpe 0,90, drawdown −17,0% no
recorte abr/2020–abr/2026), e o fundamentalista puro segue o maior
CAGR da família diária sem rebalanceamento equiponderado (31,4%,
régua diferente, ver seção de 18/12). Concentrar vaga para
competição compra variância, não método: a mediana da fila
aleatória da EMA concentrada (12,2%) é o número honesto para
comparar, não os 48,8% da fila vencedora.


## Rodada pós-v5 de 19/12/2026 (consolidada à noite, pacote v6)

Fonte única desta seção: `resultados_pos_v5_2026-12-19.csv`
(transcrição dos valores reportados no chat em 19/12/2026 depois do
pacote v5; os quatro scripts imprimem no terminal e ainda não salvam
CSV próprio). Caixa a 10%/ano quando fora, salvo indicação contrária.

| Teste | Resultado | Leitura |
|---|---|---|
| Técnicos em outros mercados, 2019–2026 (`outros_mercados.py`) | EMA 9/21: bitcoin 42,6% (B&H 32,5%), petróleo 20,5% (9,7%); tendência 20/100: ouro 20,9% (20,0%), USD/BRL 4,9% (3,4%); nenhum método bateu B&H em S&P 500 (15,2%) nem BOVA11 (11,6%) | Tendência simples funciona onde há tendência persistente; reversão z20 foi a pior em quase tudo |
| Classificadores em outros mercados, 2019–2026 (`classificadores_mercados.py`) | Logística/RF/GB atrás da EMA em bitcoin (23,0/27,2/26,2% vs. 42,6%) e petróleo; GB liderou em USD/BRL (9,6%) e BOVA11 (13,5% vs. B&H 11,6%); RF no ouro defensivo (15,8%, Sharpe 0,75, drawdown −9%, exposição 19%) | Rótulo de 5 pregões é curto demais para tendências de meses; classificador adiciona onde o sinal é fraco e multidimensional, como nas ações brasileiras |
| LSTM como entrada no GB top 10 (`lstm_entrada.py`) | CAGR 12,1%, Sharpe sobre caixa 0,30, drawdown −7,9%, contra 25,3%, 0,90 e −17,0% da logística | Defensiva demais, perto do caixa; implementação enxuta (16 unidades, 3 variáveis, sem ajuste fino) — direção esperada com amostra pequena |
| Limiares da logística, entrada/saída (`limiares_logistica.py`) | Atual 0,55/0,45: CAGR 27,0%, sem 2020 17,0% (melhor sem 2020), 54–128 ops/ano; 0,55/0,35 empata no cheio (27,4%) com 9–22 ops/ano, mas cai sem 2020 (13,7%); sem histerese piora (23,6%, 227–462 ops/ano) | Exploração registrada, sem adoção: hiperparâmetros seguem fixos por decisão do Rafael; pelo maior excesso sem 2020, 0,55/0,45 continua |

Conclusão pós-v5: nada desloca o placar. Pelo maior excesso, o melhor
segue GB top 10 + logística de entrada com vaga de 10% (CAGR 25,3%
no recorte abr/2020–abr/2026; 27,0% na reexecução dos limiares, mesma
configuração 0,55/0,45 — diferença compatível com revisão de preços
ajustados, como já registrado no teste nulo).


## Rodada de 20/12/2026 (manhã, pacote de 20/12; placar atualizado depois)

Fonte única desta seção: `resultados_2026-12-20.csv` (transcrição
dos valores reportados no chat em 20/12/2026; os scripts imprimem
no terminal e ainda não salvam CSV próprio). Recorte salvo
indicação contrária: cortes anuais de abril, caixa a 10%/ano,
custo de 10 bps; BOVA11 CAGR 16,9% (10,8% sem 2020) no recorte
abr/2020–abr/2026.

| Teste | Resultado | Leitura |
|---|---|---|
| Menor EV/EBIT por setor (`menor_ev_ebit_setor.py`) | CAGR 15,9% (2,8% sem 2020); 2 menores/setor 14,9%; com ROE positivo 13,5%; 10 menores EV/EBIT geral 21,2% (8,3% sem 2020) | Forçar diversificação setorial dilui o sinal, como nos testes de cluster/setor; o desconto mora concentrado |
| Evento dividendo (`evento_dividendos.py`) | 829 datas ex das 50 mais líquidas: excesso médio +0,96% em −5 a −1 pregões, −2,06% no dia ex, nada depois | Dividend capture clássico; ganho líquido provável pequeno após custos/IR |
| Evento anúncio DFP (`evento_resultados.py`) | 303 anúncios: excesso +2,30% em −5 a +5 pregões, 58% positivos; alta antes (+1,14%) e drift depois | Prêmio do anúncio existe no recorte; ressalvas: sazonalidade fev–abr, data CVM nem sempre é quando o mercado soube, sobrevivência |
| Backtest anúncio só DFP (`backtest_anuncio.py`) | Vaga 10%: CAGR 10,7%, exposição 7%, drawdown −31,2% | Prêmio por evento não vira carteira: exposição baixa e concentração na temporada |
| Backtest anúncio ITR+DFP (`backtest_anuncio_itr.py`) | 2.691 eventos; vaga 10%: 18,8%, Sharpe 0,54, exposição 36%; vaga 20%: 19,6%; vaga 50%: 6,8% (dependência de caminho) | Melhor que varredura técnica pura, abaixo de GB + logística; data real conhecida só depois |
| Anúncio só no top 10 GB (`backtest_anuncio_gb.py`) | 211 eventos; vaga 10%: CAGR 20,9%, Sharpe 1,06, drawdown −6,9%, exposição 14%; vaga 20%: 27,5%, Sharpe 1,22; vaga 50%: 33,5% | Candidato complementar mais sério até aqui, **com lookahead de data**; vaga 50% carrega dependência de caminho e não entra como "melhor" sem esse registro |
| Anúncio GB com data assumida (`backtest_anuncio_gb_data_assumida.py`) | ITR assumido 43 dias após o trimestre (mediana real; 84% entregam antes do prazo legal de 45 dias): vaga 10% cai para 16,9% (Sharpe 0,63, drawdown −7,8%); vaga 20%: 22,7% | Cerca de metade do excesso da vaga de 10% era precisão de data; resultado prático com calendário divulgado ficaria entre data assumida e data real. Complementar de baixa exposição, não substituta |
| Inclinação das médias na logística (`logistica_inclinacao.py`) | Inclinação 5d de EMA9/21/50 e SMA20: CAGR 27,4% vs. 26,8–27,0% da base; sem 2020, 16,7% vs. 16,8–17,0% | Ganho pequeno e só com 2020; sinal já capturado por variáveis correlacionadas |
| Inclinação longa + volume (`logistica_inclinacao_longa.py`) | Inclinações 10/20d + inclinação do volume: CAGR 27,6%; sem 2020, 16,3% | Piora sem 2020; tendência pagou em 2020–2021 e cobrou depois |

Decisão do Rafael em 20/12/2026: **manter a estratégia anterior**
(GB top 10 + logística base, sem inclinação), que é a do paper
trading a partir de 21/12/2026. Conclusão da rodada: pelo maior
excesso, o melhor segue GB top 10 + logística com vaga de 10%
(CAGR 25,3% no recorte original; 27,0% na reexecução de
20/12/2026, diferença compatível com revisão de preços
ajustados). O prêmio do anúncio com filtro GB entra como
candidato complementar registrado, com a ressalva de data; a
inclinação fica registrada como não adotada.


## ADVFN e fundamentalista puro por tamanho, 20/12/2026 (pacote v3)

Comparação pedida pelo Rafael depois da rodada da manhã:
fundamentalista puro GB, equiponderado, rebalanceamento anual em
abril, sem filtro técnico, abr/2020–abr/2026. Fonte:
`resultados_2026-12-20.csv` (linhas `gb_puro_top*`).

| Papéis | CAGR | Sem 2020 | Excesso vs. BOVA11 (16,9%; 10,8% sem 2020) |
|---|---:|---:|---:|
| Top 5 | 30,4% | 10,7% | +13,5 p.p.; −0,1 p.p. sem 2020 |
| Top 6 | 24,1% | 6,5% | +7,2 p.p.; −4,3 p.p. sem 2020 |
| Top 10 | 29,4% | 9,2% | +12,5 p.p.; −1,6 p.p. sem 2020 |
| Top 20 | 21,9% | 7,9% | +5,0 p.p.; −2,9 p.p. sem 2020 |

Régua diferente do drift top 20 de 18/12 (31,4%, sem rebalancear,
vende só ao sair do top 20): aqui há rebalanceamento equiponderado
anual. Sem 2020, nenhum tamanho do puro bate o BOVA11; o excesso
histórico mora em 2020.

Carteiras fictícias ADVFN montadas em 20/12/2026, a pedido dele:

- **Quant_fund** (nova, R$ 100.000 fictícios): espelho estático do
  paper trading, 9 posições do top 10 GB com sinal positivo
  (RAIZ55 724, ALLD3 1.315, POSI3 3.030, RIAA3 1.919, LJQQ3 9.345,
  HBOR3 8.620, HAPV3 1.776, BRAV3 952, JALL3 4.950), R$ 89.974,42
  investidos e R$ 10.025,58 em caixa (vaga da JSLG3). A ADVFN não
  segue o sinal da logística sozinha: sem atualização manual, ela
  diverge do paper quando um sinal virar.
- **VLPA** (carteira de 2019 do valuation VPA/LPA, planilha
  `VALUATION LPA VG` no Drive): posições antigas vendidas a preço
  atual; caixa real era R$ 15.848,91 (não os ~R$ 798 da tela), total
  R$ 94.495,91 ao custo. Remontada como braço agressivo e diferente
  da Quant_fund: **top 5 puro do GB, exposição total, sem timing**
  (RAIZ55 1.368, ALLD3 2.486, POSI3 5.727, RIAA3 3.627,
  LJQQ3 17.666; caixa R$ 25,52; R$ 94.359,11 a mercado). Regra:
  não vender por sinal da logística; revisar só no corte anual de
  abril de 2027. Concentrar compra variância e chance de cruzar os
  R$ 100 mil, não excesso esperado maior — registrado a pedido dele
  como experimento A/B: mesma seleção GB, Quant_fund com timing e
  caixa, VLPA concentrada e sempre exposta.


## Varejo festivo e sazonalidades clássicas, 20/12/2026 (pacote v4)

Perguntas do Rafael depois do pacote v3. Scripts:
`varejo_festivo.py` e `sazonalidades.py`; linhas
`varejo_festivo_*` e `sazonal_*` em `resultados_2026-12-20.csv`.
Recortes próprios, diferentes do abr/2020–abr/2026 do placar:
varejo jan/2015–abr/2026 (BOVA11 13,4% de CAGR), sazonalidades
no BOVA11 2009–abr/2026 (buy & hold 9,7%). Caixa a 10%/ano
quando fora; sem custos de giro. Nada disso desloca o melhor
pelo maior excesso; é material de estudo/post, a pedido dele.

Varejo festivo (cesta MGLU3, LREN3, CEAB3, VIVA3, LJQQ3, SBFG3,
ALPA4, AMER3): excesso mensal nov–dez +0,16%, dezembro +1,40%,
maio +3,78%, junho −0,57%. Como estratégia (cesta só no mês,
caixa no resto): só maio CAGR 12,0% (Sharpe 0,22, DD −17,0%),
nov–dez 12,0% (DD −47,5%), só dezembro 12,1%, maio+dezembro
14,2% (Sharpe 0,32). O excesso de maio vem em boa parte de o
BOVA11 ir mal em maio (sell in May), não de o varejo subir:
excesso relativo não é retorno absoluto.

Sazonalidades no BOVA11: sell in May (dentro nov–abr) CAGR
10,6% com 49% de exposição vs. 9,7% do buy & hold — funciona
no sentido fraco; maio é o pior mês (−1,64% médio), julho o
melhor (+2,92%). Efeito janeiro 10,4% e Santa rally 10,1% são
caixa com um mês de bolsa. Fora às segundas 12,2%; só segundas
7,5%. Fora em outubro 8,3% (outubro aqui é bom, +2,01%).
Destaque: turn of month (dias corridos 28–31 e 1–3) CAGR 14,8%,
Sharpe 0,44, DD −14,9%, exposição 21% — ressalvas: janela em
dias corridos é aproximação grosseira e custos de giro mensal
não estão descontados. Rafael quer usar a série no repo/site
GitHub no futuro; rascunho em `rascunho_post_mitos_sazonais.md`,
nada publicado.


## VMCM como termômetro e filtro de tendência com freio, 20/12/2026

Duas rodadas posteriores ao pacote v4 que estavam no CSV de
20/12/2026 e no chat, mas ainda não nesta seção do placar.
Registro fechado em 20/12/2026 à tarde, sem mudar nenhum número.

| Teste | Resultado | Leitura |
|---|---|---|
| VMCM/PSBe como termômetro de exposição (`vmcm_termometro.py`) | 97 meses, z-score expansivo da razão mediana VM/PSBe, caixa a 10%/ano: regra binária CAGR 18,8%, Sharpe 0,61, drawdown −12,2%, exposição 63%; regra linear 17,9%, Sharpe 0,59, −11,7%, exposição 61%; BOVA11 sempre 10,5% no mesmo recorte | Valuation agregado modulando exposição funcionou no recorte, mas a base PSBe não é especial: P/VP mediano do universo, na mesma regra linear, fez 20,6%, Sharpe 0,93, −9,6%. Um ciclo só, caixa alto ajuda quem fica fora, sobrevivência residual |
| Filtro de tendência com freio sobre GB top 10 + logística (`filtro_tendencia_freio.py`) | Exposição só com logística ligada E SMA50 subindo contra 10 pregões atrás, fechamento acima da SMA50 e inclinação por barra ≥ 0,05×ATR14 (limiar fixado antes): CAGR 12,6% (10,0% sem 2020), exposição ~14%, contra base 26,6% (16,6% sem 2020), exposição ~49%. Sensibilidade 0,10×ATR14: 13,0% (11,4% sem 2020), exposição ~8% | O freio destrói o excesso: nas ações baratas e voláteis do top 10, a recuperação começa antes de a SMA50 confirmar. Não adotado; nada desloca GB top 10 + logística base pelo maior excesso |

## Fila de hipóteses registrada em 20/12/2026 (não testadas)

Origem: post de lista de papers trazido pelo Rafael em
20/12/2026 e análise dos posts públicos de @ojeffymotta no
mesmo dia. A conta mistura reposts de terceiros, análise macro
própria e metodologia quant; é fonte de hipóteses, não de
evidência. Nada abaixo entra no placar de "melhor" antes de
teste com a régua de sempre: maior excesso vs. BOVA11, com e
sem 2020 quando aplicável, custos, exposição e ressalvas.

1. **Cointegração / pairs trading (Engle & Granger).** Família
   ortogonal à nossa, que é direcional. Desenho mínimo antes de
   rodar: pares só dentro do universo líquido já usado, formação
   e teste em janelas separadas sem reutilizar o teste para
   escolher pares, meia-vida do spread registrada, custos nas
   duas pontas e regra de saída por tempo máximo. Risco central:
   escolher pares cointegrados na amostra inteira é lookahead.
2. **Insider clusters (Cohen, Malloy & Pomorski).** Compras de
   administradores em grupo via dados da CVM, como sinal de
   evento na linha do prêmio do anúncio. Desenho mínimo: data
   em que a informação ficou pública, não a data da operação;
   cluster definido antes do teste; janela e vaga fixadas
   antes; comparar contra BOVA11 e contra o mesmo sinal sem
   exigir cluster.
3. **Fama & French** entra como fundamentação e vocabulário de
   fatores, não como teste novo: o GB fundamentalista já é um
   modelo de fatores não linear. Avellaneda & Stoikov (market
   making) e Heston (volatilidade estocástica) ficam fora do
   escopo atual, sem infraestrutura de latência nem opções.

Nota de registro do mesmo dia: a VLPA original (valuation
VPA/LPA de 2019, comprada e esquecida por cerca de 7 anos na
ADVFN) terminou a virada de 20/12/2026 em R$ 94.495,91 ao
custo, apesar do pico perto de R$ 145 mil no início de 2020.
É o contraponto empírico ao "comprar boa e esquecer" sem
rebalanceamento discutido com o Rafael a propósito do fórum
do Bastter: nos nossos testes, a manutenção anual é parte do
resultado, não detalhe operacional.

## Teste nulo ajustado pela seleção de técnicas (21/12/2026)

Pergunta: a evidência de timing da logística (p=0,022 no CAGR,
p=0,047 no Sharpe, teste de 19/12) sobrevive quando cada
repetição nula também pode escolher a melhor técnica entre as
candidatas comparadas no laboratório? Conjunto confirmado pelo
Rafael: logística, tendência por médias 20/100, reversão à
média z20, combinada por Efficiency Ratio de Kaufman,
meta-labeling, cruzamento EMA 9/21 e aceleração fracionária,
todas como filtro sobre o GB top 10 (cortes de abril
2020-2025, vaga de 10%, caixa a 10%/ano, custo de 10 bps,
hiperparâmetros da logística fixos). Script:
`teste_nulo_selecao_tecnicas.py`; resultados em
`teste_nulo_selecao_resultado.csv`, distribuição em
`teste_nulo_selecao_distribuicao.csv` e candidatas reais em
`teste_nulo_selecao_tecnicas_reais.csv`.

Desenho: 1.000 repetições, seed 42; em cada uma, a exposição
de cada candidata é deslocada circularmente por papel-ano,
como no teste original, e registra-se a melhor candidata pelo
maior CAGR (maior excesso) no recorte completo. Auditoria da
primeira execução: sem normalizar a dose, tendência/EMA
venciam quase sempre com CAGR nulo mediano de 32,8%, porque a
exposição delas se concentra nos anos bons e o deslocamento
dentro do ano preserva essa dose anual, misturando dose com
timing (p ajustado 0,985 no CAGR). Na versão registrada, cada
candidata, real e nula, é escalada fracionariamente em cada
ano para a mesma exposição anual da logística, média total de
44,97% como no teste original; é normalização estatística de
mesma régua, não carteira operável.

| Métrica | Real (logística) | Nulo com seleção: mediana | Nulo p5-p95 | P ajustado | P original |
|---|---:|---:|---:|---:|---:|
| CAGR | 25,67% | 28,57% | 24,10-35,31% | 0,852 | 0,022 |
| Sharpe sobre caixa | 0,912 | 1,100 | 0,840-1,386 | 0,874 | 0,047 |
| Drawdown | -17,04% | -17,12% | -27,24 a -11,25% | 0,495 | 0,220 |

Vencedoras nas repetições nulas: tendência por médias 503,
cruzamento de EMAs 177, meta-labeling 175, combinada Kaufman
110, aceleração 19, logística 12, reversão 4. O mecanismo é
transparente: técnicas de blocos longos e baixo giro pagam
muito menos custo que a logística e, com a dose anual
preservada nos anos bons, o acaso entre sete candidatas
produz CAGR maior que o real na maioria das repetições.

Excesso da logística real, critério maior excesso: recorte
completo, CAGR 25,67%, +8,93 p.p. contra BOVA11 (16,73%) e
-3,30 p.p. contra buy & hold do top 10 (28,97%); sem a
carteira de 2020, CAGR 15,54%, +4,72 p.p. contra BOVA11
(10,82%) e +4,18 p.p. contra buy & hold do top 10 (11,36%).

Leitura honesta: a evidência de timing NÃO sobrevive ao ajuste
pela seleção entre as sete candidatas, nem na versão
normalizada (p=0,852) nem na sem normalizar (p=0,985). O que
o teste original media era o alinhamento das entradas da
logística contra o acaso dela mesma; cobrando o preço de ter
escolhido a vencedora entre técnicas, o resultado real fica
abaixo da mediana do acaso com seleção. Isso não prova que a
logística seja inútil, prova que seis carteiras anuais não
distinguem timing real de seleção entre técnicas. Pesquisa
sem dinheiro real, não é recomendação de investimento.

## Auditoria de saltos no yfinance (21/12/2026)

70 empresas do corte 2026 + BOVA11, 2015 a 18/12/2026: 102 retornos
ajustados extremos (|ret| >= 25%), dos quais 27 em 26/10/2026
(circuit breaker pós-eleição) e 23 em março/2020, fatos reais.
Nenhum ajuste sem evento. Erros de emenda de série confirmados:
RAIZ55 em nov/2026 (+3.511% e +118% artificiais pela troca de
ticker/fator de cotação de 100; contamina a feature do sinal atual
do paper, não o P&L desde a entrada nem os backtests até
abr/2026), UGPA3 jun/2021 (+119%), DASA3 abr/2021 (-50%) e NATU3
jul/2025 (-72%). Detalhe e decisão pendente sobre o sinal da
RAIZ55 em `auditoria_saltos_yfinance_2026-12-21.md`; eventos em
`auditoria_saltos_yfinance_resultado.csv`.

## Correção RAIZ55 no paper (21/12/2026)

Decisão de Rafael após a auditoria de saltos: série da RAIZ55
corrigida localmente só para as features do sinal (03 a
06/11/2026 x 2/100; de 09/11/2026 em diante /100; execução,
marcação e P&L intactos na convenção por 100). Sinal recalculado:
probabilidade contaminada 1,000 (dentro) contra corrigida 0,297
(fora) no fechamento de 18/12/2026; 0,184 intradiário em
21/12/2026. A rotina das 19h20 monta a carteira sem RAIZ55 e sem
JSLG3, oito posições e duas vagas em caixa; espelho ADVFN vende
RAIZ55 ao reportar. Detalhe em `correcao_raiz55_2026-12-21.md`.

## Auditoria preço x ações do painel e reexecução (21/12/2026)

Decisão de Rafael: auditar preço vezes ações de todo o painel de
treino e reexecutar a cadeia. Diagnóstico: o preço do painel é o
Close do yfinance, retroajustado por splits/bonificações
posteriores ao corte, multiplicado por número de ações
contemporâneo (DFP/LPA); units (ALUP11/KLBN11/TAEE11) multiplicavam
preço da unit pelo total de ações. 473 linhas auditadas (403 do
painel 2016-2025 + 70 do corte 2026); 133 afetadas (129 no painel,
38 tickers; 4 no corte 2026: 3 units e ESPA3 pelo grupamento de
jun/2026). Correção na fonte com fator verificável em 131 linhas;
UGPA3 2016-2017 com fator de emenda empírico 2,1933 (confiança
média, preço contemporâneo de abr/2016 ~R$ 72 confirma). A escala
x1000 de carregar_painel era falso positivo em ETER3 2021 e PCAR3
2024 (ações conferem com LPA); as 2 linhas voltam ao treino.
Scripts `auditoria_painel_preco_acoes.py`,
`reexecutar_cadeia_corrigida.py`, `gb_logistica_corrigido.py`;
CSVs `auditoria_painel_preco_acoes.csv`,
`reexecucao_cadeia_corrigida_resultado.csv`,
`gb_logistica_corrigido_resultado.csv`, `selecao_2026_*.csv`;
painel corrigido em `notebooks-check/painel_valor_intrinseco_corrigido.csv`.
Os números fundamentalistas anteriores ficam substituídos pelos
desta seção; o histórico acima permanece como registro.

Mesma régua (walk-forward abr/2020-2025, top10 equiponderado,
custo 25 bps, CAGR geométrico; BOVA11 16,88%, universo corrigido
14,70%), maior excesso contra BOVA11 no recorte completo:

| Variante | CAGR antes | CAGR corrigido | Sem 2020 corrigido | Excesso BOVA11 |
|---|---:|---:|---:|---:|
| Eleitas-60+DCF OLS | 28,67% | 27,54% | 7,76% | +10,66 p.p. |
| GB+DY+div/patrimônio | 28,97% | 26,54% | 7,35% | +9,66 p.p. |
| GB log(EV) base | 28,84% | 25,25% | 6,05% | +8,37 p.p. |
| Eleitas-60+DCF GB | 28,72% | 22,70% | 5,31% | +5,82 p.p. |
| OLS log(EV) | 21,19% | 21,91% | 5,84% | +5,04 p.p. |
| Random Forest log(EV) | 28,50% | 20,23% | 4,36% | +3,35 p.p. |
| PSBe seletor | 23,57% | 18,40% | 3,18% | +1,52 p.p. |

Sem 2020 nenhum fundamentalista corrigido bate o BOVA11 do recorte
(10,82% na régua anual; RF não é mais o melhor sem 2020). Beta do
GB base 2,12. Sensibilidade: só o tratamento das 2 linhas UGPA3
move o GB base para 27,39% (fator de emenda 2,0) ou 29,31%
(excluir as linhas); fragilidade de amostra pequena declarada.

GB+logística diária (vaga 10%, caixa 10%/ano, custo 10 bps):
CAGR 20,06% (antes 25,67%), sem 2020 12,97% (antes 15,54%),
Sharpe sobre caixa 0,66, drawdown -17,23%, exposição média
41,98%. Excesso completo +2,93 p.p. contra BOVA11 (17,12%) e
-3,51 p.p. contra buy & hold do top10 corrigido (23,57%); sem
2020 +1,96 p.p. contra BOVA11 e +5,42 p.p. contra o buy & hold.
O teste nulo ajustado (p=0,852) foi calculado sobre o top10
antigo e precisaria ser refeito para valer sobre o corrigido;
a leitura de timing não estabelecida não muda de sinal.

Seleção 2026 muda. GB base corrigido top10: ALLD3, RIAA3, HBOR3,
CSED3, HAPV3, POSI3, TASA4, ESPA3, JALL3, BRAV3 (RAIZ55 cai para
11º, LJQQ3 para 12º, JSLG3 sai do top15). Contra o paper em curso
(ALLD3, RAIZ55, LJQQ3, HAPV3, JALL3, POSI3, JSLG3, RIAA3, BRAV3,
HBOR3), saem RAIZ55, LJQQ3 e JSLG3 e entram CSED3, TASA4 e ESPA3.
Modelo evoluído corrigido top10: ALLD3, HAPV3, RIAA3, POSI3,
CASH3, JALL3, TASA4, LJQQ3, BRAV3, CSED3. Nenhuma operação nem
alteração na ADVFN foi feita por esta auditoria; trocar a seleção
do paper é decisão de Rafael. Pesquisa sem dinheiro real.

## Ajuste do paper para seleção corrigida (21/12/2026, 17:34)

Decisão de Rafael após a auditoria preço x ações: o paper passa ao
top 10 corrigido do mesmo seletor (GB+DY+div/patrimônio): ALLD3,
HAPV3, RIAA3, POSI3, CASH3, JALL3, TASA4, LJQQ3, BRAV3, CSED3.
Saem RAIZ55, JSLG3 e HBOR3; entram CASH3, TASA4 e CSED3. A seleção
da estreia fica registrada como corrigida por auditoria em
ajuste_paper_selecoes_corrigidas_2026-12-21.md. Pelos sinais
intradiários, a rotina das 19h20 monta 8 posições e 20% em caixa.
Carteiras ADVFN a ajustar no navegador: Paper_Trade espelhando o
paper corrigido e paper agressiva para o top 5 base corrigido
(ALLD3, RIAA3, HBOR3, CSED3, HAPV3). Pesquisa sem dinheiro real.

## Teste nulo ajustado pela seleção, dados corrigidos (24/12/2026)

Reexecução do teste nulo ajustado sobre o top 10 anual do GB
base no painel corrigido de 21/12/2026, mesma régua: cortes de
abril 2020-2025, vaga de 10%, caixa a 10%/ano, custo de 10 bps,
sete técnicas, dose anual normalizada para a exposição da
logística corrigida (41,94%), 1.000 repetições, seed 42,
critério de maior CAGR geométrico no recorte completo.
Relatório: `teste_nulo_selecao_corrigido_2026-12-24.md`.

Veredito: timing não estabelecido, com margem maior que na
lista antiga (superseded). Logística real com CAGR de 19,75%
contra mediana nula com seleção de 28,35%, percentil 0,0,
p ajustado de 1,000; Sharpe 0,644 contra 1,148, p de 1,000;
drawdown -17,94% contra -13,12%, p de 0,848. Sem 2020,
12,44% contra mediana nula de 17,01%, p de 0,926. Excesso
completo de +3,01 p.p. contra BOVA11 e -3,82 p.p. contra o
buy & hold do top 10 corrigido; sem 2020, +1,63 p.p. e
+5,19 p.p. Alfa de Jensen completo de +5,61%/ano contra
BOVA11 e +2,79%/ano contra o buy & hold; sem 2020, +1,97%/ano
e +2,58%/ano. Pesquisa sem dinheiro real, paper não alterado.

## EMA 9/21 meio tamanho no desalinhamento (24/12/2026)

Mesma régua do teste de alinhamento de 15/12/2026: universo
BOVA11, PETR4, ITUB4, VALE3, IVVB11 equiponderado, avaliação
2016-01-04 a 2026-12-23 (2.735 pregões), inclinações de
log(preço) e log(volume+1) em 20 pregões, custo de 10 bps sobre
a variação da posição, caixa ilustrativo a 10%/ano, parâmetros
fixos, sem otimização. Meio tamanho: posição cheia no
alinhamento, metade no desalinhamento dentro do sinal EMA 9/21,
zero fora. IBOV pelo proxy BOVA11 buy & hold (sobreposição com
a carteira declarada). Relatório:
`ema_meio_tamanho_2026-12-24.md`; script, CSV e planilha
`ema_meio_tamanho.*`. Ressalvas: viés de sobrevivência/seleção
do universo de 5 ativos, um único recorte, sem teste nulo nem
fora da amostra; não prova melhora.

CAGR geométrico: meio tamanho 19,04% (exposição 43,4%, Sharpe
sobre caixa 0,77, queda máxima -13,5%), contra filtro alinhado
liga/desliga 16,55% (26,1%, 0,68, -11,1%), inclinação só de
preço 22,26% (54,5%, 0,85, -13,1%), EMA puro 21,34%, buy & hold
da carteira 23,98% e IBOV proxy 13,38%. Excesso do meio tamanho:
-4,94 p.p. contra buy & hold e +5,66 p.p. contra IBOV proxy;
alfa de Jensen +3,68%/ano e +6,89%/ano, respectivamente.
Leitura: meio tamanho fica entre o liga/desliga e a inclinação
só de preço, como a exposição intermediária sugere; não bate o
buy & hold da mesma carteira e a inclinação só de preço segue
na frente das variantes com volume. Pesquisa sem dinheiro real.

## Soma de ranks contra a paper agressiva (24/12/2026)

Mesma régua do painel corrigido: cortes de abril 2020-2025,
equiponderado, exposição total, custo de 25 bps sobre giro,
CAGR geométrico, critério de maior excesso com e sem 2020.
Benchmarks: BOVA11 16,88%/10,78% sem 2020, IBOV 16,56%/10,38%,
universo equiponderado 14,70%/2,64%. Dossiê:
`dossie_soma_ranks_paper_agressiva_2026-12-24.md`; script e CSV
`comparacao_soma_ranks_paper_agressiva.*`.

Agressiva atual, top5 desconto % EV: CAGR 19,08%, sem 2020
2,91%, excesso BOVA11 +2,20/-7,87 p.p., Sharpe anual sobre
caixa 0,31, drawdown anual -31,16%. Soma de ranks top5: 21,13%,
7,93%, +4,25/-2,85 p.p., Sharpe 0,37, drawdown -15,59%. Soma
de ranks top10: 21,94%, 10,40%, +5,06/-0,38 p.p., excesso IBOV
+5,37/+0,03 p.p., Sharpe 0,41, drawdown -10,86%. Referência
top10 EV segue na frente: 31,40%, 10,54% sem 2020. Sem 2020
nenhuma das três bate o BOVA11. Ponte: soma top10 era
20,96%/9,34% na base rebaixada de 23/12; diferença de vintage
de preços/DY, corte 2026 idêntico. Recomendação registrada:
trocar, top10 pelo critério puro ou top5 para manter
concentração; nenhuma troca executada, decisão de Rafael.
Pesquisa sem dinheiro real.

## Soma de votos de todos os métodos fundamentalistas (24/12/2026)

Proposta de Rafael: somar votos (posição) de todas as
estratégias fundamentalistas e montar a carteira com as que
mais aparecem. Mesma régua do painel corrigido: cortes de
abril 2020-2025, equiponderado, exposição total, custo de
25 bps sobre giro, CAGR geométrico, maior excesso com e sem
2020. Benchmarks: BOVA11 16,88%/10,78% sem 2020, IBOV
16,56%/10,38%, universo equiponderado 14,70%/2,64%.
Relatório: `soma_votos_metodos_fundamentalistas_2026-12-24.md`;
script e CSVs `soma_votos_metodos_fundamentalistas.*`.

11 votantes, um por família: GB desconto % EV, Eleitas-60+DCF
OLS, DCF, PSBe, Bazin DY>=6%, Magic Formula, cadu 4, soma de
ranks 16, checklist de qualidade, earnings yield e menor
EV/EBIT (estes dois são o mesmo ranking, EY = EBIT/EV;
sensibilidade sem o duplicado não muda o veredito). Variantes
da mesma família e combinações ficaram fora, declaradas no
relatório.

Aparições em top10, carteira top10 (leitura principal): CAGR
22,21%, sem 2020 9,73%, excesso BOVA11 +5,33/-1,05 p.p.,
IBOV +5,64/-0,65 p.p., Sharpe anual 0,40, drawdown anual
-13,05%. Aparições top5: 16,90%/6,86%. Soma de posições
(Borda) top10: 18,62%/7,38%; top5: 16,57%/8,39%. Referência
top10 desconto % EV segue na frente nos dois recortes:
31,40%/10,54%. Veredito pelo maior excesso: o consenso dilui
o sinal mais forte e não bate a paper; contra a soma de
ranks top10 sozinha (21,94%/10,40%) é empate prático, com
sem 2020 favorável à soma de ranks. Nenhuma troca executada,
pesquisa sem dinheiro real.

Complemento 25/12/2026: votação do corte de abril de 2026
gerada (DCF, PSBe, Eleitas-60+DCF OLS e checklist calculados
do painel atual, validados contra 2025 com diferença nula).
Mais votadas por aparições em top10 de 11 métodos: ALLD3 com
10, RIAA3 com 9, CSED3 com 7, BEEF3/POSI3/MGLU3 com 6.
Top5: ALLD3, RIAA3, CSED3, BEEF3, POSI3. Top10 acrescenta
MGLU3, POMO4, MYPK3, GRND3, AUAU3. Composição vigente, retorno
desconhecido; veredito histórico inalterado, nenhuma troca
executada. Relatório `soma_votos_corte2026_2026-12-25.md`,
script e CSVs `soma_votos_corte2026.*`.

## Tesouro Prefixado: linha de acumulação (26/12/2026)

Régua separada da de ações (renda fixa, outro benchmark); entra no
placar para não ser citada sem critério e recorte. Dados oficiais do
Tesouro Transparente, 04/01/2010 a 23/12/2026, prefixado sem cupom de
~3 anos, caixa em Tesouro Selic, spread pelos PUs oficiais, custódia
de 0,20% a.a. e IR regressivo a cada giro. Relatório
`tesouro_linha_acumulacao_2026-12-26.md`, script e CSVs
`tesouro_linha_acumulacao.*` (com robustez `_inicio2015` e
`_inicio2020`).

| Critério | Estratégia | CAGR líquido | Sem alta 2021–2022 | Excesso vs. segurar | Drawdown |
|---|---|---:|---:|---:|---:|
| Maior excesso vs. segurar, período cheio | Âncora fixa margem 2 p.p. (2 giros) | 8,94% | 9,20% | +0,10 p.p. | −2,72% |
| Âncora móvel, melhor limiar | Limiar 10% (6 giros) | 8,93% | 9,55% | +0,09 p.p. | −6,00% |
| Referência | Segurar rolando no vencimento | 8,84% | 10,22% | — | −14,65% |
| Referência | Tesouro Selic | 8,50% | 8,69% | −0,34 p.p. | −0,19% |
| Girar por qualquer desvio | Âncora fixa margem 0 (29 giros) | 8,28% | 8,42% | −0,56 p.p. | −4,36% |

Veredito pelo maior excesso: empate prático das melhores variantes
com segurar no período cheio e derrota clara sem o episódio de alta
de 2021–2022 (segurar 10,22%, nenhuma variante acima de 9,55%). A
variante vencedora muda com o dia de início (2015: fixa margem 0,5,
+0,30 p.p.; 2020: fixa reancorada margem 2, +0,94 p.p. vs. segurar
mas só +0,33 p.p. vs. Selic), assinatura de parâmetro minerado. O
ganho real da regra é defensivo: drawdown de −3% a −4% contra
−14,65% do segurar, por passar a maior parte do tempo em Selic.
Mesmo sem custos o giro não bate segurar (10,54% e 10,40% contra
10,66%); o custo extra de girar é pequeno perto do custo de
oportunidade de esperar fora do prefixado. Hipótese de retorno
reprovada neste desenho, sem dinheiro real.


---

# Rodadas da noite de 26/12/2026 (incorporado em 27/12/2026)

## Régua comum das comparações de carteira

- Walk-forward com rebalanceamentos de abril de 2020 a 2025, top 10, custos de 25 bps e retornos em CAGR geométrico.
- Benchmark principal: BOVA11, com CAGR de 16,88% no período completo e 10,78% sem 2020.
- Critério padrão de Rafael para “melhor”: maior excesso contra o benchmark, declarando recorte completo e sem 2020. Sharpe, beta, volatilidade e drawdown são ressalvas, não critério silencioso.
- Modelo vigente do paper: GB em log(EV), CAGR de 31,40% e excesso de +14,52 p.p. no completo; sem 2020, CAGR de 10,54% e excesso de −0,23 p.p.

## O que a noite decidiu

| Teste | Completo: CAGR / excesso vs. BOVA11 | Sem 2020: CAGR / excesso | Leitura |
|---|---:|---:|---|
| GB vigente em log(EV) | 31,40% / +14,52 p.p. | 10,54% / −0,23 p.p. | Continua sendo o modelo do paper e o maior excesso no recorte completo. |
| GB com variáveis eleitas sobre log(EV) | 18,94% / +2,06 p.p. | 3,66% / −7,12 p.p. | Não trocar. A eleição sobre nível escolheu escala: log de receita e log de liquidez com 11 de 12 votos; ROE caiu para 3. |
| GB todo em EBIT/EV | 15,77% / −1,11 p.p. | 2,49% / −8,29 p.p. | Não adotar. Ficou atrás até do múltiplo puro sem 2020, que fez 5,98% e −4,80 p.p. |
| GB em log(valor de mercado), sem corte | 30,65% / +13,77 p.p. | 11,55% / +0,77 p.p. | Candidato, não troca automática. É a primeira variante da família acima do BOVA11 sem 2020, mas com beta 2,15, volatilidade de 74,8% ao ano e seis variantes testadas na mesma rodada. |
| GB em log(valor de mercado), só teto p90 | 25,61% / +8,73 p.p. | 11,41% / +0,63 p.p. | Também candidato. Preserva o sinal sem 2020 com beta menor, 1,59, mas perde no completo. |
| GB em log(valor de mercado), corte p10–p90 | 12,41% / −4,47 p.p. | 1,31% / −9,47 p.p. | Não adotar. O corte simétrico remove justamente a cauda de small caps com desconto extremo. |

## DCF: o que melhorou e o que ficou misto

| Variante de DCF puro | Completo: CAGR / excesso | Sem 2020: CAGR / excesso | Leitura |
|---|---:|---:|---|
| WACC atual, sem convergência do ROC | 19,35% / +2,48 p.p. | 7,44% / −3,34 p.p. | Controle. |
| Só beta setorial realavancado por Hamada | 20,88% / +4,01 p.p. | 8,67% / −2,11 p.p. | Única peça que melhorou os dois recortes. |
| WACC completo, com custo da dívida da despesa financeira | 18,36% / +1,49 p.p. | 8,86% / −1,92 p.p. | Sinal misto: melhora sem 2020 e reduz risco, mas piora o completo. Adoção continua sendo decisão de Rafael. |
| WACC atual com ROC convergindo para o WACC em 10 anos | 20,79% / +3,91 p.p. | 9,26% / −1,52 p.p. | Melhor DCF puro da noite nos dois recortes, mas ainda abaixo do GB vigente. |
| WACC completo com ROC convergindo em 10 anos | 16,61% / −0,27 p.p. | 6,92% / −3,86 p.p. | A combinação tecnicamente mais completa não foi a de melhor ranking; resultado instável. |

A simulação de comprar o top 10 do DCF completo com convergência em 10 anos em 30/12/2020 e segurar sem rebalancear até 23/12/2026 rendeu +52,2% no total, 7,28% ao ano, contra +43,3% e 6,20% ao ano do BOVA11. É ilustração de um único ponto de entrada, carregada por PETR4, não evidência para trocar o modelo.

## Testes fora da régua de carteira

- Insider clusters: a data real de entrega à CVM mudou quase nada em relação ao dia 10 assumido. Do dia exato da compra, o excesso médio foi de +0,08% em 21 pregões e +1,63% em 63; o placebo confirmou só em 63 pregões. Não é prova de informação privilegiada e não é operável no dia da compra.
- Tesouro prefixado pela linha de acumulação: melhor variante líquida fez 8,94% ao ano contra 8,84% de segurar rolando; sem o episódio de alta de 2021–2022, segurar venceu. Benefício defensivo, não excesso robusto.

## Decisões que continuam abertas

1. Se o GB em log(valor de mercado), sem corte ou só com teto p90, vira um segundo experimento distinto. O paper não mudou.
2. Se o custo da dívida específico por empresa entra no DCF, dado o sinal misto. O beta Hamada foi a peça consistente.
3. Se vale rodar a variante com beta individual de cada empresa, que não foi testada; a discussão da noite foi sobre ruído e iliquidez desse beta.

## Fontes conferidas

- `eleicao_logev_modelo.csv`
- `modelo_ebit_ev.csv`
- `modelo_valor_mercado.csv`
- `dcf_wacc_empresa.csv`
- `dcf_roc_convergencia.csv`
- `dcf_buyhold_2020.csv`
- Pacote vigente da noite: `pacote_completo_2026-12-26_v9.zip`

---

# Rodada 27/12/2026 (noite): fade 6–15 com beta setorial Hamada

Variante que faltava, pedido de Rafael (o que a literatura recomenda):
fade anos 6–15, ROIC terminal = WACC, WACC só-beta (Ke com beta
setorial Hamada medido no universo, Kd presumido 8% pós-imposto,
pesos a mercado). Mesma régua: cortes abril 2020–2025, top10
equiponderado por desconto equity, sem caixa, 25 bps, CAGR
geométrico. BOVA11 16,88%/10,78% sem 2020; universo 14,70%/2,64%.

| Modelo | Completo CAGR / exc. BOVA11 | Sem 2020 CAGR / exc. | Leitura |
|---|---:|---:|---|
| Fade 6–15 só-beta Hamada | 21,48% / +4,60 p.p. | 10,11% / −0,66 p.p. | Segundo DCF; abaixo do fade atual nos dois recortes. |
| Fade 6–15 WACC atual | 22,69% / +5,81 p.p. | 11,57% / +0,80 p.p. | Melhor DCF puro; único acima do BOVA11 sem 2020. |
| Fade 6–15 WACC completo | 15,10% / −1,77 p.p. | 9,13% / −1,65 p.p. | Kd contábil é a peça que derruba. |
| Só-beta Hamada sem fade | 20,88% / +4,01 p.p. | 8,67% / −2,11 p.p. | Fade ajudou o só-beta (+0,60/+1,44). |
| GB vigente log(EV) | 31,40% / +14,52 p.p. | 10,54% / −0,23 p.p. | Maior excesso completo; paper inalterado. |

Veredito pelo maior excesso: nada troca. Relatório
`dcf_fade_beta_hamada_2026-12-27.md`, script/CSV/PNG homônimos.

## Três melhores estratégias fundamentalistas (registro de Rafael, 27/12/2026)

Critério: maior excesso contra BOVA11, recorte completo e sem 2020.

1. Descasamento preço-lucro por taxa suavizada: 31,52% CAGR, +14,65 p.p.; sem 2020 11,05%, +0,27 p.p.
2. GB evoluído log(EV), vigente no paper: 31,40%, +14,52 p.p.; sem 2020 10,54%, -0,23 p.p.
3. GB log(valor de mercado) sem corte: 30,65%, +13,77 p.p.; sem 2020 11,55%, +0,77 p.p. (uma de seis variantes testadas).
4. Consenso top10 em ao menos 2 das três acima (27/12/2026): 35,83% CAGR, +18,95 p.p.; sem 2020 13,67%, +2,90 p.p.; n médio 8, beta 2,47, vol 90,9%. Melhor excesso nos dois recortes; risco e concentração maiores; seleção na mesma janela.

---

# Rodada 28/12/2026: escores abr/2026 e análise atualizada

Pedido de Rafael: gerar escores do corte abr/2026 (DFP 2025, 70
empresas) dos 17 métodos e atualizar a análise com a carteira
desde abr/2026 até 23/12/2026. Scripts `escores_2026.py` e
`analise_atualizada_2026.py`; CSVs `escores_2026*.csv`,
`analise_atualizada_2026_*.csv`. Consenso validado contra
`consenso_corte2026_escores.csv`: 7 papéis (ALLD3, RIAA3, CASH3,
HAPV3, MGLU3, CSED3, TASA4). Correção declarada: RAIZ55 passou a
fator de cotação 100 em 03/11/2026 sem ajuste no yfinance; preços
posteriores divididos por 100 (sem isso, GB log(VM) e P/B
mostravam +180% fictícios no período).

Carteira abr/2026 até 23/12/2026 (0,69 ano, equiponderada, custo
inicial 25 bps, proventos reinvestidos): BOVA11 -15,26%, universo
2026 equiponderado -18,98%. Só 4 de 17 métodos acima do BOVA11:
reverse DCF folga -6,92% (+8,34 p.p.), FCF yield ciclo -6,93%
(+8,32), DCF fade 6-15a -10,72% (+4,54), qualidade persistente
-11,18% (+4,08). Consenso -22,84% (-7,58 p.p.), GB log(EV)
-20,19%, descasamento -25,76%, P/B barato -36,46% e GB log(VM)
-32,79% na lanterna. Período parcial e fora da amostra do
backtest: leitura é de realização, não de seleção de método.

Buy-and-hold vs rebalanceamento com seleção nova abr/2026 na
última perna: voltam a ser quatro os métodos parados que batem o
giro nas duas janelas (earnings yield, P/B barato, qualidade
persistente, qualidade checklist), como na comparação anterior
sem escore 2026. Consenso girando: CAGR 26,58% na janela 2020 e
6,93% na janela 2021 (antes 22,93%/3,31% com a carteira de
abr/2025 esticada); os 13,67% sem 2020 registrados são a régua
anual abr/2021-abr/2026, sem a perna de 2026 (-22,84%).

## Pré-registro momentum + GB log(EV) (28/12/2026)

Variante A da folha de decisão de momentum pré-registrada por decisão
de Rafael como experimento (`PREREGISTRO_MOMENTUM_GB_LOG_EV_2027.md`):
soma de ranks momentum 12-1 + desconto GB log(EV), top10
equiponderado, corte 15/04/2027, 25 bps sobre giro, sucesso = excesso
positivo contra BOVA11 e universo em 2027-2028, FAIL como FAIL.
Histórico 31,46%/ano (+14,59 p.p. vs BOVA11), sem 2020 16,47%
(+5,69 p.p.); teste nulo final com seleção entre 7 variantes cobrada:
p = 0,694 cheio e 0,420 sem 2020, efeito não demonstrado. Filtro
momentum > 0 no consenso não congelado. Consenso pré-registrado e
paper inalterados.

---

# Rodada 29/12/2026: métodos do Bredda ainda não testados (segunda passagem)

Pedido de Rafael, hipóteses §2.1–2.9 de `bredda_segunda_passagem.md`.
Script `bredda_metodos_novos.py`, CSVs e aprendizados
`bredda_metodos_novos_aprendizados.md`. Mesma régua: cortes abril
2020–2025, top10 equiponderado salvo desenho declarado, 25 bps
giro, CAGR geométrico. BOVA11 16,88%/10,78% sem 2020; universo
14,70%/2,64%; consenso referência 35,83%/13,67%.

| Método | Completo / exc. | Sem 2020 / exc. | Leitura |
|---|---:|---:|---|
| TIR Bredda g=5% top10 | 16,83% / −0,05 | 0,55% / −10,23 | Atrás do BOVA11; Spearman 0,848 com TIR DCF reverso, mesmo sinal, roupa pior. |
| Bússola TIR no consenso | = consenso | = consenso | Exposição sempre 100% (TIR mediana 15,3–31,5%); não discrimina. |
| TIR+duration | = TIR | = TIR | Proxy 1/(TIR−g) monotônica na TIR: desempate tautológico, desenho insuficiente. |
| Payout×vol tilt consenso | 29,78% / +12,91 | 7,63% / −3,15 | Mecanismo de 40 anos não aparece em 6; piora consenso. |
| Schloss defensiva barata | 18,69% / +1,81 | 11,59% / +0,82 | Achado defensivo: beta 0,75, vol 26,6%, DD anual −4,2%. |
| Agressiva cap15%+caixa | 39,97% / +23,09 | 15,48% / +4,70 | Vs 20% puro 46,24%/16,72% (régua até abr/2026): troca retorno por metade do DD. |
| Consenso + FCF>0 | 32,86% / +15,98 | 11,28% / +0,50 | Filtro de caixa custa excesso, n cai a 4,8. |
| Consenso bienal | 25,96% / +9,08 | 3,83% / −6,95 | Consenso depende do giro anual. |

Não rodados: fluxo contrarian (2.6) e macro/Treasury (2.7), exigem
pré-registro, nulo de timing e séries point-in-time ausentes.
Veredito pelo maior excesso: nada desloca o consenso nem os líderes
atualizados; nada adotado, paper inalterado.

---

# Rodada 29/12/2026 (noite): filtro de deterioração

Hipótese de Rafael: melhores modelos retirando empresas em
deterioração. Definições mecânicas declaradas antes do resultado:
D1 crescimento exponencial do lucro < 0; D2 = D1 + margem líquida
caindo; D3 = lucro < metade do de 2 exercícios antes ou prejuízo
após lucro. Filtro antes da seleção, próximo do ranking entra.
Script `filtro_deterioracao.py`, aprendizados
`filtro_deterioracao_aprendizados.md`. Mesma régua, BOVA11
16,88%/10,78% sem 2020.

| Modelo (completo/sem 2020) | Sem filtro | D1 | D2 | D3 |
|---|---:|---:|---:|---:|
| Consenso 2/3 | 35,83/13,67 | 25,80/5,14 | 28,06/5,92 | 34,63/12,47 |
| Agressiva top5 | 46,24/16,72 | 42,42/13,07 | 40,92/11,65 | 49,55/19,90 |
| Descasamento | 31,52/11,05 | = | = | 30,77/10,29 |
| GB log(EV) | 31,40/10,54 | 23,41/3,72 | 25,95/5,07 | 28,37/7,50 |
| GB log(VM) | 30,65/11,55 | 24,00/4,78 | 24,52/5,30 | 28,45/9,30 |
| Tilt accruals | 37,15/15,81 | 28,88/8,96 | 35,02/13,66 | 36,17/14,83 |

Veredito: filtrar deterioração piora quase tudo — o desconto mora
nas empresas cujo lucro caiu. Descasamento já é o filtro (D1/D2 não
mudam o top10 dele). D3 é cirúrgico (custa pouco, ajuda a agressiva)
mas é 1 célula entre 18 comparações, definição escolhida depois de
ver a carteira atual: hipótese fora da amostra, não conclusão.
Corte 2026: D1 tira HAPV3+TASA4; D2/D3 tiram só TASA4. Nada adotado,
paper inalterado.

---

# Rodada 29/12/2026 (noite): combinações acumuladas do filtro de deterioração

Pedido de Rafael: D1+D3, D2+D3 e D1+D2+D3 acumulados (união).
Correção de lógica declarada: D2 está contido em D1, logo
D1+D2+D3 = D1+D3 (D2 redundante na união), não variante nova.
Script `filtro_deterioracao_combinacoes.py`, tabela completa
`filtro_deterioracao_combinacoes.md`. Mesma régua, BOVA11
16,88%/10,78% sem 2020, universo 14,70%/2,64%.

| Modelo (completo/sem 2020) | Sem filtro | D3 isolado | D1+D3 | D2+D3 |
|---|---:|---:|---:|---:|
| Agressiva top5 | 46,24/16,72 | 49,55/19,90 | 40,98/11,70 | 39,48/10,28 |
| Consenso 2/3 | 35,83/13,67 | 34,63/12,47 | 26,64/5,98 | 26,94/4,81 |
| Descasamento | 31,52/11,05 | 30,77/10,29 | = D3 | = D3 |
| GB log(EV) | 31,40/10,54 | 28,37/7,50 | 23,96/4,27 | 24,59/3,71 |
| GB log(VM) | 30,65/11,55 | 28,45/9,30 | 24,34/5,12 | 24,40/5,18 |
| Tilt accruals | 37,15/15,81 | 36,17/14,83 | 28,35/8,43 | 32,71/11,33 |

Veredito: acumular piora em todos os modelos contra sem filtro e
contra o D3 isolado; o ganho da agressiva com D3 não sobrevive à
soma com D1/D2. Corte 2026: D1+D3 = D1 no consenso/agressiva
(saem HAPV3+TASA4, agressiva troca HAPV3 por CSED3); D2+D3 = D2
(sai só TASA4, agressiva inalterada). Viés acumulado: 36 células
na mesma janela. Nada adotado, paper inalterado.

## TTM trimestral (30/12/2026)

Refação com janela móvel de 12 meses via ITRs, cortes trimestrais
15/abr, 20/mai, 20/ago, 20/nov, fundamento point-in-time por
DT_RECEB, custo 25 bps/giro, abr/2020-abr/2026. BOVA11
16,88%/10,78% sem 2020; universo TTM 11,36%/1,43%.

| Método TTM | CAGR completo/sem 2020 | Exc. BOVA completo/sem 2020 |
|---|---:|---:|
| Descasamento | 30,63/14,15 | +13,75/+3,37 |
| Consenso 2/3 | 25,63/16,11 | +8,75/+5,33 |
| Agressiva top5 | 22,80/15,52 | +5,93/+4,74 |
| Agressiva+D3 | 21,82/14,30 | +4,95/+3,52 |
| GB log(EV) | 17,92/8,06 | +1,04/-2,71 |
| GB log(VM) | 17,77/10,65 | +0,89/-0,13 |
| Tilt accruals | 18,97/7,21 | +2,09/-3,57 |

Leitura: TTM não supera o anual no completo, supera sem 2020 no
consenso/descasamento com beta/vol muito menores, em parte
mecânica do rebalanceamento trimestral equiponderado. Universo
maior e features faltantes confundem a comparação; ponte anual e
auditoria em `ttm_aprendizados.md`. Corte nov/2026 consenso:
HAPV3, AMOB3, GMAT3, ESPA3, USIM5. Nada adotado, paper e
pré-registros intactos, nada ao GitHub.

## TTM anual em janeiro (30/12/2026)

Variante de Rafael: fundamento TTM, rebalanceamento anual em
15/jan (documento mais recente = ITR 3T do ano anterior),
jan/2020-jan/2026, sem 2020 = jan/2021-jan/2026, custo
25 bps/giro. BOVA11 na janela de janeiro 6,38%/7,02% sem 2020
(janela deslocada vs abril; comparar excesso declarando).
Duas variantes de treino GB: (A) só janeiros anteriores,
amostra pequena; (B) todo painel TTM anterior.

| Método | CAGR jan (A) | CAGR jan (B) | Exc. BOVA (B) |
|---|---:|---:|---:|
| Descasamento | 18,41/21,17 | idem | +12,04/+14,15 |
| Consenso 2/3 | 3,42/10,12 | 15,01/18,99 | +8,63/+11,97 |
| Agressiva top5 | 1,35/4,49 | 12,01/16,88 | +5,64/+9,86 |
| Agressiva+D3 | 1,35/4,49 | 11,83/16,65 | +5,45/+9,63 |
| GB log(EV) | -1,83/2,19 | 9,22/10,63 | +2,85/+3,61 |
| GB log(VM) | 3,61/9,55 | 10,13/13,01 | +3,75/+5,99 |
| Tilt accruals | 4,40/7,40 | 7,87/11,02 | +1,49/+4,00 |

Leitura: janeiro sem 2020 lidera em excesso (descasamento e
consenso B) com giro ~1,5/ano contra ~5/ano do trimestral;
completo atrás do anual de abril por janela (jan/2020 entra
antes da queda). Resultado sensível ao treino GB e à perna
2025 (+75% a +91%). Corte jan/2027 simulado (28/12/2026):
consenso B VULC3, RIAA3, AZZA3, BRST3, HAPV3, MDIA3, USIM5;
agressiva B top5 sem MDIA3/USIM5; D3 não retira nenhum.
Detalhe em `ttm_janeiro_aprendizados.md`. Nada adotado, paper
e pré-registros intactos, nada ao GitHub.

## Descasamento preço-lucro janela longa (30/12/2026)

Pedido de Rafael: vários anos. Base DFP+ITR 2011-2026 da
rodada TTM; primeiro corte honesto abr/2016 (5 DFPs
2011-2015 + preço 4a). Anual 10 carteiras abr/2016-abr/2026;
TTM trimestral 40 cortes. Top10 equiponderado, 25 bps/giro,
CAGR geométrico. Ponte janela 2020-2026: anual 31,08% vs
registrado 31,52%; trimestral 30,60% vs 30,63%.

| Desenho | Completo | Pré-2020 | Sem 2020 |
|---|---:|---:|---:|
| Anual abril | 24,67 (+10,54 vs BOVA) | 15,63 (+5,51) | 14,34 (+3,56) |
| TTM trimestral | 20,95 (+6,83) | 7,81 (-2,32) | 14,15 (+3,37) |

BOVA11 14,13/10,12/10,78. Excesso vs universo pré-2020:
anual +1,41 p.p., trimestral -6,83 p.p. Leitura: fora da
janela explorada o excesso é modesto e o trimestral perde;
o grande excesso mora em 2020 (+159,6%) e 2025.
Sobrevivência infla o passado (universo atual, n válido 23
em 2016); sensibilidades sem clip/5 pontos em
`descasamento_longo_aprendizados.md`. Nada adotado, paper e
pré-registros intactos, nada ao GitHub.

## TTM anual julho/outubro: teste de calendário (30/12/2026)

Pedido de Rafael: entradas em julho e outubro completando
janeiro e abril, TTM anual variante B (treino trimestral).
Abril recalculado TTM B para mesma régua (não é o anual DFP).
Janelas 6 carteiras: jan/2020-26, abr/2020-26, jul/2019-25,
out/2019-25; sem 2020 = sem 1ª perna. Benchmark próprio por
janela; comparar excesso vs BOVA11 (p.p./ano, completo/sem1ª):

| Método | Jan | Abr TTM | Jul | Out |
|---|---:|---:|---:|---:|
| Descasamento | +12,04/+14,15 | +14,21/+3,56 | +4,00/+2,96 | +5,05/+3,88 |
| Consenso | +8,63/+11,97 | +1,81/-2,80 | +1,60/-2,23 | -3,36/-6,30 |
| Agressiva | +5,64/+9,86 | +1,78/-6,36 | -3,14/-6,28 | -8,22/-14,85 |
| GB EV/VM | +2,85/+3,61, +3,75/+5,99 | -0,44/-3,06, +2,06/-5,68 | +2,64/-0,19, +0,74/-2,27 | -3,30/-6,40, -7,36/-10,66 |
| Tilt accruals | +1,49/+4,00 | +5,33/-0,51 | +2,51/+2,44 | -3,50/-4,56 |

Leitura: só o descasamento é positivo nas quatro janelas nos
dois recortes; consenso/agressiva brilham em janeiro e não
repetem (janela, não método); outubro pior janela. 5-6
carteiras/janela, janelas sobrepostas. Detalhe em
`ttm_julho_outubro_aprendizados.md`. Nada adotado, paper e
pré-registros intactos.

## TTM anual 12 meses de entrada (30/12/2026)

Pedido de Rafael: todos os meses, mesmo desenho TTM anual
variante B, corte dia 15, janelas 6 carteiras
15/mês/2020-15/mês/2026 (jul/out deslocados um ano vs rodada
anterior; jan/abr ponte idêntica). Excesso vs BOVA11 da
janela, completo/sem 1ª perna, médias dos 12 meses:
descasamento +5,70/+1,23 (positivo 10/12 e 8/12; contra
universo +10,35/+8,99, positivo 12/12 nos dois recortes),
consenso -1,69/-5,04 (3/12 e 2/12), agressiva -2,53/-4,80,
agressiva+D3 -2,26/-4,47, GB EV -2,88, GB VM -3,25, tilt
-2,13 completo. Outubro não é vale isolado: set/nov/dez tão
ruins para consenso/agressiva (consenso completo -2,39/-3,32/
-4,55/-4,03); padrão é entrada de 2º semestre pior para a
família GB (consenso 1S -0,01 vs 2S -3,38; agressiva +1,95
vs -7,00 completo), descasamento sem vale em outubro
(+2,18/+0,22), meses ruins jun/jul. Janelas sobrepostas,
5-6 carteiras, benchmark próprio por janela. Detalhe em
`ttm_12meses_aprendizados.md`. Nada adotado, paper e
pré-registros intactos.

## Descasamento top5 contra top10 (30/12/2026)

Pedido de Rafael, pensando em paper novo em jan/2027.
Excesso vs BOVA11 completo/sem 1ª perna: anual abril
2020-2026 top5 +17,09/+10,78 vs top10 +14,21/+3,56; longa
2016-2026 +9,68/+10,92 vs +10,54/+10,14, pré-2020 top5
-0,08 vs top10 +5,51; TTM trimestral +22,80/+20,77 vs
+13,75/+12,84; TTM janeiro +1,94/-0,45 vs +12,04/+14,15;
média 12 meses +3,43/-0,96 (4/12 positivos sem 1ª perna) vs
+5,70/+1,23 (8/12). Drawdown médio 12 meses sem 1ª perna
-14,1% vs -5,6%. Leitura: top10 é a concentração robusta;
top5 ganha em abril/trimestral e perde em janeiro e
pré-2020. Corte jan/2027 descasamento top5 AXIA3 YDUQ3 MOTV3
HAPV3 RIAA3, top10 + DASA3 RAIL3 RADL3 NATU3 VULC3, os 10
elegíveis CAFI nos critérios conferíveis. Detalhe em
`descasamento_top5_top10_aprendizados.md`. Nada adotado,
paper intacto até decisão dele.

## Descasamento top8 para CAFI (30/12/2026)

Pedido de Rafael: top8 (limite CAFI) contra top5/top10.
Excesso vs BOVA11 completo/sem 1ª perna: top8 abril
+18,45/+5,38, longa +11,13/+12,73 (pré-2020 +1,42, atrás
do top10 +5,51), TTM trimestral +16,21/+14,54, janeiro
+12,53/+12,75 (empata top10, sem colapso do top5), média
12 meses +5,90/+1,38, positivo 10/12 e 9/12, contra
universo +10,55/+9,14. Drawdown janeiro -15,0% vs -8,7%
top10. Corte jan/2027 top8: AXIA3 YDUQ3 MOTV3 HAPV3 RIAA3
DASA3 RAIL3 RADL3, os 8 elegíveis CAFI nos critérios
conferíveis (MOTV3 dívida/PL 2,09; HAPV3/DASA3 margem
negativa, um critério cada). Rascunho de voto em
`cafi_voto_janeiro2027_descasamento_top8.md`, nada postado.
Detalhe em `descasamento_top8_aprendizados.md`.

## Descasamento top10 só positivo (30/12/2026)

Pedido de Rafael: top10 filtrado descasamento > 0, leituras
vaga fixa com caixa a 10%/ano e renormalizado entre
positivos, todas as janelas. Resultado: filtro ativo 1 vez
em 112 pernas (abril/2016, n=23, 7 positivos); 12 meses,
trimestral, janeiro e abril 2020-2026 idênticos ao top10
sem filtro (caixa médio 0%). Longa 2016-2026 piora:
completo +10,54 top10 vs +8,82 vaga vs +9,05 renormalizado;
pré-2020 +5,51 vs +1,55 vs +2,08. Leitura: filtro
redundante, ranking já seleciona positivos; como trava é
barato, evidência não pede incluir no protocolo (jan/2027
limiar +22,97 p.p., inativo na estreia). Detalhe em
`descasamento_positivo_aprendizados.md`. Nada adotado,
protocolo intacto.

## Descasamento top10 limiar >10 p.p. (30/12/2026)

Pedido de Rafael na sequência do filtro >0: top10 só com
descasamento >10 p.p./ano, vaga fixa caixa 10%/ano e
renormalizado. Limiar morde 6/112 pernas (abr/2016-17,
mai-jun/2021, jan/2020, trimestral mai/2021); jan/2027
inativo (+22,97). Excesso BOVA11 completo/sem 1ª perna:
abril idêntico +14,21/+3,56; longa +7,81/+8,92 vaga e
+9,05/+9,86 renorm vs +10,54/+10,14 sem filtro, pré-2020
−0,73/+2,08 vs +5,51; trimestral +14,80/+13,93 vaga vs
+13,75/+12,84; janeiro +12,76/+14,14 vs +12,04/+14,15;
média 12 meses +5,89/+1,37 vaga vs +5,70/+1,23. Leitura:
ajuda em queda, atrapalha em alta, ganho médio dentro do
ruído; evidência não pede incluir no protocolo. Detalhe em
`descasamento_maior10_aprendizados.md`. Nada adotado.

## Auditoria CAFI Pense Rico (30/12/2026)

Reconstrução dos votos do tópico 93 (5.597 posts, API pública),
dez/2016-nov/2026, top8 ponderado por votos, custo 25 bps/giro.
Validação 7,44/8 vs oficial textual desde nov/2018; 2016-2018
subconta votos do fórum InfoMoney. CAGR sem/com custo: completa
CAFI 19,60/17,22, cadu 15,31/14,66, IBOV 11,16, S&P BRL 18,31,
CDI 9,34; confiável 2019+ CAFI 17,20/15,13, cadu 9,39/9,05,
IBOV 9,35, S&P BRL 19,88. sr_fouquet votado nov/2018-dez/2023
12,54/12,03 vs IBOV 8,65. Votantes pico 74 mar/2020, correlação
com retorno IBOV -0,10 mês e defasagens nulas; atividade segue
ciclo próprio. Detalhe em `cafi_auditoria_aprendizados.md`.
Nada adotado, nada postado.

## Planilhas valuation Pense Rico (30/12/2026)
39 planilhas de 480termopile/sr_fouquet copiadas ao Drive do Rafael e
extraídas em JSON (45.985 fórmulas) ao Quant2 privado. FCFF Damodaran
10a + perpetuidade ROC/reinvestimento e retornos excedentes p/
financeiras; erros de fórmula catalogados (ano omitido, desconto não
acumulado, múltiplos duplicados, cotação ao vivo em modelo datado).
Teste proxy residual fade ROE→Ke Hamada 27,32/9,77 sem2020, excesso
+10,45/-1,00; FCFF vendas/capital 17,25/1,67. Não desloca líderes.
Detalhe em `analise_planilhas_valuation_aprendizados.md`. Nada adotado.

## PEG de Rafael log(1+g·P/L)/log(1+g) (30/12/2026)

Variante do post dele no Pense Rico, top10 menor melhor,
g=cresc. exponencial lucro, P/L<=0 fora dos métodos de P/L,
g<=0 fora dos PEG (cobertura ~62% abril, ~50% jan/trim).
Excesso BOVA11 completo/sem 1ª perna: abril PEG Rafael
+4,27/-4,69, clássico +5,01/-4,27, P/L -0,60/-10,02, Graham
+4,88/-4,72; longa +5,48/+4,74 vs clássico +3,82/+2,93 e
Graham +8,00/+8,65, pré-2020 +7,21 vs +2,18/+12,54;
trimestral +6,24/+6,21 vs +7,09/+6,91; janeiro +7,88/+8,85
vs clássico +12,07/+14,86; média 12 meses -0,49/-4,70 vs
+1,36/-2,92. Hierarquia PEG>>P/L>>Graham não se confirma
(Graham vence longa/abril, PEGs vencem jan/trim, P/L pior);
log comprime prêmio de crescimento e perde do clássico fora
da longa. Não desloca descasamento/consenso. Detalhe em
`peg_rafael_aprendizados.md`. Nada adotado.

## 31/12/2026 — SSRN 151 Trading Strategies
Baixa vol defensiva (média 12m +2,12/+2,83, beta ~0,55); momentum residual e reversão 1m reprovados; combo descasamento+baixa vol trimestral +12,22/+13,35 com drawdown -6,0% vs -24,7% do descasamento. Nada adotado. Detalhe analise_ssrn3453295_aprendizados.md.

## Modelo alvo retorno ano seguinte (31/12/2026)
Eleição 12 votantes sobre retorno log 12m: nenhuma >60%; liquidez
corrente 6/12, log patrimônio 5/12, margem EBIT e patrimônio/ativo
circ. 4/12, DY 3/12; Boruta/knockoffs/lasso zero votos. Walk-forward
sem vazamento de rótulo, top10 25bps. Excesso BOVA11 completo/sem
1ª perna: GB todas abril -12,01/-13,54, trimestral -15,97/-16,68,
janeiro -6,74/-5,65, média 12m -6,20/-8,80 (Spearman -0,075);
logística melhor das novas +6,92/-2,30 abril, +8,00/+8,55 janeiro,
-2,71/-2,91 trimestral, +0,54/-3,36 média 12m (Spearman +0,151);
eleitas piores que todas mesmo com viés de seleção. Não desloca
descasamento/consenso. Detalhe modelo_retorno_ano_seguinte_aprendizados.md.
Nada adotado.

## Modelo fundamentalista + técnico anual (31/12/2026)
21 fundamentalistas + 10 técnicas point-in-time (momentum 12-1/6-1,
ret 1m, vol 12m/3m, dist. máxima 52s, RSI14, preço/MM50, MM50/MM200,
volume relativo; cobertura 97,6-100%), alvos retorno log 12m e
classificação bate BOVA11, GB/OLS/logística hiperparâmetros fixos,
eleição 12 votantes conjunto e por família (nenhuma >60%; melhor
técnica dist. máxima 4/12, na família preço/MM50 7/12), walk-forward
treino <=t-12m. Excesso BOVA11 completo/sem 1ª perna: logística
fund+tec abril +8,66/-5,45, longa +7,12/+8,66, janeiro
+8,86/+10,66, média 12m +0,96/-4,74, Spearman abril +0,203 (vs
+0,151 só fund, descasamento +0,236); GB fund+tec desastroso
-16,13/-18,81 abril, pior que GB só fund; só técnica fraca; eleitas
não ajudam. Descasamento lidera todas as réguas/recortes;
momentum+GB nesta ponte TTM +0,75/-2,74 abril. Logística fund+tec
registrada como hipótese, sem adoção. Detalhe
`modelo_fundamental_tecnico_anual_aprendizados.md`. Nada adotado.

## Outliers no modelo fund+tec (31/12/2026)
Desenhos declarados 1/99 e 5/95 sem otimizar: alvo winsorizado,
remover treino fora dos percentis, features winsorizadas, seleção
ranks 3-12 (pula top2). Rodada anterior já winsorizava alvo+features
1/99; réplica reproduziu ao centésimo. Sem tratamento: GB abril
-14,79/-15,10, OLS +6,22/-5,79, logística +4,61/-9,15 (Spearman
+0,213, maior dos modelos). Alvo winsor melhora GB mas segue
desastre; remover treino 1/99 piora GB (-19,41), remover 5/95 salta
(+2,98 abril, +4,37/+2,96 longa) — não monotônico, ruído. Pula top2
é o tratamento mais consistente e só p/ GB (abril -4,59, longa
-3,81, janeiro -10,86, 12m -6,43): maldição do vencedor no topo do
ranking. Features w1/99 ajudam OLS/logística (OLS abril
+10,47/-2,00, longa +9,10/+10,44, mas janeiro -4,29 e 12m
-5,46/-11,50, frágil de calendário); w5/95 destrói. Nenhuma das 30
células desloca descasamento. Detalhe `modelo_outliers_aprendizados.md`.
Nada adotado.

## Setup CBL melhorias (31/12/2026)
Variantes de uma mudança, sem grade, família de 10, placebo cobrando
seleção: stop 1xATR -0,20%/trade (bruto +0,30%, sem 2020 +0,04%),
saida tempo 5d -0,32%, limite -2% -0,45%, confirmacao -0,49%, combo
-0,46%, base -0,51%, alvo metade -0,56%, so liquido -0,59%, tendencia
>MM200 -0,63%. Diagnostico: stop -0,72% = 0,18x ATR mediano (4,04%),
88,5% stop, 77,7% no 1o pregao; bruto ~zero, custo faz o resto.
p selecao=0,69: nenhuma melhora robusta, geometria redistribui o
zero, falta sinal. Detalhe `setup_cbl_melhorias_aprendizados.md`.
Nada adotado.

## CCI+estocastico+volume, tecnicas classicas (31/12/2026)
Desenhos declarados, universo liquido, saida stop 1,5xATR/10 pregoes,
25 bps/ponta, retorno medio liquido/trade: rompimento (max20, CCI
cruza +100, estocastico 50-85, volume>1,5x) n=630 +0,61%, sem2020
+0,69%, metades +0,44/+0,76, p placebo individual 0,023; divergencia
n=11 -0,08%; pullback n=205 -0,77%; reversao em tendencia n=381
-0,89%. p selecao entre os 4 = 0,447: rompimento e o menos ruim e
unico positivo nas duas metades, mas nao e efeito demonstrado.
Indicadores servem como confirmacao de forca, nao detector de fundo.
Detalhe `indicadores_cci_estocastico_volume_aprendizados.md`.
Nada adotado.

## Modelos localquant.dev (31/12/2026)
Declarados, top10, 25 bps, excesso completo/sem primeira perna:
BAB menor beta abril -0,14/+1,52, longa +3,17/+2,26, janeiro
+8,95/+12,98, media 12m +3,13/+2,75, beta ~0,6: achado defensivo
consistente entre calendarios, candidata ingrediente, sem adocao.
Quality+value +4,34/+0,88, +4,27/+4,34, +2,88/+1,13, 12m
-0,61/-2,76. TSMOM long-only e momentum 12-1 negativos em abril/
janeiro/12m. Reversao 1m desastrosa. PEAD SUE sazonal: quintil
sup. excesso 60 pregoes +0,77%, inf. -3,38%, mediana sup. negativa.
Pairs distancia mensal CAGR -2,34%. Dimensionamento descasamento:
igual 32,61%/vol23,7/DD-25,9; Kelly frac 32,49/22,3/-22,8; HRP
29,37/20,2/-19,9; shrinkage 25,44/19,7/-18,6; vol target
27,76/20,7/-22,1. Placebo aleatorio abril p=0,060 p/ melhor novo
antes de cobrar busca. Nenhum desloca descasamento. Detalhe
`localquant_testes_aprendizados.md`. Nada adotado.

## Fronteira eficiente top10 descasamento (31/12/2026)
Janela comum 03/07/2025-30/12/2026 (371 retornos, NATU3 sem serie
2020-2025), mu geometrico historico, covariancia Ledoit-Wolf,
long-only. Equiponderada -9,5%/vol37,6/Sharpe-0,52; minima variancia
-6,5/29,9; HRP -7,0/32,0; maximo Sharpe +55,6/72,9 com 83% DASA3
(maldicao do vencedor, N efetivo 1,4); teto25% +26,7/39,9; BOVA11
+13,3/23,3. Fronteira dominada por erro de estimacao de mu; uso
defensavel e diagnostico de risco/teto, ponderacao so por risco se
um dia. Detalhe `fronteira_eficiente_top10.md`. Nada adotado.
