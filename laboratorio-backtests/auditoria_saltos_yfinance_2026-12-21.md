# Auditoria de saltos extremos no yfinance — 21/12/2026

Pedido registrado em 21/12/2026, a partir do erro de ajuste de splits em outra
base (FMP/Ceta): auditar saltos extremos na base do laboratório antes de
confiar nela. Script: `auditoria_saltos_yfinance.py`; eventos em
`auditoria_saltos_yfinance_resultado.csv`; cobertura em
`auditoria_saltos_yfinance_cobertura.csv`.

## Desenho

- Universo: 70 empresas do corte de 2026 (`corte_2026.csv`) + BOVA11.
- Período: 01/01/2015 a 18/12/2026 (último pregão fechado antes da
  estreia do paper).
- Baixados preço bruto, preço ajustado, dividendos e splits declarados
  (`auto_adjust=False, actions=True`).
- Sinalizados: retorno ajustado diário com |retorno| >= 25%; razão de
  preços próxima de fator racional de split/grupamento (2, 3, 4, 5, 10
  e inversos, tolerância de 3%); divergência bruto vs. ajustado >= 10
  p.p. sem dividendo nem split declarado; preço não positivo.
- Nada corrigido silenciosamente: salto extremo pode ser fato real.

## Resultado geral

- 102 retornos ajustados extremos em 42 papéis; nenhum ajuste sem
  evento que o explique e nenhum preço não positivo.
- 27 dos 102 são de um único pregão, 26/10/2026, o circuit breaker
  pós-segundo turno (Ibovespa -13,88%): fato real, não erro de base.
  JSLG3 -50,32% nesse dia cai perto do fator 0,5 por coincidência.
- 23 são de março/2020 (pandemia): fato real.
- Restam 52 extremos espalhados, em geral small caps com notícia
  (HAPV3, HBOR3, POSI3, TASA4, PRIO3 antigos). Nem todo salto é erro.

## Erros de série confirmados ou muito prováveis

1. **RAIZ55, novembro/2026 — o caso que importa agora.** Em
   03/11/2026 a RAIZ4 virou RAIZ55 com fator de cotação de 100 ações
   (preço passa a ser por lote de 100, sem grupamento). A série do
   yfinance emenda três regimes sem ajustar: até 30/10, preço por ação
   (R$ 0,30); de 03 a 06/11, valores em torno de R$ 11, cerca de
   metade da cotação por 100 noticiada no pregão (R$ 24,69 intradia em
   03/11); de 09/11 em diante, cotação por 100 (R$ 24,40). Resultado:
   dois retornos artificiais na série ajustada, +3.511% em 03/11 e
   +118% em 09/11. Qualquer feature de retorno/volatilidade da
   logística sobre essa série está contaminada, inclusive o sinal
   atual do paper. O P&L do paper a partir da entrada não está: compra
   e marcação usam a mesma convenção por 100, desde que ela não mude.
   Os backtests fundamentalistas até abril/2026 também não, porque o
   corte é anterior ao evento.
2. **UGPA3, 28/06/2021: +119,33%** (R$ 8,75 para R$ 19,19), sem split
   declarado. O trecho anterior está cerca de metade do nível negociado
   na época; emenda de série com ajuste duplicado ou faltante.
   Contamina retornos de UGPA3 em janelas que cruzam jun/2021.
3. **DASA3, 07/04/2021: -50,01%**, razão 0,4999, sem split declarado,
   com volume saltando de centenas para centenas de milhares: série
   pré-IPO emendada à pós-IPO sem ajuste. Contamina o trecho anterior
   a abr/2021.
4. **NATU3, 02/07/2025: -72,35%**, após pregões repetidos a R$ 36,86
   com volume zero: troca de papel/reestruturação emendada sem ajuste.

## Leitura

A base ajustada do yfinance não tem o erro sistemático da FMP: splits
declarados estão ajustados e não há divergência bruto/ajustado sem
evento. O risco real é outro e mais traiçoeiro: **emendas de série**
(troca de ticker, fator de cotação, IPO, reestruturação) que nenhum
`auto_adjust` corrige, porque para o fornecedor não houve split. São
raras (4 casos claros em 71 séries × 12 anos), mas uma delas está
dentro do top 10 do paper que estreou hoje.

## Decisão pendente registrado

O que fazer com o sinal da RAIZ55 no paper, cuja feature está
contaminada pelos saltos artificiais de novembro/2026:

- corrigir a série localmente (reconstruir preço por ação: pré-novembro
  como está, 03–06/11 dobrado e dividido por 100, pós-09/11 dividido
  por 100) e recalcular o sinal, registrando a correção; ou
- manter a regra como está, por fidelidade ao desenho, aceitando que
  o sinal da RAIZ55 carrega ruído de base por alguns meses; ou
- congelar a RAIZ55 fora do filtro (posição mantida, sem operar por
  sinal) até a janela de features limpar os saltos.

Nenhuma alteração foi feita no código do paper nem na ADVFN.
