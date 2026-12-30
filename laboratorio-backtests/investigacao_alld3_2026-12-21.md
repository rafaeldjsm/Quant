# Investigação ALLD3 — desconto extremo — 21/12/2026

## Causa principal: erro de conversão na exibição, não dado da ALLD3

O desconto gravado em `selecao_2026_corrigido.csv` já era percentual de
equity: `equity estimado / valor de mercado - 1` (ver
`reexecutar_cadeia_corrigida.py`, função `selecao_2026`). Na montagem do
painel ele foi tratado como diferença de logs e convertido com
`exp(desconto) - 1`, exponencial aplicada duas vezes:

- ALLD3 evoluído: 7,3295 gravado → exp(7,3295)-1 = 1.523,68 (152.368%).
  Correto em equity: 733,0%. Correto em EV, pela fórmula pedida por
  Rafael, (EV estimado - EV real)/EV real: 689,5%.
- HAPV3 evoluído: 2,6581 → 1.326,9% exibido; equity 265,8%; EV 145,0%.
- RIAA3 evoluído: 2,6426 → 1.304,9% exibido; equity 264,3%; EV 256,8%.

Mediana exibida -0,7% também era da escala errada; mediana do desconto
de EV evoluído: -0,5%; do desconto de equity: -0,7%.

## Decomposição (modelo evoluído)

| Ticker | VM (R$ bi) | Dív. líq. (R$ bi) | EV real (R$ bi) | EV estimado (R$ bi) | Desc. EV | Desc. equity | Preço implícito |
|---|---:|---:|---:|---:|---:|---:|---:|
| ALLD3 | 0,644 | 0,041 | 0,684 | 5,402 | 689,5% | 733,0% | R$ 56,47 vs R$ 6,78 |
| HAPV3 | 6,005 | 5,005 | 11,010 | 26,973 | 145,0% | 265,8% | R$ 46,27 vs R$ 12,65 |
| RIAA3 | 5,261 | 0,152 | 5,413 | 19,315 | 256,8% | 264,3% | R$ 38,32 vs R$ 10,52 |

Base: ALLD3 EV estimado R$ 5,660 bi, desconto EV 727,2%.

## Dados conferidos, sem erro de escala

Preço x ações sem correção na auditoria (fator 1,0 nos três no corte
2026). Lucro/ações confere com LPA: ALLD3 3,50 vs 3,51; RIAA3 2,95 vs
2,96; HAPV3 -0,30 vs -0,28. EV real positivo e pequeno na ALLD3 porque
o mercado paga pouco: EV/receita 0,12x contra mediana 1,28x do corte e
1,51x do treino; EV/EBIT 1,36x contra mediana 9,9x; P/L 1,93; P/VP
0,41; earnings yield 73,6%. Não é EV negativo nem denominador quebrado.

## Variáveis contra o treino (403 linhas, 2016-2025)

Nenhuma variável da ALLD3 fora da faixa do treino. Receita no percentil
50, patrimônio no 30, ativo circulante no 33, imobilizado no 3
(distribuidora leve em ativos, R$ 69 mi), ROE 21,4% (p76), ROC 63,2%
(p86), dívida líquida/EBIT 0,08 (p18), DY 41,6% (maior do corte;
provento alto, compatível com payout sobre lucro de R$ 333 mi, mas é
variável do modelo evoluído e merece a ressalva de extraordinário).
ALLD3 e HAPV3 não têm nenhuma linha no treino: são entrantes do corte
2026, o modelo nunca viu as empresas. RIAA3 tem 7 cortes no treino.

Fragilidade de desenho: o setor da ALLD3 no modelo é "Technology
Services" (só 5 linhas de treino, EV/receita mediano 2,97x), embora a
atividade CVM seja Comércio (Atacado e Varejo). Receita de distribuidora
é em grande parte repasse; o modelo lê tamanho (receita R$ 5,5 bi,
patrimônio R$ 1,55 bi) e precifica como empresa típica desse porte e
setor, enquanto o mercado paga múltiplo de distribuidora de margem
baixa. HAPV3: patrimônio R$ 48,3 bi (p95, muito goodwill), P/VP 0,12,
EV/receita 0,35x contra 1,77x mediano de Health Services no treino.
RIAA3: barata nos múltiplos clássicos (EV/EBIT 2,28x, ROE 27,6% p84),
extrapolação menor e mais defensável.

## Conclusão e correção

Erro corrigível de exibição, corrigido localmente no painel (CSV, JSON
e página, sem publicar): desconto percentual de EV pela fórmula de
Rafael, ranks recalculados por essa régua. Atenção: desconto de EV e
desconto de equity ordenam diferente quando há alavancagem (Spearman
0,978). Top 10 por EV evoluído: ALLD3, RIAA3, CASH3, LJQQ3, HAPV3,
AUAU3, POSI3, CSED3, TASA4, MGLU3 — saem JALL3 e BRAV3, entram AUAU3 e
MGLU3 em relação à seleção do paper, que usa desconto de equity, a
régua do backtest histórico. Trocar a régua do ranking exige reexecutar
o backtest nessa régua antes de mexer no paper; não foi feito.

Mesmo corrigido, 689,5% não é estimativa literal: é resíduo de modelo
em empresa fora do treino e com setor mal classificado. Exibição
honesta: manter o percentual com nota de extrapolação e, se quiser
suavizar a leitura, sinalizar valores acima de 300% como "acima de
300% (extrapolação)" sem alterar ranking nem dado no CSV.
