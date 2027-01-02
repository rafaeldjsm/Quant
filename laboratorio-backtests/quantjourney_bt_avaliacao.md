# QuantJourney Backtester — avaliação em 02/01/2027

Repositório: https://github.com/QuantJourneyOrg/quantjourney-bt
Versão 0.24.0, Apache-2.0, 769 estrelas e 276 forks na leitura, 120 commits, atividade intensa inclusive em 02/01/2027, nenhuma issue aberta retornada. Autor principal aparente: Jakub Polec. Classificador PyPI: Alpha.

## O que é

Motor de backtest Python com dois modos: pesos-alvo de carteira e ordens explícitas com fills, caixa, posições, NAV, custos, slippage, participação em volume e blotter. Setenta e cinco exemplos: 50 por pesos, 20 por ordens e 5 de walk-forward/otimização. Nove estratégias fundamentalistas trimestrais com relatórios datados, ranking entre pares e confirmação de preço.

## O que tirar de bom para o laboratório

1. Diagnósticos W28-W35 alinhados ao método do laboratório: entradas aleatórias como benchmark, bootstrap pareado, atribuição de retorno, correção Romano-Wolf/Bonferroni para família de estratégias, teste de permutação repetindo a busca inteira em mercado embaralhado, incerteza do drawdown e robustez de parâmetros dentro/fora da amostra. É a formalização, em biblioteca, do placebo cobrando seleção já praticado aqui.
2. Walk-forward com purge gap e janelas rolante/expansiva/ancorada, útil como desenho de validação fora da amostra.
3. Contabilidade explícita: sinal vira peso ou ordem, ordem vira fill, fill atualiza caixa/posição e NAV é reconstruído do estado. Custo padrão de 1 bp desde 0.22.0, com controle zero explícito; margem limitada ao patrimônio por padrão.
4. Fundamentalistas trimestrais point-in-time: relatórios disponíveis antes da decisão, versões de filing selecionadas, membership datado e diagnóstico de fatores. Conversa diretamente com o TTM por data de entrega CVM do laboratório.
5. Pacote de pesquisa auditável por rodada: summary, métricas, curva, fills, scores e metadados da execução, com demo reproduzível sem chave e dados sintéticos declarados.

## Ressalvas

- Alpha, versões rápidas (0.18 a 0.24 em sequência curta) e autor principal único: API pode mudar; não migrar o laboratório, que já tem régua própria, placebo e pré-registro.
- Funil de dados: gateway próprio com chave e entitlement pagos para dados preparados; caminho gratuito existe com CSV/Parquet/DataFrame próprios e yfinance opcional. Adaptadores fundamentalistas dependem de FMP/EODHD pagos e universo EUA.
- Estratégias do catálogo são genéricas (SMA, RSI, momentum, pairs, risk parity) e em grande parte já testadas aqui sem deslocar o descasamento; valor está no motor e nos diagnósticos, não nas regras.
- Sem especificidade B3/CVM, proventos brasileiros, units ou calendário local; sobrevivência e revisões de filing continuam responsabilidade do usuário, como o README declara.
- Nenhum código foi clonado ou executado nesta avaliação; leitura de README, pyproject, commits e issues.

## Veredito

Vale a estrela como marcador de referência de engenharia de backtest e diagnósticos anti-overfitting. Não vale adoção como motor do laboratório agora; uso defensável futuro, só com proposta de Rafael: rodar uma estratégia conhecida, por exemplo o descasamento top10, em paralelo como conferência cruzada de contabilidade, ou importar ideias dos diagnósticos W32/W33 para o placebo próprio.
