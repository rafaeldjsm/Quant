# Soma de votos de todos os métodos fundamentalistas (24/12/2026)

Proposta de Rafael: somar os votos (posição) de todas as
estratégias fundamentalistas, escolher as empresas que mais
aparecem nos métodos e montar a carteira com as melhores.
Pesquisa sem dinheiro real; nenhuma troca executada no paper
nem na ADVFN.

## Veredito pelo critério de Rafael (maior excesso)

A soma de votos **não bate a top10 desconto % EV (paper)** em
nenhum recorte. A melhor leitura da proposta é a literal,
aparições em top10 com carteira top10: CAGR geométrico de
22,21% no período completo (excesso de +5,33 p.p. contra
BOVA11 e +5,64 p.p. contra IBOV) e 9,73% sem 2020 (excesso de
-1,05 p.p. e -0,65 p.p.). A top10 EV faz 31,40% (+14,52 p.p.)
e 10,54% sem 2020 (-0,23 p.p.). Ou seja, o consenso dos
métodos dilui justamente o sinal mais forte: a média dos
votantes fica entre os votantes, não acima do melhor deles.
Sem 2020, nenhuma das carteiras desta rodada bate o BOVA11.

Contra a soma de ranks de 16 indicadores top10 sozinha
(21,94% completo, 10,40% sem 2020), a soma de votos top10
ganha no completo por 0,27 p.p. e perde sem 2020 por
0,67 p.p.: empate prático, com o recorte sem 2020 favorável à
soma de ranks.

## Régua

Painel corrigido pela auditoria preço x ações de 21/12/2026,
cortes de abril de 2020 a 2025, retorno total de 12 meses,
equiponderado, exposição total, custo de 25 bps sobre o giro,
sem IR, CAGR geométrico. Benchmarks: BOVA11 16,88% completo
e 10,78% sem 2020; IBOV 16,56% e 10,38%; buy & hold do
universo elegível equiponderado (35 empresas em 2020, 43 em
2021, 56 em 2022, 52 em 2023, 57 em 2024, 62 em 2025,
rebalanceado a cada corte, sem custo) 14,70% e 2,64%.

## Métodos votantes (11, um por família distinta)

GB desconto % de EV (seletor da paper), Eleitas-60+DCF OLS,
DCF puro, PSBe, Bazin DY>=6% adaptado, Magic Formula,
ranking cadu de 4 indicadores, soma de ranks de 16
indicadores, checklist de qualidade de 12 votos, earnings
yield puro e menor EV/EBIT. Todos com seleção anual
reproduzível sobre o painel corrigido; definições no
docstring de `soma_votos_metodos_fundamentalistas.py`.

Fora: variantes da mesma família (GB base, OLS/Ridge/RF
log(EV), yield Ridge/RF, DCF pen25/g=0/WACC+-2, eleitas+DCF
GB, cadu de 3, composto de 5), porque contariam o mesmo
sinal várias vezes; combinações já testadas (qualidade-50 ->
desconto-10 e GB + logística, esta timing diário de outra
régua); blue chips por tamanho; insider, sazonalidade e
técnicos, fora do escopo fundamentalista.

Auditoria de duplicação: earnings yield é EBIT/EV, logo o
ranking de menor EV/EBIT é idêntico ao de earnings yield
puro (mesma carteira top10, mesmos 13,29%/5,98%). Além disso,
a soma de ranks de 16 já contém earnings yield, EV/EBIT,
P/L, P/VP, ROE e DY, que votam também via Magic Formula,
cadu, Bazin e os dois puros: o bloco "barato" pesa mais que
um voto por método. Sensibilidade sem o duplicado
EY/EV-EBIT (10 votantes): aparições top10 idêntica
(22,21%/9,73%, mesma carteira); posições top10 sobe no
completo para 22,57% mas cai sem 2020 para 6,71%. O veredito
não muda.

## Agregações e resultados

A. Aparições (principal, leitura literal): cada método vota
nas suas 10 melhores do corte; desempate pela soma das
posições. B. Soma de posições (Borda, sensibilidade): soma da
posição em todos os métodos, inelegível recebe a pior posição
do corte.

| Carteira | CAGR | Sem 2020 | Excesso BOVA11 | Excesso BOVA11 sem 2020 | Excesso IBOV | Excesso IBOV sem 2020 | Excesso universo | Excesso universo sem 2020 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Aparições top5 | 16,90% | 6,86% | +0,02 p.p. | -3,92 p.p. | +0,34 p.p. | -3,52 p.p. | +2,20 p.p. | +4,22 p.p. |
| Aparições top10 | 22,21% | 9,73% | +5,33 p.p. | -1,05 p.p. | +5,64 p.p. | -0,65 p.p. | +7,51 p.p. | +7,09 p.p. |
| Posições (Borda) top5 | 16,57% | 8,39% | -0,31 p.p. | -2,39 p.p. | +0,01 p.p. | -1,99 p.p. | +1,87 p.p. | +5,75 p.p. |
| Posições (Borda) top10 | 18,62% | 7,38% | +1,75 p.p. | -3,40 p.p. | +2,06 p.p. | -3,00 p.p. | +3,93 p.p. | +4,74 p.p. |
| Referência: top10 desconto % EV (paper) | 31,40% | 10,54% | +14,52 p.p. | -0,23 p.p. | +14,84 p.p. | +0,17 p.p. | +16,70 p.p. | +7,90 p.p. |

Ressalvas (não são o critério): Sharpe anual sobre caixa de
10%/ano e drawdown anual, seis observações: aparições top10
0,40 e -13,05%; posições top10 0,33 e -16,53%; top10 EV 0,42
e -4,82%. Concentrar em top5 piora as duas agregações no
completo: o consenso precisa de largura, os nomes mais
votados não são os de maior retorno.

Votantes sozinhos em top10, mesma régua (CAGR/sem 2020): GB
desconto % EV 31,40%/10,54%; Eleitas-60+DCF OLS
27,54%/7,76%; Bazin 23,29%/8,10%; soma de ranks 16
21,94%/10,40%; DCF 19,35%/7,44%; PSBe 18,40%/3,18%; cadu
17,48%/3,65%; Magic Formula 14,57%/8,39%; earnings yield e
menor EV/EBIT 13,29%/5,98%; checklist 12,85%/1,82%. Ponte de
vintage: Bazin e cadu aqui usam a coluna DY gravada no
painel de previsões, a mesma base da soma de ranks; na rodada
do campeão de 21/12, com DY rebaixado do yfinance, Bazin era
24,49%/9,36% e cadu top10 18,05%/4,26%.

Quem mais aparece (aparições de 11, top do corte): 2020
PNVL3 e RAPT4 com 8; 2021 BEEF3, GOAU4 e DEXP3 com 10; 2022
USIM5 com 11 (unanimidade, único caso); 2023 KEPL3 e RAPT4
com 10; 2024 GOAU4 com 10; 2025 ISAE4 e KEPL3 com 7.
Composições completas por ano no CSV.

## Limites

Seis observações anuais (cinco sem 2020); universo da lista
atual, viés de sobrevivência. Padrões de prova mistos:
descontos ML/DCF/PSBe walk-forward, regras de ranking e
checklist fixas avaliadas no período que as inspirou. A
agregação é regra fixa nova, sem treino, mas proposta depois
de ver os vencedores no mesmo período: não é fora da
amostra. Foram olhadas quatro carteiras da agregação (duas
agregações x dois tamanhos) mais duas sensibilidades; a
melhor delas carrega viés de seleção entre variantes.

Arquivos: `soma_votos_metodos_fundamentalistas.py`,
`soma_votos_metodos_fundamentalistas.csv`,
`soma_votos_metodos_fundamentalistas_votos.csv` (aparições e
soma de posições por empresa e corte) e
`soma_votos_metodos_fundamentalistas_top10_por_metodo.csv`.
