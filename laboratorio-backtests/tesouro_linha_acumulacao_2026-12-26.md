# Linha de acumulação do Tesouro Prefixado — teste de 26/12/2026

## Veredito em linguagem simples

Girar pela linha não pagou de forma robusta. No recorte longo
(04/01/2010 a 23/12/2026), as melhores variantes da regra empataram
com simplesmente segurar o prefixado rolando no vencimento: a âncora
fixa com margem de 2 p.p. fez CAGR líquido de 8,94% ao ano contra
8,84% do segurar (+0,10 p.p.) e a âncora móvel com limiar de 10%
fez 8,93% (+0,09 p.p.). Margem zero, que é girar por qualquer desvio
da linha, perdeu: 8,28% (−0,56 p.p.), com 29 giros. O que a regra
entrega de verdade é menos queda no caminho: drawdown máximo de
−2,7% a −4,4% nas variantes de margem larga contra −14,7% do segurar,
porque ela passa a maior parte do tempo em Tesouro Selic (tempo em
prefixado de 14% a 36% nas âncoras fixas). É uma troca de retorno por
tranquilidade, não uma reta mais inclinada de graça.

O teste decisivo é o recorte sem o episódio de alta de juros de
2021–2022, o análogo do "sem 2020" das ações: fora dele, segurar fez
10,22% ao ano e nenhuma variante da linha passou de 9,55%. Ou seja, o
empate no período cheio vem de ter escapado da alta de 2021–2022
estando em Selic; nos anos de queda de juros, estar fora do prefixado
custou mais do que o giro capturou.

## Desenho (fixado antes de rodar)

- **Dados:** CSV oficial diário do Tesouro Transparente, "Taxas dos
  Títulos Ofertados pelo Tesouro Direto" (PU e taxa de compra e de
  venda da manhã), baixado em 26/12/2026, última data 23/12/2026.
  Só Tesouro Prefixado sem cupom e Tesouro Selic.
- **Regra em taxa:** preço abaixo da linha equivale a taxa implícita
  acima da contratada, então compra com taxa de compra ≥ âncora +
  margem e vende com taxa de venda ≤ âncora − margem. Margens
  varridas inteiras: 0; 0,5; 1; 2 p.p. Âncora fixa na primeira compra
  (taxa de 12,49% em 04/01/2010, título de 01/01/2013) e variante
  reancorada a cada compra. Âncora móvel como limiar absoluto de
  8/10/12/14% com histerese de 1 p.p. para vender.
- **Título-alvo:** prefixado sem cupom com vencimento mais próximo de
  3 anos na compra. **Caixa:** Tesouro Selic de vencimento mais
  distante, com os mesmos custos, não taxa fixa assumida.
- **Custos:** spread pelos PUs oficiais de compra/venda, custódia de
  0,20% a.a. sobre o saldo e IR regressivo (22,5% a 15%) sobre o ganho
  a cada venda ou resgate. Prejuízo realizado não compensa ganho
  futuro. Capital fictício de R$ 100 mil, sem dinheiro real. No fim do
  recorte a posição é liquidada a PU de venda com IR. Marcação diária
  líquida do IR provisionado.
- **Benchmarks:** segurar o alvo até o vencimento e rolar para novo
  alvo; e Tesouro Selic sempre. Retornos em CAGR geométrico, excesso
  em p.p. contra os dois.

Script: `tesouro_linha_acumulacao.py`. Saídas:
`tesouro_linha_acumulacao_resultado.csv`,
`tesouro_linha_acumulacao_trades.csv`,
`tesouro_linha_acumulacao_curvas.csv` e as variantes
`_inicio2015` e `_inicio2020` de robustez.

## Resultado principal (04/01/2010 a 23/12/2026, líquido de custos)

| Estratégia | CAGR | Sem alta 2021–2022 | 2010–2019 | 2020 em diante | Excesso vs. segurar | Excesso vs. Selic | Drawdown | Giros | Tempo em prefixado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Segurar rolando (benchmark) | 8,84% | 10,22% | 9,87% | 7,42% | — | +0,34 p.p. | −14,65% | 0 | 100% |
| Tesouro Selic (benchmark) | 8,50% | 8,69% | 8,34% | 8,76% | −0,34 p.p. | — | −0,19% | 0 | 0% |
| Fixa margem 0 | 8,28% | 8,42% | 8,25% | 8,37% | −0,56 p.p. | −0,22 p.p. | −4,36% | 29 | 32,4% |
| Fixa margem 0,5 p.p. | 8,86% | 8,89% | 8,85% | 8,91% | +0,02 p.p. | +0,36 p.p. | −4,21% | 6 | 36,2% |
| Fixa margem 1 p.p. | 8,80% | 8,93% | 8,68% | 9,01% | −0,04 p.p. | +0,30 p.p. | −4,05% | 3 | 29,6% |
| Fixa margem 2 p.p. | 8,94% | 9,20% | 9,10% | 8,74% | +0,10 p.p. | +0,44 p.p. | −2,72% | 2 | 31,0% |
| Fixa reancorada margem 0 | 8,27% | 8,43% | 8,03% | 8,65% | −0,57 p.p. | −0,23 p.p. | −3,75% | 27 | 7,5% |
| Fixa reancorada margem 0,5 p.p. | 8,71% | 8,92% | 8,65% | 8,83% | −0,13 p.p. | +0,21 p.p. | −3,75% | 6 | 11,0% |
| Fixa reancorada margem 1 p.p. | 8,68% | 8,89% | 8,67% | 8,73% | −0,16 p.p. | +0,18 p.p. | −4,05% | 3 | 16,7% |
| Fixa reancorada margem 2 p.p. | 8,89% | 9,13% | 9,00% | 8,77% | +0,05 p.p. | +0,39 p.p. | −2,72% | 2 | 14,0% |
| Móvel limiar 8% | 8,44% | 9,14% | 9,40% | 7,12% | −0,40 p.p. | −0,06 p.p. | −8,01% | 2 | 88,1% |
| Móvel limiar 10% | 8,93% | 9,55% | 9,97% | 7,50% | +0,09 p.p. | +0,43 p.p. | −6,00% | 6 | 71,2% |
| Móvel limiar 12% | 8,49% | 8,64% | 8,51% | 8,49% | −0,35 p.p. | −0,01 p.p. | −4,41% | 3 | 51,6% |
| Móvel limiar 14% | 8,51% | 8,69% | 8,35% | 8,76% | −0,33 p.p. | +0,01 p.p. | −4,34% | 1 | 16,2% |

Exemplo do mecanismo, fixa margem 2 p.p.: comprou em 2010 a 12,49%,
vendeu em 27/09/2011 quando a taxa caiu 2 p.p. abaixo da âncora,
ficou em Selic até 02/09/2015 (taxa de volta acima de 14,49%),
vendeu em 23/02/2017, ficou em Selic até 06/12/2024 e terminou em
prefixado. Dois giros em 17 anos: a margem larga transforma a regra
em "quase nunca girar", e é por isso que ela empata com segurar em
vez de perder como a margem zero.

## Custos: quanto o giro paga

Sem nenhum custo (PU base, sem custódia, sem IR), segurar fez 10,66%,
a fixa reancorada margem 1 fez 10,54% e a móvel limiar 12 fez 10,40%,
contra 10,10% do Selic sem custos. Ou seja, mesmo bruto o giro não
bate segurar neste recorte; os custos cobram cerca de 1,6 a 1,9 p.p.
ao ano de todas as estratégias (IR é a maior parte) e o custo extra
específico de girar é pequeno. O que derruba a regra não é o IR a
cada giro, é o custo de oportunidade de esperar em Selic enquanto o
prefixado sobe na queda de juros.

## Robustez: outro dia de início, outra âncora

A âncora fixa depende da taxa do dia em que se começa, então o mesmo
teste rodou começando em 2015 e em 2020 (CSVs `_inicio2015` e
`_inicio2020`):

- **Início em 05/01/2015:** segurar 8,58%, Selic 8,53%. Melhor
  variante, fixa margem 0,5 com 8,88% (+0,30 p.p. vs. segurar);
  móvel limiar 10 caiu para 8,35% (−0,23 p.p.). Sem 2021–2022,
  segurar fez 10,59% e nenhuma variante passou de 9,13%.
- **Início em 02/01/2020:** segurar 8,04%, Selic 8,65% (começar no
  juro baixo e atravessar a alta pune o prefixado). Fixa reancorada
  margem 2 fez 8,98% (+0,94 p.p. vs. segurar, +0,33 p.p. vs. Selic),
  mas fixa margem 0 fez 7,62% com drawdown de −14,64%: âncora baixa
  prende no título e a regra vira segurar com churn. A variante que
  ganha muda com o início, que é a assinatura de parâmetro minerado,
  não de vantagem estável.

## Ressalvas

- Um único caminho de juros por recorte; os três inícios se
  sobrepõem e não são amostras independentes.
- Título-alvo de ~3 anos; prazos mais longos amplificam tanto o ganho
  do giro quanto o drawdown, e não foram testados.
- PU da manhã do CSV oficial; operação real ao longo do dia pode
  diferir. Isenção de custódia do Selic até R$ 10 mil ignorada.
- Sem cupom apenas; prefixado com juros semestrais e IPCA+ ficam fora,
  como combinado na nota de 24/12/2026.

## Conclusão

Na mesma régua do laboratório, com maior excesso como critério: a
linha de acumulação não supera segurar até o vencimento de forma
robusta, nem na âncora fixa nem na móvel, e fora do episódio de alta
de juros perde com folga. O benefício real é defensivo: margem larga
corta o drawdown de −14,7% para cerca de −3% a −4% ao custo de
passar a maior parte do tempo em Selic. Como hipótese de retorno,
fica reprovada neste desenho; como regra de redução de marcação a
mercado, funciona pelo motivo trivial de estar fora do título.
