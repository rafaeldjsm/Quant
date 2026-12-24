# Mitos sazonais testados na B3

Material preparado em 20/12/2026 a partir dos testes feitos nos scripts  (`varejo_festivo.py`, `sazonalidades.py`; números em
`resultados_2026-12-20.csv`, seção própria no placar consolidado).

## Gancho

Todo mundo já ouviu: "compra varejo antes do Natal", "sell in May
and go away", "efeito janeiro". Testei cada mito com a mesma régua
e as ressalvas na mesa. Um deles sobrevive melhor que os outros, e não é o do Natal.

## Método

- Varejo: cesta equiponderada de MGLU3, LREN3, CEAB3, VIVA3,
  LJQQ3, SBFG3, ALPA4, AMER3, jan/2015–abr/2026, preços ajustados.
- Sazonalidades: BOVA11, 2009–abr/2026.
- Fora do mercado = caixa a 10%/ano. Os números das tabelas são
  brutos; na seção das curvas, o custo entra: 10 bps por entrada e
  por saída sobre a posição total, inclusive na entrada inicial do
  BOVA11, para as duas curvas partirem da mesma origem.

## Resultados

Varejo festivo. Cesta equiponderada de oito varejistas, retorno
mensal geométrico médio de 2015 a 2026:

| Data festiva | Intervalo | Cesta | BOVA11 no intervalo | Excesso |
|---|---|---:|---:|---:|
| Natal | novembro–dezembro | +1,67%/mês | +1,58%/mês | +0,09%/mês |
| Natal | só dezembro | +2,70%/mês | +1,39%/mês | +1,29%/mês |
| Dia das Mães | maio | +2,70%/mês | −1,00%/mês | +3,74%/mês |
| Dia dos Namorados | junho | +0,66%/mês | +1,24%/mês | −0,57%/mês |

A tabela mostra o truque do "maio mágico": a cesta rende em maio
o mesmo que em dezembro, +2,70% no mês. O excesso de maio é
grande porque o BOVA11 cai −1,00% em maio, não porque o varejo
suba mais. Excesso relativo não é retorno absoluto. Como
estratégia, cesta só nos meses festivos e caixa no resto do ano,
maio sozinho rendeu 12,1% de CAGR e novembro–dezembro 12,0% com
drawdown de −47,5%, contra 13,4% do BOVA11 o ano todo no
recorte. Só maio mais dezembro, 14,2%, passou o índice, e é
justamente a combinação escolhida depois de ver os dados.

Sazonalidades no BOVA11 (buy & hold 9,7% de CAGR): sell in May
10,6% ficando metade do tempo fora; efeito janeiro 10,4% e Santa
rally 10,1% são caixa com um mês de bolsa; segunda-feira é o pior
dia (fora às segundas 12,2%, só segundas 7,5%); outubro, o mês do
medo americano, aqui é bom (+2,01% médio) e sair dele piora
(8,3%). Destaque: turn of month, dentro só nos últimos e primeiros
dias do mês, 14,8% de CAGR, Sharpe 0,44, drawdown −14,9%, com 21%
de exposição.

## As curvas na mesma origem, líquido de custos

Tabela de CAGR não mostra onde a estratégia ganha. A verificação
visual é a curva da estratégia e a do BOVA11 partindo juntas, base
100, escala log, com o custo dentro da plotagem
(`curvas_sazonais.py`, números em `curvas_sazonais_resultado.csv`).

![Sazonalidades no BOVA11 contra buy & hold, líquido de custos](curvas_sazonalidades_bova11.svg)

![Varejo festivo contra BOVA11, líquido de custos](curvas_varejo_festivo.svg)

A leitura honesta do gráfico:

- O custo separa as estratégias pelo giro, não pelo mito. Quem
  troca duas vezes por ano perde só 0,22 a 0,23 p.p. de CAGR:
  sell in May líquido rende 10,4% contra 9,7% do buy & hold,
  efeito janeiro 10,2% e Santa rally 9,8%, os dois últimos sendo
  caixa a 10%/ano com um mês de bolsa, como a curva reta denuncia.
- O turn of month sobrevive ao custo, mas encolhe: de 14,8% bruto
  para 12,0% líquido, arrasto de 2,76 p.p. com 24 trocas por ano.
  Continua acima do buy & hold, com excesso de +2,34 p.p., e a
  curva se separa do índice de forma consistente, não num salto
  só. É o único painel em que a distância cresce o período todo.
- Fora às segundas era ilusão de custo zero: 12,2% bruto vira
  1,4% líquido, arrasto de 10,73 p.p. com 101 trocas por ano. A
  curva líquida anda de lado por 17 anos enquanto o índice vai de
  100 a 480. Sem custo, esse mito parecia o segundo melhor.
- No varejo, nenhuma janela festiva sozinha bate o índice líquido:
  maio 11,8%, novembro–dezembro 11,8% e dezembro 11,9%, contra
  13,4% do BOVA11 no recorte. Maio mais dezembro rende 13,7%
  líquido, excesso de +0,32 p.p., e continua sendo a combinação
  escolhida depois de ver os dados. A curva mostra ainda o risco
  escondido no CAGR: novembro–dezembro tem drawdown de −47,6%.

## Ressalvas honestas

- Turn of month aqui usa dias corridos 28–31 e 1–3, aproximação
  grosseira da janela usual em pregões. Com custo de 10 bps por
  troca ele cai de 14,8% para 12,0% de CAGR; janela em pregões e
  custo real de execução ainda podem mudar a leitura.
- Amostras de meses são pequenas (11 maios, 17 dezembros): padrão
  sazonal e coincidência são difíceis de separar.
- Cesta de varejo com composição de hoje tem viés de sobrevivência.
- Caixa a 10%/ano é premissa, não CDI realizado ano a ano.

## Fecho sugerido

O mercado precifica o óbvio: Natal não paga prêmio a quem compra
na época. O que sobra de sazonalidade aproveitável, se sobra, está
em fluxo (turn of month), não em data festiva — e mesmo esse, já
líquido de custo, pede janela em pregões antes de virar estratégia.
E mito com giro alto, como sair toda segunda, não sobrevive ao
primeiro custo que aparece.
