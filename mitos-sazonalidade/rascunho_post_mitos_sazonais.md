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
- Fora do mercado = caixa a 10%/ano. Sem custos de giro (ressalva
  explícita, principalmente no turn of month).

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

## Ressalvas honestas

- Turn of month aqui usa dias corridos 28–31 e 1–3, aproximação
  grosseira da janela usual em pregões; custos de giro mensal não
  descontados podem comer boa parte do excesso.
- Amostras de meses são pequenas (11 maios, 17 dezembros): padrão
  sazonal e coincidência são difíceis de separar.
- Cesta de varejo com composição de hoje tem viés de sobrevivência.
- Caixa a 10%/ano é premissa, não CDI realizado ano a ano.

## Fecho sugerido

O mercado precifica o óbvio: Natal não paga prêmio a quem compra
na época. O que sobra de sazonalidade aproveitável, se sobra, está
em fluxo (turn of month), não em data festiva — e mesmo esse pede
custo e janela em pregões antes de virar estratégia.
