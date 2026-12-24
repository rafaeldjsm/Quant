# Correção da série RAIZ55 no paper — 21/12/2026

Decisão registrada em 21/12/2026, após a auditoria de saltos:
corrigir a série localmente, recalcular o sinal e registrar antes
da rotina das 19h20.

## Emenda e correção

A RAIZ4 virou RAIZ55 em 03/11/2026, com fator de cotação de 100
ações. A série do yfinance emenda três regimes sem ajustar:

- até 30/10/2026: preço por ação (R$ 0,30 no fechamento);
- 03 a 06/11/2026: cerca de metade da cotação por 100
  (R$ 10,8331 a R$ 11,1929);
- de 09/11/2026 em diante: cotação por 100 (R$ 24,40 em 09/11;
  R$ 13,80 em 18/12/2026).

Retornos artificiais resultantes: +3.511% em 03/11/2026 e +118%
em 09/11/2026.

`corrigir_emenda_raiz55` em `paper_trading.py` reconstrói o preço
por ação apenas para as features do sinal: trecho de 03 a
06/11/2026 multiplicado por 2/100; trecho de 09/11/2026 em diante
dividido por 100; trecho anterior intacto. Retornos corrigidos
na emenda: -27,78% em 03/11, +1,73%, -0,98%, +2,56% e +9,00% em
09/11/2026, magnitudes plausíveis para o papel no período.

Preço de execução, marcação, P&L de entrada e preços de estreia
não foram alterados: seguem na convenção original por 100.

As outras emendas detectadas na auditoria (UGPA3 jun/2021, DASA3
abr/2021, NATU3 jul/2025) não estão no top 10 do paper e não
foram corrigidas. Correção genérica automática foi descartada:
sem confirmação de evento, ela pode "corrigir" fato real.

## Sinal recalculado

| Corte | Probabilidade contaminada | Sinal | Probabilidade corrigida | Sinal |
|---|---:|---:|---:|---:|
| Fechamento 18/12/2026 | 1,000 | 1 (dentro) | 0,297 | 0 (fora) |
| 21/12/2026, intradiário | 1,000 | 1 (dentro) | 0,184 | 0 (fora) |

A probabilidade contaminada saturada em 1,000 é a assinatura da
feature quebrada: os saltos artificiais colocam o papel fora de
qualquer distribuição de treino. Com a série corrigida, o sinal
da RAIZ55 é negativo já no fechamento de sexta, 18/12/2026.

## Efeito na rotina das 19h20 de 21/12/2026

O estado local do paper ainda não existia antes da rotina, então
não há venda local a executar: a rotina monta a carteira sem
comprar RAIZ55 nem JSLG3 (também negativa, prob. 0,339
intradiário), comprando os outros oito papéis de sinal positivo
e deixando duas vagas em caixa. O espelho Paper_Trade na ADVFN,
montado com RAIZ55, precisará vender a posição de RAIZ55 quando
a rotina reportar, para seguir fiel ao paper. Nenhuma operação
foi feita fora da rotina e a ADVFN não foi alterada nesta
correção.
