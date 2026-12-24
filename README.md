# Quant — análise quantitativa de investimentos

Estudos quantitativos sobre métodos de investimento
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

- [`laboratorio-backtests/`](laboratorio-backtests/) — todas as
  análises do laboratório até 24/12/2026: scripts, CSVs de resultado,
  gráficos, placar consolidado, auditorias, teste nulo corrigido,
  suporte e resistência, ombro-cabeça-ombro, sazonalidades e o paper
  trade fictício. Índice completo em
  [`laboratorio-backtests/INDICE_ANALISES.md`](laboratorio-backtests/INDICE_ANALISES.md).
- [`notebooks-fundamentalistas/`](notebooks-fundamentalistas/) —
  notebooks fundamentalistas organizados: dados CVM, valor intrínseco,
  PSBe, DCF, seleção de variáveis, rankings e painéis corrigidos, com
  inventário e resultados.
- [`ajuste-preco-acoes/`](ajuste-preco-acoes/) — o ajuste preço x
  ações: por que preço retroajustado por splits multiplicado por ações
  da época subestima o valor de mercado histórico, como corrigir,
  relatório de auditoria, código e CSVs linha a linha.
- [`mitos-sazonalidade/`](mitos-sazonalidade/) — mitos sazonais
  testados na B3: varejo antes do Natal, sell in May, efeito janeiro,
  Santa rally, turn of month, com scripts, resultados, curvas na
  mesma origem líquido de custos e ressalvas.
- [`teste-nulo-selecao/`](teste-nulo-selecao/) — artigo "Timing ou
  seleção?": por que a evidência de timing de um filtro de entrada não
  sobrevive quando a escolha da técnica vencedora entra no teste.
- [`testes-tecnicos-primarios/`](testes-tecnicos-primarios/) — resumo
  dos testes de técnica pura, sem seleção fundamentalista, com
  critério e conclusão de cada um.
- [`testes-tecnicos-primarios-completo/`](testes-tecnicos-primarios-completo/)
  — versões únicas anteriores dessa coleção; o restante é duplicata
  exata do laboratório e não foi repetido.
- [`painel-fundamentalista/`](painel-fundamentalista/) — painel
  fundamentalista das empresas do universo, com método e ressalvas.
- [`analise-quantitativa/`](analise-quantitativa/) — nota de
  organização do diretório de estudo.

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
- Resultados anteriores à auditoria preço vezes ações de 21/12/2026
  estão supersededos onde o placar consolidado indica; os arquivos
  antigos ficam como registro, não como resultado vigente.

## Licença

MIT. Veja `LICENSE`.
