# Mitos de sazonalidade testados na B3

"Compra varejo antes do Natal", "sell in May and go away", "efeito
janeiro": cada mito testado com a mesma régua e as ressalvas na mesa.

- `rascunho_post_mitos_sazonais.md` — texto do post com método,
  resultados e ressalvas honestas.
- `sazonalidades.py` — sell in May, efeito janeiro, Santa rally,
  turn of month, dia da semana e mês do ano no BOVA11, 2009–2026.
- `varejo_festivo.py` — cesta de varejo nos meses festivos contra o
  BOVA11, 2015–2026.
- `resultados_2026-12-20.csv` — números da rodada, incluindo as
  linhas de varejo e sazonalidade.
- `curvas_sazonais.py` e `mitos_sazonalidade.ipynb` — curva de cada
  estratégia e do BOVA11 na mesma origem, base 100, líquido de
  custos de 10 bps por entrada e por saída; gráficos em
  `curvas_sazonalidades_bova11.png` e `curvas_varejo_festivo.png`,
  números em `curvas_sazonais_resultado.csv`.

Resumo: Natal não paga prêmio a quem compra na época; o excesso de
maio no varejo vem em boa parte de o índice ir mal em maio; o
turn of month é o que melhor sobrevive, já líquido de custos, com a
ressalva da janela em dias corridos; sair toda segunda, que parecia
bom sem custo, rende 1,4% ao ano líquido. Caixa a 10%/ano fora do
mercado. Pesquisa sem dinheiro real, sem recomendação de investimento.
