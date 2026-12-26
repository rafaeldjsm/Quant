# Clusters de insiders com a data real de entrega na CVM (26/12/2026)

Pergunta: o teste original (`insider_clusters.py`) assumia que o mercado só
conhecia as compras do mês M no dia 10 do mês M+1. O que muda com a data real
de entrega do formulário? E o retorno antes da divulgação indicaria
informação privilegiada?

Resposta curta: **a data real muda quase nada, e chamar de informação
privilegiada seria exagero. O movimento pré-divulgação aponta para o lado
oposto: em média, os clusters compram depois de a ação já ter caído em
relação ao BOVA11, e o preço não sobe entre a compra e o conhecimento
público.**

![Gráfico](insider_clusters_data_real.png)

## Premissas do teste

| Item | Premissa |
|---|---|
| Fonte | CVM dados abertos, VLMO (art. 11 da Resolução CVM 44), 2021–2026; preços yfinance, fechamento ajustado |
| Universo | Empresas do painel de valor intrínseco, mapa CNPJ → ticker, igual ao teste original |
| Sinal | Cluster = compras de 2+ tipos de cargo na mesma empresa e mês de referência; isolada = 1 tipo de cargo |
| Janela de preços | 2021-01-01 a 2026-04-16, a mesma do teste original, para comparação na mesma régua e amostra |
| Entrada | Primeiro pregão a partir da data de conhecimento (dia 10 assumido ou entrega real) |
| Horizontes | 21, 63 e 126 pregões; pré-divulgação: 21 e 63 pregões antes da entrega e da 1ª compra até a entrega |
| Benchmark | BOVA11; excesso = soma dos excessos diários (estudo de evento, não carteira) |
| Caixa | Não há caixa: nenhum rendimento de caixa entra, nem os 10% ao ano ilustrativos de outros testes |
| Custos e imposto | Zero no bruto; sensibilidade aritmética abaixo |
| Código e saída | `insider_clusters_data_real.py`; números são a saída dele, em `insider_clusters_data_real_resultado.csv` e `insider_clusters_data_real_eventos.csv` |

## Um cuidado com a base, antes dos números

O zip anual da VLMO traz dois arquivos: o consolidado (movimentações, com o
dia exato de cada operação) e o cabeçalho (com `Data_Entrega`). O cabeçalho
**nem sempre guarda todas as apresentações**: em geral traz só a última
versão de cada companhia e mês, e a `Data_Entrega` de uma reapresentação
pode ser meses ou anos depois da primeira entrega, quando o mercado já
sabia. Usar essa data como "entrega real" desloca a entrada para muito
depois do evento e fabrica retorno sem relação com o sinal. A primeira
versão deste script fez isso e produziu um ganho aparente (1,11% em 21
pregões contra 0,59% do dia 10); era artefato, e fica registrado aqui para
não se repetir.

A data real só é conhecida quando o cabeçalho traz a apresentação original
(AP / Versão 1). Isso ocorre em 404 dos 512 clusters e em 1.502 das 1.677
compras isoladas; essa é a amostra principal. Nos demais, a primeira
entrega não consta da base aberta e o dia 10 assumido continua sendo a
aproximação disponível. Ressalva menor: o conteúdo do evento segue a
definição original (união de todas as versões); 146 clusters tiveram
reapresentação e 20 eventos mudariam de status usando só a primeira versão.

Na amostra com data conhecida, a entrega real é em média 1,0 dia antes do
dia 10 assumido (mediana 1 dia antes; 50,1% antes, 42,5% no dia 10, 7,4%
depois). O atraso típico em relação à compra continua sendo o do regime
mensal: o formulário do mês M chega no início de M+1.

## Resultado pós-divulgação: data real ≈ dia 10

Excesso médio bruto contra o BOVA11, clusters com data real conhecida:

| Horizonte | Dia 10 assumido | Entrega real | Diferença pareada | n |
|---|---|---|---|---|
| 21 pregões | 0,93% | 0,90% | −0,03 p.p. | 351 |
| 63 pregões | 0,80% | 0,72% | −0,08 p.p. | 347 |
| 126 pregões | 0,27% | 0,24% | 0,00 p.p. | 329 |

Mediana em 21 pregões na entrega real: 0,78%; positivos: 53,0%; t ingênuo
1,61 (eventos se sobrepõem, o t superestima a precisão). Entrar só no
pregão seguinte à entrega, por a entrega poder ser após o fechamento, dá
0,87% em 21 pregões: também nada muda.

Conferência: na amostra cheia, o dia 10 assumido reproduz exatamente o
teste original, 0,59% / 1,17% / 0,39% em 21/63/126 pregões (n=459/455/437).
A subamostra com data conhecida tem números um pouco diferentes no dia 10
(0,93% / 0,80% / 0,27%) porque exclui os eventos reapresentados; a
comparação válida entre datas é dentro da mesma subamostra, e nela a
diferença é de centésimos.

Compra isolada, mesma subamostra, entrega real: 0,02% em 21 pregões,
−0,52% em 63, −1,22% em 126. Continua não prevendo nada.

Sensibilidade a custos, aritmética sobre o bruto de 21 pregões do cluster:
custo total de 0,20% por evento reduziria 0,90% para cerca de 0,70%; 0,50%
para cerca de 0,40%, antes de imposto. Não é estratégia: é estudo de
evento, sem caixa e sem regra de carteira.

## Pré-divulgação: o teste da hipótese de vantagem informacional

Se administradores comprassem à frente de notícia material boa ainda não
pública, o desenho esperado seria o preço subindo entre a compra e a
divulgação, movimento que o mercado não poderia precificar a partir do
formulário. O observado é o contrário:

| Janela pré-divulgação | Cluster | Compra isolada |
|---|---|---|
| 63 pregões antes da entrega | −3,63% (n=348) | −1,62% (n=1.274) |
| 21 pregões antes da entrega | −0,99% (n=360) | −0,58% (n=1.310) |
| Da 1ª compra até a entrega | −0,25% (n=361) | +0,37% (n=1.310) |

Em média, o cluster compra depois de a ação já ter ficado para trás em
relação ao BOVA11, e entre a primeira compra e a entrega o excesso é
ligeiramente negativo. O excesso positivo aparece só depois que o
formulário é público, e é modesto e decai com o horizonte. Esse desenho é
mais compatível com compra contrária ao preço (comprar a queda por conhecer
os fundamentos da própria companhia) seguida de recuperação parcial, do
que com antecipação de fato relevante.

## Seria exagero chamar de informação privilegiada?

Sim, por três razões.

1. **O termo tem conteúdo jurídico específico.** Informação privilegiada,
   no sentido do ilícito, é informação material ainda não divulgada usada
   para negociar. Provar isso exige um fato relevante concreto, ciência
   dele e negociação por causa dele. Um excesso médio agregado não observa
   nenhum dos três, e as compras aqui são as declaradas no formulário do
   art. 11, ou seja, o canal regular de transparência, não negociação
   escondida.
2. **O sinal temporal aponta contra.** A janela em que a vantagem
   apareceria, entre a compra e a divulgação, tem excesso médio negativo
   para clusters. Quem tivesse a notícia boa na mão e comprasse antes dela
   tenderia a ver o preço subir nesse intervalo; em média, não sobe.
3. **Há explicação inocente suficiente.** Administrador conhece a própria
   companhia melhor que o mercado em sentido amplo e tende a comprar
   quando julga o preço baixo em relação aos fundamentos. Isso é vantagem
   informacional genérica e lícita, a mesma que a literatura americana
   encontra concentrada em operações oportunistas e em cluster, e não se
   confunde com uso de fato relevante não divulgado.

O que o teste sustenta dizer: cluster de compras é um sinal fraco de
recuperação posterior à divulgação (cerca de 0,9% bruto em 21 pregões,
decai depois, some em horizontes longos), útil no máximo como desempate,
como já estava na rotina semanal. A data real de entrega não melhora nem
piora esse sinal de forma relevante, porque ela fica, em média, a um dia
do dia 10 assumido. E nada neste agregado autoriza falar em informação
privilegiada; no máximo, em administradores comprando a própria queda.

## Limites

- Data real conhecida só na subamostra com apresentação original no
  cabeçalho (404 de 512 clusters); nos demais, a primeira entrega não
  consta da base aberta.
- Conteúdo do evento pela união das versões, como no teste original; 20
  eventos mudariam de status só com a primeira versão.
- Cluster por tipo de cargo, não por pessoa; compra de vinculado entra no
  mesmo tipo de cargo.
- Preços yfinance, não fonte oficial B3; janela de preços congelada na do
  teste original para comparabilidade.
- Eventos sobrepostos no tempo e entre empresas: médias e t são ordem de
  grandeza, não inferência fina.
