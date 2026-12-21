# Ajuste preço x ações

Por que valor de mercado histórico calculado com preço ajustado do
yfinance e número de ações da época sai errado, e como corrigir.

- `como_corrigi_preco_acoes.md` — texto explicativo passo a passo,
  com exemplo numérico (CPLE3 2017), fórmula, units, grupamento e
  emenda sem split declarado.
- `relatorio_auditoria.md` — relatório da auditoria completa do
  painel de treino (473 linhas, 133 afetadas, 131 corrigidas com
  fator verificável) e da reexecução da cadeia.
- `auditoria_painel_preco_acoes.py` — código da auditoria e da
  correção, documentado em português.
- `auditoria_painel_preco_acoes.csv` — linha a linha: preço original,
  fator, preço corrigido, valor de mercado antes/depois e confiança.
- `splits_yfinance.csv` — splits declarados usados nos fatores.
- `auditoria_saltos_yfinance.md` — auditoria de saltos extremos de
  preço que antecedeu esta, incluindo a emenda da RAIZ55.

Fora do repositório, de propósito: a base bruta de preços
(`cache_precos.csv`, grande e regenerável via yfinance), o painel
fundamentalista completo corrigido e os scripts da cadeia de modelos,
que ficam no laboratório. Sem dados pessoais e sem credenciais.
