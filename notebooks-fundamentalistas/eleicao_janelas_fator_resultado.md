# Janelas móveis e fator tamanho/liquidez — resultado corrigido (16/12/2026)

Esta versão substitui a anterior. A base foi corrigida na fonte:
parte das quantidades de ações da composição de capital da CVM estava
em milhares, contaminando valor de mercado, EV e EBIT/EV.

Base corrigida: 431 empresa-ano, 118 empresas, cortes de 2019 a 2026,
alvo EBIT/EV residualizado por ano e setor, eleição de 12 métodos, k=5.

## Janelas móveis de 4 anos

| Variável | 2019–22 | 2020–23 | 2021–24 | 2022–25 | 2023–26 |
|---|---:|---:|---:|---:|---:|
| roc | 8 | 11 | 9 | 9 | 8 |
| roe | 11 | 10 | 11 | 11 | 11 |
| mrg_ebit | 6 | 3 | 6 | 7 | 5 |
| mrg_liq | 6 | 3 | 5 | 4 | 4 |
| div_liq_ebit | 11 | 11 | 10 | 10 | 11 |
| cresc_receita | 2 | 4 | 3 | 4 | 3 |
| log_receita | 5 | 8 | 8 | 8 | 7 |
| log_liquidez | 9 | 9 | 10 | 8 | 8 |
| patrimonio_ativo_circ | 2 | 3 | 5 | 4 | 4 |

A leitura anterior de forte deriva desaparece. ROE, dívida
líquida/EBIT, ROC e liquidez estão no top 5 das cinco janelas;
log_receita entra em quatro. A sobreposição do top 5 entre janelas
vizinhas é alta, com Jaccard de 0,67 a 1,00.

## Fator único versus contraste

| Modelo | R² | R² ajustado |
|---|---:|---:|
| Top 5 original | 0,433 | 0,392 |
| Top 5 com fator tamanho/liquidez | 0,324 | 0,277 |
| Top 5 com contraste receita−liquidez | 0,433 | 0,393 |
| Só receita | 0,327 | 0,280 |
| Só liquidez | 0,347 | 0,301 |
| Sem tamanho nem liquidez | 0,322 | 0,276 |

Fundir tamanho e liquidez continua destruindo o sinal. O contraste
preserva todo o R² com uma variável a menos, coeficiente de
+4,03 pontos percentuais por desvio-padrão.

Validação temporal 2019–2022 → 2023–2026: par separado R² 0,131;
fator único 0,011; contraste 0,137; top 5 eleito com fator 0,051;
todas com fator 0,043.

## Conclusão corrigida

1. A eleição do múltiplo é estável depois da correção de escala.
2. ROE, dívida líquida/EBIT, ROC e liquidez são os sinais recorrentes.
3. Não fundir tamanho e liquidez; usar o contraste se parcimônia for desejada.
4. Explicar preço contemporâneo continua diferente de prever retorno;
   o teste de investimento está no backtest de desconto.
