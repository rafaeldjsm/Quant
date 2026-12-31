# Guia CyrilXBT — resumo e aprendizados

Fonte: post de @cyrilXBT, 31/12/2026, 8 imagens atribuídas a ideias de Jim Simons.
Este arquivo é resumo próprio, não transcrição integral do documento.

## Tese
IA não cria vantagem; acelera pesquisa e execução. Vantagem vem de processo:
dados auditáveis, validação sem vazamento, custos reais, sinais pouco
correlacionados, dimensionamento por risco e monitoramento da deterioração.

## Regras por página
1. Muitos ganhos pequenos repetidos, não uma previsão isolada.
2. Auditar dados antes de corrigir; brutos intactos, limpeza registrada.
3. Tentar quebrar o backtest; walk-forward com ao menos 5 janelas,
   resultado janela a janela, regras congeladas antes do teste final.
4. Subtrair todos os custos; se +1–2 bps matam a vantagem, é frágil.
5. Combinar sinais fracos pouco correlacionados; correlação acima de 0,6
   é o mesmo grupo, manter só o mais forte; avaliar pelo pior período.
6. Dimensionar inverso à volatilidade, teto de drawdown com redução/pausa.
7. Execução determinística, sem sobrescrita manual, kill switch, registro.
8. Estratégia ativa deteriora; revisão semanal real x backtest, desvio fora
   da banda gera relatório e decisão continuar/reduzir/pausar.

## O que já fazemos
Auditoria de dados, walk-forward, custo sobre giro, pré-registro, teste nulo
cobrando seleção, paper sem dinheiro real, FAIL como FAIL.

## O que podemos melhorar
- Correlação entre sinais com corte 0,6 antes de combinar métodos.
- Reportar pior janela/período ao lado da média em toda rodada.
- Teste de fragilidade de custo: excesso a 25, 50 e 100 bps.
- Revisão semanal formal paper x esperado, com banda declarada.
- Relatório de limpeza de dados versionado a cada nova base.

## Limites do material
Gráficos ilustrativos, sem dados, código ou resultados auditáveis;
citações a Simons sem fonte verificável no post.
