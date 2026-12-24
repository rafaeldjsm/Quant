# Teste nulo ajustado pela seleção, dados corrigidos (24/12/2026)

Critério, recorte e benchmarks, declarados antes dos números:
critério de seleção no nulo é o maior CAGR geométrico no recorte
completo (maior excesso contra benchmark fixo ordena igual);
recorte de cortes de abril de 2020 a 2025, top 10 anual do GB
base sobre o painel corrigido na auditoria preço x ações de
21/12/2026, vaga de 10% por papel, caixa a 10%/ano, custo de
10 bps por mudança de exposição, hiperparâmetros da logística
fixos, sete técnicas candidatas, dose anual de cada técnica
normalizada para a exposição anual da logística na seleção
corrigida (média de 41,94%), 1.000 repetições, seed 42,
deslocamento circular da exposição por papel-ano. Benchmarks:
BOVA11 e buy & hold equiponderado do próprio top 10 corrigido,
mesma régua, recorte completo e sem 2020. Retornos só em CAGR
geométrico. Pesquisa sem dinheiro real, paper não alterado.
Script: `teste_nulo_selecao_corrigido.py`; resultados em
`teste_nulo_selecao_corrigido_resultado.csv`, distribuição em
`teste_nulo_selecao_corrigido_distribuicao.csv`, candidatas
reais em `teste_nulo_selecao_corrigido_tecnicas_reais.csv`.

## Veredito

O timing continua não estabelecido, e agora com margem maior.
A logística real fez CAGR de 19,75% no recorte completo, e
nenhuma das 1.000 repetições nulas com seleção da melhor
técnica ficou abaixo dela: mediana nula de 28,35%, percentil
5 de 23,90%, p ajustado de 1,000. No Sharpe sobre caixa, 0,644
real contra mediana nula de 1,148, p de 1,000. No drawdown,
-17,94% real contra mediana nula de -13,12%, p de 0,848.
Sem 2020, a logística fez 12,44% contra mediana nula de
17,01% da vencedora escolhida no recorte completo, p de 0,926.

Excesso e alfa da logística real: completo, +3,01 p.p. contra
BOVA11 (16,73%) e -3,82 p.p. contra o buy & hold do top 10
corrigido (23,57%); alfa de Jensen de +5,61%/ano contra BOVA11
e +2,79%/ano contra o buy & hold. Sem 2020, +1,63 p.p. contra
BOVA11 (10,82%) e +5,19 p.p. contra o buy & hold (7,25%);
alfa de +1,97%/ano e +2,58%/ano, respectivamente.

Vencedoras nas repetições nulas: tendência por médias 656,
cruzamento de EMAs 152, meta-labeling 120, combinada de
Kaufman 65, aceleração 3, logística 2, reversão 2. O mecanismo
é o mesmo já registrado: blocos longos e dose anual concentrada
nos anos bons fazem a melhor técnica nula parecer excelente.

## O que mudou em relação à lista antiga

Os números sobre a lista antiga estão supersededos pela
auditoria de 21/12 e não são resultado válido; servem só de
comparação de veredito. Lá, o p ajustado no CAGR era 0,852,
com a logística real no percentil 14,8 da distribuição nula.
Na seleção corrigida, o percentil cai para 0,0 e o p vai a
1,000: a correção do painel enfraqueceu ainda mais qualquer
leitura de timing, porque o CAGR real caiu mais que a mediana
nula, que ficou praticamente igual. A conclusão não muda de
sinal, ganha força: escolher a técnica vencedora depois do
fato explica o resultado inteiro, com folga.

Ressalva de reprodução: preços e volumes vêm do yfinance, que
revisa séries ajustadas; execuções em dias diferentes podem
mover a segunda casa do CAGR real sem mudar o veredito.
