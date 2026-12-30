# Timing ou seleção? O teste nulo que cobra a escolha da técnica vencedora

> **Atualização de 28/12/2026 (sem apagar o histórico abaixo):** os
> números de manchete deste artigo (CAGR real de 25,67% e p ajustado
> de 0,852) foram supersededos pela auditoria preço × ações de
> 21/12/2026 e pelo teste refeito em 24/12/2026
> (`teste_nulo_selecao_corrigido_2026-12-24.md`): CAGR real de
> 19,75%, mediana nula com seleção de 28,35% e p ajustado de 1,000
> (sem 2020, p de 0,926). O veredito não muda, ganha força. Detalhe
> e a perna abr-dez/2026 no adendo datado ao fim do artigo. Não
> cite os números antigos como resultado vigente.

*Rafael de Jesus Silva Monteiro — laboratório quantitativo pessoal, dezembro de 2026. Pesquisa sem dinheiro real; não é recomendação de investimento.*

## Resumo

Um filtro de entrada por regressão logística sobre uma carteira fundamentalista de dez ações brasileiras apresentou, num primeiro teste nulo, evidência aparentemente forte de timing: p-valor de 0,022 para o CAGR e 0,047 para o Sharpe sobre caixa. O teste embaralhava as datas de entrada e saída da logística, preservando exposição e estrutura, e perguntava se o alinhamento dela com o mercado superava o acaso dela mesma. Faltava cobrar um preço: a logística havia sido escolhida por ser a melhor entre sete técnicas de filtro comparadas no mesmo laboratório. Refeito o teste com a seleção dentro de cada rodada — girar as datas das sete técnicas, ficar com a melhor de cada rodada e só então registrar o resultado — o p-valor do CAGR sobe para 0,852 e o do Sharpe para 0,874. A mediana do acaso com seleção, CAGR de 28,57% ao ano, fica acima do resultado real de 25,67%. A evidência de timing não sobrevive ao ajuste. O que permanece de pé é a seleção fundamentalista das empresas. Este artigo descreve o método completo, o ponto cego do primeiro teste e as regras práticas para não repetir o erro.

**Palavras-chave:** backtest; teste nulo; seleção de modelo; múltiplas comparações; timing; regressão logística; ações brasileiras.

## 1. Introdução: a pergunta

Todo backtest que termina com uma técnica vencedora carrega uma pergunta incômoda: o resultado veio da técnica ou do processo de escolha? Quando testamos várias alternativas sobre os mesmos dados e ficamos com a melhor, parte do desempenho observado é, por construção, o máximo de várias realizações do acaso. Julgar essa vencedora como se tivesse sido a única tentativa infla qualquer medida de evidência.

Foi exatamente o que aconteceu neste laboratório. Um sistema em duas camadas — seleção fundamentalista anual de dez ações e filtro técnico diário de entrada e saída — produziu números atraentes quando o filtro era uma regressão logística. Um primeiro teste nulo, bem desenhado para a pergunta que fazia, confirmou a impressão: o alinhamento das entradas parecia real. Era fácil aceitar esse resultado, porque ele respondia uma pergunta verdadeira, só que incompleta. Ele media o alinhamento da logística, não o processo inteiro que nos levou até ela.

Este artigo conta os dois testes, a diferença entre eles e o que muda na conclusão. A diferença é uma só, mas decisiva: **quem escolhe a técnica**.

## 2. O sistema testado

O sistema tem duas camadas independentes.

**Seleção fundamentalista.** A cada corte anual de abril, de 2020 a 2025, um modelo de Gradient Boosting estima o logaritmo do valor da firma (log EV) a partir de variáveis contábeis e de mercado point-in-time, com efeito de setor. As dez empresas com maior desconto estimado em relação ao preço formam a carteira do ano, o top 10. São seis carteiras anuais no total.

**Filtro de entrada.** Sobre esses dez nomes, uma técnica técnica decide, dia a dia, quem está dentro e quem está fora. Cada posição ocupa uma vaga de 10% do patrimônio; o restante fica em caixa remunerado a 10% ao ano. Custo de transação de 10 pontos-base por operação. Retornos são sempre compostos, em CAGR, nunca média aritmética.

Sete técnicas foram comparadas como filtro ao longo do laboratório:

1. **Regressão logística** de classificação de entradas, com 15 indicadores técnicos, entra com probabilidade maior ou igual a 0,55 e sai abaixo de 0,45, walk-forward expansível com purga. Hiperparâmetros fixos por decisão prévia, sem otimização em grade ou busca aleatória.
2. **Tendência por médias** móveis.
3. **Reversão à média.**
4. **Combinada** por Efficiency Ratio de Kaufman, alternando tendência e reversão conforme o regime.
5. **Meta-labeling** sobre o sinal primário de regime.
6. **Cruzamento de médias exponenciais (EMAs).**
7. **Aceleração** de preço.

A logística venceu a comparação e virou o filtro do sistema principal, com exposição média de 44,97% do tempo investido. No recorte completo, cortes de abril de 2020 a 2025, o sistema rendeu CAGR de 25,67% ao ano, Sharpe sobre caixa de 0,912 e drawdown máximo de -17,04%.

A pergunta natural é: quanto desse resultado é timing do filtro e quanto é deriva da carteira fundamentalista com exposição parcial?

## 3. O primeiro teste nulo: embaralhar as datas

### 3.1 Desenho

O teste nulo original fixa as regras e sorteia só as entradas, na linha do `random_trade_null` da literatura de auditoria de overfitting. A implementação é um deslocamento circular: para cada papel e cada janela anual, a sequência de dentro e fora da logística é girada no calendário por um deslocamento sorteado. Girar preserva o que define a técnica: a mesma quantidade total de tempo investido, os mesmos blocos de permanência, o mesmo número de entradas e saídas, o mesmo custo de giro. Só muda **quando**.

Um exemplo pequeno. Imagine um papel ao longo de 10 dias, e a logística diz: dentro nos dias 2, 3 e 7; fora nos demais. Ela fica investida 30% do tempo, em blocos de 2 dias e 1 dia. Deslocar tudo em 4 dias produz: dentro nos dias 6, 7 e 1. Continua 30% do tempo, mesmos blocos, outra data. Repetindo o giro mil vezes, com deslocamentos sorteados para cada papel e ano, obtemos mil versões da mesma técnica com datas do acaso.

A pergunta do teste é: o retorno das datas verdadeiras fica no topo da lista das datas giradas? Se a técnica acerta o momento, sim.

### 3.2 Resultado

Com 1.000 repetições e semente 42, exposição média idêntica de 44,97% no real e no nulo:

| Métrica | Real | Nulo: mediana | Nulo p5–p95 | p-valor |
|---|---:|---:|---:|---:|
| CAGR | 25,83% | 18,94% | 13,72–24,49% | **0,022** |
| Sharpe sobre caixa | 0,920 | 0,602 | 0,30–0,91 | **0,047** |
| Drawdown | -17,02% | -19,62% | -26,80 a -14,82% | 0,220 |

Só 22 das mil versões giradas batiam o CAGR real. A leitura registrada na época foi de evidência moderada de timing, com a ressalva de que boa parte do resultado ainda era deriva e seleção fundamentalista, e de que o drawdown não era excepcional contra o acaso.

Era uma leitura defensável. E estava incompleta.

## 4. O ponto cego: o vencedor foi escolhido depois

A logística não chegou ao teste como hipótese única registrada antes. Ela chegou como vencedora de uma comparação entre sete técnicas sobre os mesmos dados. O teste nulo original tratava essa escolha como gratuita.

A analogia é a das sete chaves. Perguntar "esta chave abre melhor que chaves giradas ao acaso" é uma pergunta. Perguntar "esta chave, escolhida entre sete porque abriu, abre melhor que a melhor de sete chaves giradas ao acaso" é outra, bem mais exigente. O primeiro teste respondia à primeira pergunta. A situação real era a segunda.

### Quando ficar atento

A regra prática é simples: **sempre que o vencedor foi escolhido depois de olhar os resultados, a evidência precisa cobrar a escolha.** As situações típicas:

- **Várias técnicas testadas, fica a melhor.** Foi o nosso caso.
- **Parâmetros ajustados até funcionar.** Limiar, janela de média, período: cada ajuste é uma técnica disfarçada entrando na disputa.
- **Recorte escolhido depois.** Com ou sem um ano específico, este universo ou aquele, o período que favorece. Recorte a posteriori também é seleção.
- **Parar quando dá certo.** Testar até aparecer um resultado bonito e parar ali. O acaso recompensa quem continua tentando.

O antídoto tem três formas: a escolha é feita e registrada antes, e o teste é único; ou a escolha entra dentro do teste, como na seção seguinte; ou o resultado vai para dados que ninguém viu.

Quem avalia imóveis por regressão já conhece esse cuidado intuitivamente: um modelo escolhido pelo maior R² entre dezenas de combinações de transformações não pode ser julgado como se tivesse sido o único tentado.

## 5. O teste ajustado: a seleção dentro da rodada

### 5.1 Desenho

O teste refeito mantém tudo do original e acrescenta a etapa que faltava. Em cada uma das 1.000 rodadas:

1. Tomam-se as sete técnicas sobre o mesmo top 10, cada uma com sua sequência real de dentro e fora por papel.
2. Gira-se a sequência de cada uma, deslocamento circular sorteado por papel e ano, preservando tempo investido, blocos e número de entradas. Não se sorteiam dias soltos: destruir a estrutura apagaria justamente o que diferencia as técnicas, bloco longo contra giro alto.
3. Cada candidata é escalada por ano para a mesma exposição anual da logística, média total de 44,97%. É normalização estatística de mesma régua, não carteira operável: nenhuma técnica vence só por estar mais tempo investida nos anos bons.
4. Calcula-se o retorno das sete versões giradas e guarda-se **só o da melhor**, pelo maior CAGR, que é o critério de maior excesso adotado no laboratório.

O resultado é uma distribuição de mil retornos de "melhor técnica do acaso". O p-valor ajustado é a fração dessas rodadas que bate o resultado real da logística.

Uma auditoria de desenho merece registro: sem normalizar a dose anual, as técnicas de tendência venciam quase sempre, com CAGR nulo mediano de 32,8%, porque a exposição delas se concentra naturalmente nos anos bons e o giro dentro do ano preserva essa dose. A normalização corrige a régua. Mesmo sem ela, a conclusão é a mesma, com p-valor ainda maior, de 0,985.

### 5.2 Resultado

| Métrica | Real (logística) | Nulo com seleção: mediana | Nulo p5–p95 | p ajustado | p original |
|---|---:|---:|---:|---:|---:|
| CAGR | 25,67% | 28,57% | 24,10–35,31% | **0,852** | 0,022 |
| Sharpe sobre caixa | 0,912 | 1,100 | 0,840–1,386 | **0,874** | 0,047 |
| Drawdown | -17,04% | -17,12% | -27,24 a -11,25% | 0,495 | 0,220 |

Em 852 das mil rodadas, alguma técnica girada rendeu mais que a logística real. Na rodada típica do acaso com seleção, o CAGR de 28,57% já supera os 25,67% reais. Não é que a logística seja ruim; é que o resultado dela cabe folgado dentro do que a sorte, somada à escolha da vencedora, produz sozinha.

As vencedoras das rodadas nulas mostram o mecanismo:

| Técnica vencedora no nulo | Rodadas |
|---|---:|
| Tendência por médias | 503 |
| Cruzamento de EMAs | 177 |
| Meta-labeling | 175 |
| Combinada Kaufman | 110 |
| Aceleração | 19 |
| Logística | 12 |
| Reversão à média | 4 |

Técnicas de blocos longos e baixo giro pagam muito menos custo de transação que a logística, que entra e sai com frequência. Com a dose anual preservada nos anos bons, o acaso entre sete candidatas produz, na maioria das repetições, CAGR maior que o real. A própria logística quase nunca vence o acaso dela mesma quando a disputa é entre sete.

## 6. Leitura por maior excesso

O critério padrão do laboratório para comparar sistemas é o maior excesso, com benchmark e recorte declarados. Para o sistema com logística:

| Recorte | CAGR | Excesso vs. BOVA11 | Excesso vs. buy & hold do top 10 |
|---|---:|---:|---:|
| Completo, cortes 2020–2025 | 25,67% | +8,93 p.p. (BOVA11: 16,73%) | -3,30 p.p. (B&H: 28,97%) |
| Sem a carteira de 2020 | 15,54% | +4,72 p.p. (BOVA11: 10,82%) | +4,18 p.p. (B&H: 11,36%) |

Duas leituras se impõem. Contra o índice, o sistema ganha nos dois recortes, mas esse ganho é em grande parte da seleção fundamentalista, que é a camada que escolhe os papéis. Contra a própria carteira sem filtro, o buy & hold do top 10, o filtro fica atrás no recorte completo e à frente sem 2020. Depender do recorte é exatamente o sinal de que não há fato estabelecido sobre o filtro.

Também não se pode concluir o inverso, que qualquer um dos sete métodos seja melhor que nenhum. O teste ajustado não comparou método contra nenhum método; comparou a vencedora real contra vencedoras do acaso. A comparação método contra nenhum é a do excesso acima, e ela é inconclusiva.

O que sobrevive ao ajuste é a seleção fundamentalista das empresas. O que não sobrevive é a evidência de que o momento de entrada, escolhido pela logística, acrescente algo além de exposição parcial com custo de giro.

## 7. Limitações

- **Seis carteiras anuais.** É a limitação central. Com tão poucas janelas independentes, distinguir timing real de seleção entre técnicas está além do poder estatístico dos dados. O teste não prova que a logística seja inútil; prova que esta amostra não decide a questão.
- **Fonte de preços não oficial.** Os preços vêm do yfinance, que usa os ajustes do Yahoo para splits, grupamentos e proventos. Não é fonte oficial da B3. Uma auditoria de saltos sobre 70 empresas mais o BOVA11, de 2015 a dezembro de 2026, encontrou 102 retornos ajustados extremos, a maioria fatos reais de mercado, mas também erros de emenda de série: o caso mais recente, RAIZ55 em novembro de 2026, com saltos artificiais de +3.511% e +118% pela troca de ticker e fator de cotação de 100, contaminou as variáveis do sinal corrente e exigiu correção local documentada. Auditar a base faz parte do método, não é etapa opcional.
- **Custos e impostos.** Custo de 10 pontos-base por operação e caixa a 10% ao ano são hipóteses declaradas; imposto de renda sobre ganhos não está no cálculo dos backtests. Técnicas de giro alto, como a logística, são as mais sensíveis a essas hipóteses.
- **Sobrevivência residual.** O universo fundamentalista point-in-time reduz, mas não elimina, o viés de sobrevivência; empresas que saíram da bolsa podem estar sub-representadas.
- **Conjunto de candidatas.** A correção depende de quais técnicas contam como candidatas. Aqui foram as sete efetivamente comparadas no laboratório, confirmadas antes de rodar. Um conjunto maior tornaria o ajuste ainda mais severo; um conjunto menor, mais brando. Declarar o conjunto é parte do resultado.

## 8. Conclusão e desenho futuro

O primeiro teste era fácil de aceitar porque respondia uma pergunta verdadeira e incompleta. Cobrando o preço de ter escolhido a técnica vencedora entre sete, a evidência de timing desaparece: p-valor de 0,022 para 0,852 no CAGR. A conclusão honesta é que, com seis carteiras anuais, o ganho atribuído ao filtro é mais compatível com aleatoriedade e seleção do que com um fato estabelecido.

Isso não encerra a questão, muda o desenho para respondê-la. Há três caminhos, e o laboratório segue o terceiro:

1. **Escolha registrada antes.** Definir técnica, parâmetros e recorte antes de olhar o resultado, e testar uma única vez.
2. **Seleção dentro do teste.** O que este artigo fez: a escolha da vencedora entra em cada rodada nula.
3. **Dados nunca vistos.** Levar o sistema, congelado, para um período que ninguém usou na escolha. É o papel do paper trading iniciado em dezembro de 2026, com carteira fictícia e regra fixa. Para isolar o efeito do filtro, o desenho correto inclui um braço controle, os mesmos dez nomes sem filtro, nos mesmos preços de entrada: um grupo placebo. A diferença entre o braço com filtro e o controle é só o filtro, e é ela que, fora da amostra e sem seleção, pode um dia transformar a dúvida em evidência, em qualquer direção.

A lição geral extrapola o laboratório: toda vez que um resultado bonito emerge de uma disputa entre alternativas sobre os mesmos dados, a pergunta certa não é "a vencedora é boa", e sim "a vencedora é melhor que a melhor do acaso". Quem não faz a segunda pergunta está, sem perceber, comemorando o máximo de sete sorteios.

## Arquivos e reprodutibilidade

Scripts e resultados no laboratório quantitativo pessoal:

- `teste_nulo_entradas.py`, `teste_nulo_entradas_resultado.csv`, `teste_nulo_entradas_distribuicao.csv`: teste original.
- `teste_nulo_selecao_tecnicas.py`, `teste_nulo_selecao_resultado.csv`, `teste_nulo_selecao_distribuicao.csv`, `teste_nulo_selecao_tecnicas_reais.csv`: teste ajustado pela seleção, com as sete técnicas reais na mesma régua.
- `placar_consolidado_2026-12-18.md`: placar consolidado com critério, recorte e benchmark de cada comparação, e as seções datadas dos dois testes.
- `auditoria_saltos_yfinance_2026-12-21.md` e `correcao_raiz55_2026-12-21.md`: auditoria da base de preços e correção da emenda RAIZ55.

Pesquisa sem dinheiro real. Nenhum resultado deste artigo é recomendação de investimento.

---

## Adendo de 28/12/2026: números corrigidos e perna abr-dez/2026

Critério, recorte e benchmarks declarados antes dos números:
critério de maior excesso (maior CAGR geométrico contra benchmark
fixo ordena igual); recorte do teste nulo de cortes de abril de
2020 a 2025, top 10 anual do GB base sobre o painel corrigido na
auditoria preço × ações de 21/12/2026, vaga de 10% por papel,
caixa a 10%/ano, custo de 10 bps, sete técnicas candidatas, dose
anual normalizada para a exposição da logística corrigida
(41,94%), 1.000 repetições, seed 42. Benchmarks: BOVA11 e buy &
hold equiponderado do próprio top 10 corrigido, recorte completo
e sem 2020. Fonte: `teste_nulo_selecao_corrigido_2026-12-24.md` e
`teste_nulo_selecao_corrigido_resultado.csv`
(`teste_nulo_selecao_corrigido.py`).

| Métrica | Real (logística) | Nulo com seleção: mediana | p ajustado | p no artigo original |
|---|---:|---:|---:|---:|
| CAGR completo | 19,75% | 28,35% | 1,000 | 0,852 |
| CAGR sem 2020 | 12,44% | 17,01% | 0,926 | — |
| Sharpe sobre caixa | 0,644 | 1,148 | 1,000 | 0,874 |
| Drawdown | -17,94% | -13,12% | 0,848 | 0,495 |

Excesso da logística real: completo, +3,01 p.p. contra o BOVA11
(16,73%) e -3,82 p.p. contra o buy & hold do top 10 corrigido
(23,57%); sem 2020, +1,63 p.p. contra o BOVA11 (10,82%) e
+5,19 p.p. contra o buy & hold (7,25%). Nenhuma das 1.000
repetições nulas ficou abaixo do CAGR real: a correção do painel
derrubou o resultado real mais que a mediana nula, que ficou
praticamente igual. A conclusão do artigo permanece e fica mais
forte: o timing do filtro continua não estabelecido.

Perna nova, fora do teste nulo: a carteira do corte abr/2026 do
GB log(EV), sem filtro técnico, equiponderada, custo inicial de
25 bps e proventos reinvestidos, rendeu -20,19% de 15/04/2026 a
23/12/2026, contra -15,26% do BOVA11 na mesma régua da análise
(excesso de -4,93 p.p.) e -18,98% do universo 2026 equiponderado
(`analise_atualizada_2026_carteira2026.csv`, escores em
`escores_2026_selecoes.csv`). É realização parcial de 0,69 ano da
camada de seleção, sem filtro e sem nova rodada do teste nulo;
não é evidência nova sobre timing nem seleção de método. O teste
nulo não foi refeito com a perna de 2026 porque ela ainda não
completou um ano de corte e entraria como janela parcial fora do
desenho declarado.

Pesquisa sem dinheiro real. Nenhum resultado deste adendo é
recomendação de investimento.
