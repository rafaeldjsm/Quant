# SSRN 3453295 — 151 Trading Strategies (Kakushadze & Serur, 2018)

Cobertura: PDF de 361 páginas, extração integral de texto (~131.747 palavras); é catálogo descritivo/pedagógico de 151 estratégias, 550+ fórmulas, ~2.000 referências, sem backtest próprio comparável das estratégias (código ilustrativo de backtest out-of-sample). Logo não há resultado a auditar; viés/custo/sobrevivência ficam por conta de quem testa. Maioria já coberta no laboratório (momentum, valor, pares/cointegração hipótese, médias, suporte/resistência, opções fora do escopo sem dinheiro real).

Testadas na nossa régua (top10 equiponderado, 25 bps/giro, CAGR geométrico, excesso vs BOVA11 completo/sem 1ª perna):
- Baixa volatilidade 12m: abril -1,37/+0,62; longa +1,06/+0,62; trimestral -3,54/-2,91; janeiro +3,86/+5,13; média 12 meses +2,12/+2,83. Beta ~0,5-0,6, vol ~13-17%: defensiva, excesso modesto.
- Momentum residual 12-1 vs BOVA11: longa +3,56/+2,89 mas abril -2,80/-4,15, janeiro -1,73/-0,35, média 12m -4,42/-8,08. Não sobrevive calendário.
- Reversão 1 mês: desastrosa, média 12m -10,76/-15,38, trimestral -25,50. Comprar quem caiu no mês = armadilha no nosso universo.
- Combo descasamento + baixa vol (soma de ranks, alpha combo §3.20): abril +2,70/+3,95; longa +3,33/+2,24; trimestral +12,22/+13,35 (quase descasamento +13,75/+12,84 com vol 24% vs 31% e drawdown -6,0% vs -24,7%); janeiro +4,65/+6,24; média 12m +1,79/+1,61. Troca excesso por risco menor; não desloca descasamento puro em excesso.

Conclusão: nenhuma ideia nova desloca descasamento/consenso. Aproveitável: baixa vol como ingrediente defensivo de combo (candidata registrada, sem adoção) e o catálogo como índice de hipóteses. Nada adotado, paper/pré-registros intactos.
