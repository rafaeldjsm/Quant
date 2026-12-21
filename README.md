# Quant — análise quantitativa de investimentos

Estudos quantitativos de Rafael Monteiro sobre métodos de investimento
na B3: auditoria de dados, backtests, teste nulo e sazonalidades.
Pesquisa sem dinheiro real. **Nada aqui é recomendação de
investimento.**

## Três coisas diferentes

- **Análise quantitativa** é a técnica: seleção de modelos, backtest,
  teste nulo, auditoria de dados. É o que mora neste repositório.
- **Laboratório** é onde o código roda no dia a dia: scripts, CSVs de
  cada rodada e placar consolidado.
- **Paper trade** é a simulação sem dinheiro, ao vivo e fora da
  amostra, usada para testar com dados novos o que o backtest sugeriu.

## Conteúdo

- `ajuste-preco-acoes/` — o ajuste preço x ações: por que preço
  retroajustado por splits multiplicado por ações da época subestima o
  valor de mercado histórico, como corrigir, relatório de auditoria,
  código e CSVs linha a linha.
- `mitos-sazonalidade/` — mitos sazonais testados na B3: varejo antes
  do Natal, sell in May, efeito janeiro, Santa rally, turn of month,
  com scripts, resultados e ressalvas.
- `teste-nulo-selecao/` — artigo "Timing ou seleção?": por que a
  evidência de timing de um filtro de entrada não sobrevive quando a
  escolha da técnica vencedora entra no teste.
- `testes-tecnicos-primarios/` — resumo dos testes de técnica pura,
  sem seleção fundamentalista, com critério e conclusão de cada um.

## Como ler os resultados

- Critério padrão de "melhor": **maior excesso** contra o benchmark,
  dizendo benchmark, recorte e resultado com e sem 2020 quando
  relevante. Sharpe e drawdown são ressalva, não critério silencioso.
- Retorno sempre em **média geométrica (CAGR)**, nunca média
  aritmética.
- Mesma régua ao comparar métodos: mesmo universo, período, custo e
  caixa.
- Caixa ilustrativo a 10%/ano, custos declarados por teste, imposto
  de renda fora salvo indicação contrária. Preços via yfinance, que
  não é fonte oficial da B3 — a pasta `ajuste-preco-acoes/` mostra
  por que isso exige auditoria.

## Licença

MIT. Veja `LICENSE`.
