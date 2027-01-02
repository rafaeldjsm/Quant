# Correlação da top 10 do descasamento (01/01/2027)

Mesma janela da fronteira eficiente: 03/07/2025 a 30/12/2026, 371
retornos log diários, preços ajustados yfinance, correlação de Pearson.
Código `correlacao_top10.py`, matriz `correlacao_top10.csv`, pares
`correlacao_top10_pares.csv`, heatmap `correlacao_top10.png`.

## Resposta direta
No gráfico da fronteira não dá para ver quem anda junto: proximidade
entre pontos ali significa volatilidade e retorno histórico parecidos,
não correlação. Quem anda junto se vê na matriz/heatmap de correlação.

AXIA3-MOTV3 = 0,58, acima da média dos pares (0,53), 14º par mais
correlacionado de 45. Andam juntas de forma moderada, mas não são o
bloco principal. AXIA3 é um dos papéis mais independentes da carteira
(correlação média 0,45 com os outros nove); MOTV3 é o mais conectado
(0,65).

## Números
- Correlação média dos 45 pares: 0,53; mediana 0,51; mínima 0,35
  (AXIA3-DASA3); máxima 0,77 (MOTV3-RIAA3). Nenhum par negativo.
- Bloco que anda junto: MOTV3, RIAA3, YDUQ3 e VULC3, correlações
  entre si de 0,66 a 0,77. São quatro nomes, mas em boa parte uma
  aposta só em fator comum de mercado/risco doméstico.
- Mais independentes: NATU3 e AXIA3 (média 0,45), HAPV3 (0,47) e
  DASA3 (0,48).
- N efetivo de apostas da equiponderada, pela razão de participação
  dos autovalores da matriz de correlação: 2,8. O primeiro autovalor
  concentra 58% da variância total: um fator comum domina a janela.
- Volatilidade média individual 58,8% ao ano; equiponderada 44,4%
  (amostral; os 37,6% da fronteira usam covariância Ledoit-Wolf com
  shrinkage). Razão de diversificação 1,32.

## Leitura
Dez nomes não são dez apostas independentes nesta janela: são cerca
de três apostas efetivas, porque em regime de estresse de 2026 tudo
caiu junto (correlação média 0,53 é alta para ações de setores
distintos). Correlação de janela de crise superestima a de regime
normal, então 2,8 é piso pessimista, não constante da carteira.
Nada adotado; paper equiponderado intacto.
