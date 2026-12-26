# Quanto os insiders capturam, desde o dia da compra (26/12/2026)

Pergunta: os testes anteriores entravam na divulgação (dia 10 assumido
ou entrega real), porque é quando o público sabe. Quanto captura quem
comprou, medindo do dia exato da primeira compra do cluster, segurando
21, 63 e 126 pregões?

Resposta curta: **em excesso absoluto contra o BOVA11, pouco no primeiro
mês e algo em três meses: +0,08% em 21 pregões, +1,63% em 63 e +1,33%
em 126 (amostra cheia). Contra datas aleatórias nas mesmas ações, porém,
o cluster se destaca em 63 pregões mesmo controlando ano e queda
anterior parecida. O desenho é comprar na queda, inclusive no próprio
dia da compra, e capturar recuperação parcial nos meses seguintes.
Isso não é estratégia operável nem prova de informação privilegiada.**

![Gráfico](insider_clusters_dia_compra.png)

O caminho médio da esquerda usa a coorte com janela completa de −63 a
+126 (cluster n=403, isolada n=1.270), ancorado no fechamento do dia da
compra. As barras da direita usam a subamostra elegível do placebo
(pré-63 e pós-h completos), para real e placebo serem comparáveis; a
amostra cheia de cada horizonte está na tabela abaixo.

## Premissas do teste

| Item | Premissa |
|---|---|
| Fonte | Eventos de `insider_clusters_data_real_eventos.csv` (CVM VLMO 2021–2026, art. 11 da Resolução CVM 44, universo do painel de valor intrínseco); preços yfinance, fechamento ajustado |
| Sinal | Cluster = compras de 2+ tipos de cargo na mesma empresa e mês de referência; isolada = 1 tipo de cargo. Só a data da primeira compra do mês entra |
| Entrada | Fechamento do dia exato da primeira compra (primeiro pregão a partir dela em 34 eventos de fim de semana/feriado); pós-h soma os excessos dos pregões +1..+h |
| Janela anterior | Pré-63 soma os 63 excessos terminando no pregão anterior à compra (−63..−1); o retorno do dia 0 não entra em nenhuma janela e é reportado à parte |
| Janela de preços | 2021-01-01 a 2026-04-16, congelada igual aos testes anteriores; evento sem horizonte completo fica fora daquele horizonte |
| Benchmark | BOVA11; excesso = soma dos excessos diários (estudo de evento, não carteira) |
| Caixa | Não há caixa: nenhum rendimento de caixa entra, nem os 10% ao ano ilustrativos de outros testes |
| Custos e imposto | Zero no bruto; sensibilidade aritmética abaixo |
| Placebo | 1.000 repetições, semente fixa; uma data sorteada por evento, na mesma ação, entre pregões com pré-63 e pós-h completos |
| Código e saída | `insider_clusters_dia_compra.py`; números em `insider_clusters_dia_compra_resultado.csv`, `insider_clusters_dia_compra_placebo.csv` e `insider_clusters_dia_compra_eventos.csv` |

Dois vieses assumidos e declarados, porque a pergunta é captura, não
operação: no dia da compra o mercado não sabe dela (o formulário só sai
no mês seguinte) e o rótulo "cluster" só se fecha no fim do mês, quando
o segundo cargo compra. Ninguém de fora poderia ter entrado assim.

## Resultado absoluto desde a compra

Excesso médio bruto contra o BOVA11, amostra cheia de cada horizonte:

| Grupo | Pré-63 | Dia 0 | Pós-21 | Pós-63 | Pós-126 |
|---|---|---|---|---|---|
| Cluster 2+ cargos | −1,58% (n=432) | −1,06% (n=471) | +0,08% (n=466) | +1,63% (n=458) | +1,33% (n=442) |
| Compra isolada | −1,30% (n=1.421) | −0,25% (n=1.504) | +0,61% (n=1.477) | +0,49% (n=1.437) | −0,13% (n=1.353) |

Mediana do cluster: +0,43% em 21 pregões, +0,82% em 63, −0,19% em 126;
positivos 52,1%, 51,3% e 49,5%. Ou seja, a média de 63 pregões não é
uma minoria de eventos grandes puxando tudo, mas em 126 a mediana já é
negativa: a captura típica é de três meses, não de seis.

Três leituras:

1. **Compram na queda, e no dia da queda.** Antes da compra o cluster já
   ficou −1,58% atrás do BOVA11 em 63 pregões, e no próprio dia da
   primeira compra o excesso médio é −1,06% (mediana −0,55%, só 38% de
   dias positivos), bem mais negativo que o da compra isolada (−0,25%).
   Como a entrada aqui é o fechamento do dia 0, esse tombo do dia não
   entra na captura medida; o preço de execução real do insider é
   desconhecido, e se ele comprou antes do fechamento, parte desse
   −1,06% é dele também.
2. **No primeiro mês, cluster não captura mais que isolada.** Pós-21 do
   cluster (+0,08%) é menor que o da isolada (+0,61%). A vantagem do
   cluster aparece em 63 pregões (+1,63% contra +0,49%) e se mantém,
   menor, em 126 (+1,33% contra −0,13%).
3. **A amostra importa.** Restringindo aos eventos com pré-63 completo
   (a subamostra do placebo, que exclui sobretudo eventos do início de
   2021 sem janela anterior), o cluster cai para −0,22% / +1,11% /
   +0,17% em 21/63/126. Os eventos excluídos tiveram retornos altos;
   por isso a comparação com placebo usa só a subamostra elegível, dos
   dois lados.

Sensibilidade a custos, aritmética sobre o bruto de 63 pregões do
cluster na amostra cheia: custo total de 0,20% por evento reduziria
+1,63% para cerca de +1,43%; 0,50% para cerca de +1,13%, antes de
imposto.

## Placebo: datas aleatórias nas mesmas ações

O universo de ações do painel ficou atrás do BOVA11 no período, então
data aleatória nessas ações tem excesso mediano negativo. A pergunta do
placebo é se a data da compra é melhor que uma data qualquer da mesma
ação. Quatro nulos, do mais simples ao mais exigente: datas aleatórias;
com queda anterior parecida (pré-63 dentro de ±3 p.p.); no mesmo
ano-calendário do evento; mesmo ano e queda parecida (20 candidatas do
ano com pré-63 mais próximo). Cluster, subamostra elegível:

| Horizonte | Real | Placebo simples (mediana, p) | Queda parecida | Mesmo ano | Ano + queda |
|---|---|---|---|---|---|
| 21 pregões (n=427) | −0,22% | −0,58%, p=0,258 | −0,72%, p=0,172 | −0,54%, p=0,271 | −0,26%, p=0,458 |
| 63 pregões (n=419) | +1,11% | −1,67%, p=0,002 | −1,43%, p=0,002 | −1,18%, p=0,002 | −0,45%, p=0,004 |
| 126 pregões (n=403) | +0,17% | −3,25%, p=0,001 | −1,93%, p=0,031 | −1,86%, p=0,013 | −0,98%, p=0,067 |

Em 21 pregões, nada: a data do cluster é indistinguível de data
aleatória com ano e queda parecidos (p=0,458). Em 63 pregões, o cluster
supera os quatro nulos com folga, inclusive o mais exigente: +1,11%
contra mediana placebo de −0,45%, diferença de cerca de 1,6 p.p.,
p=0,004. Em 126, o sinal enfraquece e fica limítrofe no nulo exigente
(p=0,067).

A compra isolada também supera os placebos em 21 e 63 pregões (ano +
queda: p=0,013 e p=0,021), mesmo com excesso absoluto negativo em 63
na subamostra elegível (−0,39%). Ou seja, escolher bem o dia de comprar
a própria ação não é exclusividade do cluster; o cluster captura mais
em valor absoluto nos horizontes de 63 e 126 pregões.

Ressalva do placebo: datas sorteadas não excluem a vizinhança de compras
reais, o que dilui o nulo e torna o teste conservador. E os três
horizontes são leituras da mesma trajetória, não três testes
independentes; o p de 63 pregões não deve ser lido como prova fina,
com eventos sobrepostos no tempo e entre empresas.

## Interpretação

Juntando com os testes de divulgação: entre a compra e o conhecimento
público o excesso era ligeiramente negativo (−0,25% da primeira compra
até a entrega, no teste da data real), e depois da divulgação aparecia
cerca de +0,9% em 21 pregões. Desde a compra, o total em 63 pregões é
+1,63% na amostra cheia. O grosso da captura, portanto, não acontece
escondido antes de o formulário sair; acontece ao longo dos meses
seguintes, boa parte já com o formulário público.

O desenho continua sendo o de comprar a própria queda conhecendo os
fundamentos, com recuperação parcial em cerca de três meses, e não o de
antecipação de fato relevante: quem comprasse à frente de notícia boa
não pública tenderia a capturar no primeiro mês e antes da divulgação,
e é justamente aí que o resultado é zero ou negativo. Chamar isso de
informação privilegiada seguiria sendo exagero, pelas razões já
registradas no relatório da data real. O que este teste acrescenta: a
data escolhida pelo cluster é, em média, melhor que datas comparáveis
da mesma ação no horizonte de três meses, mesmo controlando ano e queda
anterior. É vantagem informacional genérica e lícita sobre a própria
companhia, da ordem de 1 a 1,6 p.p. em três meses, e não um sinal que o
mercado pudesse ter operado no dia, porque no dia ninguém sabia.

## Limites

- Rótulo cluster conhecido só no fim do mês e compra conhecida só no
  mês seguinte: medida de captura com olhar para trás, não estratégia.
- Preço de execução real desconhecido; entrada no fechamento do dia 0
  exclui o movimento do próprio dia (−1,06% em média no cluster).
- Só a primeira compra do mês; compras seguintes e tamanho da posição
  não entram, então "captura" é por evento, não ponderada por volume.
- Cluster por tipo de cargo, não por pessoa; conteúdo do evento pela
  união das versões do formulário, como nos testes anteriores.
- Preços yfinance, janela congelada até 2026-04-16; eventos recentes
  sem horizonte completo ficam fora.
- Eventos sobrepostos: médias, t e p de placebo são ordem de grandeza.
