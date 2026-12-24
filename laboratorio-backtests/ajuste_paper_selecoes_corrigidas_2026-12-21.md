# Ajuste do paper e das carteiras para seleções corrigidas — 21/12/2026

Decisão registrada em 21/12/2026 às 17:34, após a auditoria preço x
ações do painel de treino
(`auditoria_painel_preco_acoes_2026-12-21.md`) e a folha de decisão
(`~/workspace/proactivity/decisao_paper_selecao_corrigida_2026-12-21.md`).
Pesquisa sem dinheiro real.

## Paper trading (local)

- Antes (estreia de 21/12/2026, seleção corrigida por auditoria):
  ALLD3, RAIZ55, LJQQ3, HAPV3, JALL3, POSI3, JSLG3, RIAA3, BRAV3,
  HBOR3.
- Depois (top 10 corrigido do mesmo seletor GB+DY+div/patrimônio):
  **ALLD3, HAPV3, RIAA3, POSI3, CASH3, JALL3, TASA4, LJQQ3,
  BRAV3, CSED3**. Saem RAIZ55, JSLG3 e HBOR3; entram CASH3, TASA4
  e CSED3.
- `paper_trading.py` atualizado (TOP10 e docstring com o histórico
  da estreia preservado); evento de provento da JSLG3 retirado da
  tabela do paper. Estado local ainda não existia, então a rotina
  das 19h20 de 21/12/2026 monta a carteira já na seleção
  corrigida, sem RAIZ55, JSLG3 nem HBOR3.
- Sinais intradiários de 21/12/2026 (~16h15; rotina recalcula com
  o fechamento): dentro ALLD3 (0,602), LJQQ3 (0,731), JALL3
  (0,608), BRAV3 (0,572), RIAA3 (0,520), POSI3 (0,470), HAPV3
  (0,461) e CSED3 (0,452); fora CASH3 (0,470) e TASA4 (0,430).
  Pelos sinais de agora, a rotina monta 8 posições e 20% em caixa.

## Carteiras ADVFN (pendente de execução no navegador)

- **Paper_Trade** (espelho do paper): deve passar a espelhar a
  seleção corrigida acima, vendendo RAIZ55 e HBOR3 e comprando
  CSED3 na vaga de 10% quando a rotina reportar; CASH3 e TASA4
  ficam em caixa enquanto o sinal estiver fora.
- **paper agressiva** (top 5 do GB base): antes RAIZ55, ALLD3,
  POSI3, RIAA3, LJQQ3; depois, top 5 base corrigido **ALLD3,
  RIAA3, HBOR3, CSED3, HAPV3**, exposição total, sem timing,
  revisão no corte de abril/2027.

Execução na ADVFN requer navegador com login salvo e fica
pendente para o agente principal; nada foi alterado na ADVFN por
este ajuste local.
