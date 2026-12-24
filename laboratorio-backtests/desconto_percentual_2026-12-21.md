# Desconto percentual no painel e no ranking — 21/12/2026

Decisão registrada: o treino continua em log(EV), com
`log(EV estimado) = f(variáveis)`, pois o log comprime a cauda das empresas
grandes e estabiliza o erro. A exibição e a leitura do ranking passam a usar

**Desconto % = (EV estimado − EV real) / EV real**

que é `exp(log EV estimado − log EV real) − 1`. Como `exp(x) − 1` é
estritamente crescente, a ordenação é a mesma da diferença de logs: conferido
numericamente nas 70 empresas do corte de 2026, para o GB base e para o GB
evoluído, rankings idênticos posição a posição, inclusive contra os ranks
gravados. Nenhuma seleção muda; muda só a escala de leitura, de pontos de log
para percentual, que é a linguagem do avaliador e do investidor.

Aplicado ao painel fundamentalista do site e à cópia do repositório Quant:
colunas `desconto_pct_gb_base` e `desconto_pct_gb_evoluido` (fração;
0,40 = 40%) no CSV/JSON, colunas "Desconto % evol." e "Desconto % base" na
página, legenda e rodapé com a fórmula, README atualizado.

Ressalva que o percentual expõe e o log escondia: o topo tem valores
extremos, ALLD3 com desconto evoluído de cerca de 152.368%, HAPV3 e RIAA3
acima de 1.300%, contra mediana de −0,7% e mínimo de −65,0%. São
extrapolações do modelo fora da faixa de treino, úteis para ordenar, não
estimativas literais de valor. Vale investigar a ALLD3 antes de qualquer
leitura pública desses números.

Correção posterior, mesma data: a ressalva acima nasceu de erro de
conversão. O desconto gravado já era percentual de equity; aplicar
exp() de novo gerou os 152.368%. Desconto de EV correto da ALLD3:
689,5%. Investigação completa em investigacao_alld3_2026-12-21.md.
