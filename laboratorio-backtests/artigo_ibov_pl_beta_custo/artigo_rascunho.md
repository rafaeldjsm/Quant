# O P/L do Ibovespa, o beta e o custo de capital: três médias que enganam

*Rascunho para aprovação. Não publicado. Premissas e limitações declaradas ao
longo do texto; código e dados ao lado deste arquivo.*

## A pergunta

O Ibovespa está caro? A resposta que circula, inclusive na foto de P/L
histórico do Bruno Mazzoni compartilhada no Fórum Pense Rico em abril de
2025, é comparar o P/L atual com a média histórica: cerca de 13,5 vezes em
fevereiro de 2026, contra média de aproximadamente 11 vezes desde 2000, na
leitura dele. Antes de concordar ou discordar, vale perguntar como esse
número é calculado. Porque "P/L médio" pode ser três coisas diferentes, e
duas delas estão erradas para a pergunta.

## O erro da média dos P/Ls

Na carteira teórica atual, 76 papéis, preços de 30/12/2026, o P/L divulgado
agregado é 9,3 vezes, valor de mercado total dividido pelo lucro total.
Recalculei de três jeitos com os P/Ls individuais:

- média simples dos 66 P/Ls positivos: **14,7 vezes**;
- média ponderada pelo peso, ainda aritmética: **22,1 vezes**;
- média harmônica ponderada pelo peso: **9,1 vezes**, perto dos 9,3
  divulgados. A diferença é lucro negativo e arredondamento.

A média simples trata a Vale, P/L de 109,7 vezes porque o lucro TTM desabou,
como se ela fosse a bolsa inteira. E a ponderada aritmética piora: multiplica
o P/L gigante pelo peso grande. O correto é somar valores de mercado e somar
lucros, ou, equivalentemente, ponderar o earnings yield, lucro sobre preço,
e inverter no fim. P/L é razão; razão se agrega pelo denominador.

A distribuição mostra o mesmo: mediana de 8,8 vezes, cauda longa até 109,7.
Dez papéis têm lucro TTM negativo e nem entram na média simples, outro viés:
excluir prejuízo embeleza o múltiplo.

![Distribuição do P/L](pl_distribuicao.png)

## Desde 2016, com o que dá para reconstruir

Reconstruir o P/L oficial histórico exige composição histórica e lucro de
todas as empresas, inclusive financeiras. Meu painel local, CVM por data de
entrega, cobre 48 dos 76 papéis atuais, 56,0% do peso, sem financeiras, e
cada corte trimestral tem de 11 a 38 papéis com dados completos. É amostra
não financeira da composição atual, com viés de sobrevivência declarado, não
o Ibovespa oficial. Dito isso, a série ensina:

- P/L agregado da amostra: mediana histórica de 12,3 vezes, de 4,3 a 53,3,
  os extremos são colapso de lucro, não euforia de preço;
- média simples dos P/Ls positivos: mediana de 22,3 vezes, quase o dobro do
  agregado, sempre acima;
- no corte de novembro de 2026, agregado de 8,4 vezes contra média simples
  de 18,1 vezes.

Quem compara média simples atual com média histórica agregada, ou o
contrário, conclui o que quiser.

![P/L histórico da amostra](pl_historico.png)

## Medo, otimismo e a TIR implícita

O inverso do P/L, earnings yield, é uma TIR simplificada: quanto de lucro
anual cada real investido compra hoje. A 9,3 vezes, são 10,7% ao ano. Com a
Selic a 13,75%, o lucro corrente rende menos que a renda fixa sem risco. Isso
não prova sobrepreço: prova que o preço embute crescimento. No modelo de
Gordon, retorno esperado é dividend yield mais crescimento. Com DY divulgado
de 4,44% e custo de capital próprio da ordem de 19% a 20% ao ano nas
premissas abaixo, o crescimento perpétuo implícito seria de 15% ao ano, que
ninguém assina. As saídas honestas são três: o lucro TTM está deprimido e
vai normalizar, o custo de capital relevante é menor que o das minhas
premissas, ou há otimismo no preço. Medo e otimismo moram nessa diferença,
não no P/L sozinho.

## Ibovespa dolarizado

De janeiro de 2016 a dezembro de 2026, o Ibovespa multiplicou por 4,16 em
reais e por 2,98 em dólares, com o câmbio de R$ 4,07 para R$ 5,67 por dólar
na cotação da época de cada mês. Para o investidor estrangeiro, e para quem
compara com S&P 500, um terço do ganho em reais foi devolvido pelo câmbio.

![Ibovespa dolarizado](ibov_dolarizado.png)

## Beta não é medida exata

Estimei o beta dos 76 papéis, retornos semanais de 2022 a 2026 contra o
Ibovespa, 75 estimáveis, a NATU3 sem série contínua. Mediana de 1,10, média
de 1,18, de −0,04, Suzano, a 2,86, Magazine Luiza. O erro padrão mediano é
0,085, intervalo de 95% de ±0,17 em torno da estimativa. E o R² mediano é
0,39: em geral, 61% da variação semanal do papel não tem nada a ver com o
índice. Dizer "se o Ibovespa subir 10%, a ação sobe beta vezes 10%" ignora
que o resíduo semanal típico é maior que o sinal.

![Beta e precisão](beta_scatter.png)

Por setor, consumo tem beta mediano de 1,67, materiais de 0,62, utilidade
pública de 0,94 com a menor dispersão interna. A ANOVA de uma via atribui
29,3% da variância do beta ao setor, p = 0,0017, e o Kruskal-Wallis confirma,
p = 0,0011. Para o log do P/L, 22,2% entre setores, p = 0,041. Setor importa,
mas 70% da variação do beta está dentro dos setores, empresa a empresa.

![Beta por setor](beta_setores.png)

## VIX, VaR e o medo medido

O Brasil não tem índice de volatilidade implícita oficial da B3. O IVol-BR,
do NEFIN/USP, segue a metodologia do VIX sobre opções do Ibovespa, com
ajustes para a baixa liquidez, e mede a volatilidade esperada de dois meses.
Sem a série oficial em mãos, uso proxy declarada: VIX americano e
volatilidade realizada do Ibovespa em 21 dias.

O VaR histórico de um dia do Ibovespa, 10 anos: 2,06% a 95% de confiança e
3,38% a 99%, com expected shortfall de 3,39% e 6,72%. Em um ano, 25,3% de
volatilidade realizada. VaR é foto do passado recente, não teto de perda: o
expected shortfall mostra que, quando o VaR é rompido, a perda média é bem
maior.

![VIX e volatilidade](vix_vol.png)

## Custo de capital próprio, Assaf e as premissas

Assaf Neto, Lima e Araújo, na RAUSP de 2008, propõem calcular o Ke brasileiro
por benchmark americano: taxa livre de risco dos EUA, mais beta vezes prêmio
de mercado americano, mais risco-país, com ajuste pela volatilidade relativa.
A página de indicadores do Instituto Assaf lista Ke, prêmio pelo risco do
acionista e WACC na amostra pareada, mas os valores não estão abertos na
página consultada.

Calculei das duas formas, premissas declaradas e ilustrativas. Local: Selic
de 13,75% mais beta vezes prêmio de 5,5%. Assaf simplificado: 4,5% mais beta
vezes 5,0%, mais risco-país de 2,0%, convertido a reais por diferencial de
inflação de 2,5 pontos. Resultado: Ke local mediano de 19,8% ao ano, de
13,5% a 29,5%; Ke Assaf em reais mediano de 14,8%, de 8,9% a 23,8%. A
diferença de 5 pontos entre métodos é maior que a diferença entre a maioria
das empresas. Custo de capital é premissa com roupa de número: quem não
declara Rf, prêmio e risco-país não calculou, chutou.

![Distribuição do Ke](ke_distribuicao.png)

## Conclusão prática

Três lições. Primeira, P/L de índice se agrega somando lucro, nunca tirando
média de múltiplos. Segunda, earnings yield abaixo da Selic não é sentença
de caro, é a conta do crescimento implícito que precisa ser assinada.
Terceira, beta e Ke são estimativas com erro padrão e premissas; usá-los
como constantes exatas é o mesmo erro da média dos P/Ls, precisão falsa sobre
número frágil.

## Fontes e premissas

- Composição, pesos e P/Ls atuais: carteira teórica de 04/01/2027, preços de
  30/12/2026, via Dados de Mercado e Cotações Hoje, consulta em 02/01/2027.
- Foto do fórum: Pense Rico, análise fundamentalista, post 925, abril de
  2025, imagem do Bruno Mazzoni; leitura de 13,5 vezes e média de 11 vezes
  de postagem dele de fevereiro de 2026.
- Histórico: painel local CVM por data de entrega e preços yfinance,
  amostra declarada acima. Preços diários yfinance ajustados.
- Assaf Neto, Lima e Araújo, RAUSP 43(1), 2008; Instituto Assaf, indicadores
  com amostra pareada.
- IVol-BR: Astorino e coautores, Revista Brasileira de Economia, 2017;
  NEFIN/USP.
- Selic meta de 13,75% ao ano, Copom de dezembro de 2026.
- Código: `analise_ibov_pl_beta_custo.py`; dados nos CSVs ao lado. Sem
  recomendação de investimento.
