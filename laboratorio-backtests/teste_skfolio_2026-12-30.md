# Teste skfolio nos sete papéis do consenso — 2026-12-30

Protótipo local e isolado, sem dinheiro real. Paper, pré-registros e rotinas vigentes não foram tocados. Nada aqui é recomendação de adoção; a decisão é de Rafael.

## Conclusão em palavras simples

Dimensionar pelos riscos de baixa melhorou o peso igual nesta janela, mas **todas** as variantes ficaram muito atrás do BOVA11, e os pesos saem extremamente concentrados (até 90% num papel só). O que o teste mostra é que, nestes sete papéis, fugir dos piores pela cauda ajudou contra o peso igual; não mostra que a carteira seja boa, nem que o método generalize.

## Desenho (mesma régua para todos)

- Papéis: ALLD3, RIAA3, CASH3, HAPV3, MGLU3, CSED3, TASA4 (consenso 2/3 do corte de abril/2026).
- Biblioteca: **skfolio 1.18.8** (versão fixada, ambiente isolado), solver ECOS (o CLARABEL padrão falhou na primeira otimização; troca registrada).
- Preços: yfinance, fechamento ajustado (auto_adjust), de 2021-04-12 (primeiro pregão com os sete) a 2026-12-30. Não é fonte oficial B3.
- Regra: rebalanceamento anual. Para cada ano de avaliação (2023, 2024, 2025, 2026), pesos estimados nos 252 pregões anteriores minimizando a medida de risco (long-only, soma 1, **sem teto por papel**), aplicados ao ano seguinte sem rebalancear dentro do ano.
- Medidas de baixa testadas: CVaR, CDaR, MaxDrawdown, SemiDeviation, EDaR, AverageDrawdown. Comparador: peso igual (1/7), mesmo rebalanceamento.
- Custo: 25 bps sobre o giro a cada rebalanceamento (primeira entrada cobra 25 bps sobre 100%).
- Benchmarks: BOVA11 (mesma janela, fechamento a fechamento) e o próprio peso igual dos sete (oportunidade de segurar os mesmos ativos sem otimizar).
- Período de avaliação: **2023-01-02 a 2026-12-30, 994 pregões**. Retornos em CAGR geométrico.

## Resultado (CAGR geométrico, 2023-01-02 a 2026-12-30)

| Estratégia | CAGR | Excesso vs BOVA11 | Excesso vs peso igual | Volatilidade | Drawdown máx. | Sharpe sobre caixa 10% |
|---|---:|---:|---:|---:|---:|---:|
| MaxDrawdown | 5,27% | −6,48 p.p. | +10,24 p.p. | 37,9% | −50,2% | 0,07 |
| AverageDrawdown | 2,97% | −8,78 p.p. | +7,94 p.p. | 36,9% | −43,7% | 0,00 |
| CDaR | 2,83% | −8,93 p.p. | +7,80 p.p. | 37,1% | −46,9% | −0,00 |
| EDaR | 2,56% | −9,20 p.p. | +7,53 p.p. | 37,1% | −50,9% | −0,01 |
| CVaR | −4,50% | −16,25 p.p. | +0,47 p.p. | 35,0% | −55,5% | −0,23 |
| Peso igual | −4,97% | −16,72 p.p. | — | 40,2% | −44,0% | −0,15 |
| SemiDeviation | −5,00% | −16,75 p.p. | −0,03 p.p. | 34,4% | −59,9% | −0,26 |
| BOVA11 | 11,75% | — | +16,72 p.p. | 18,8% | −22,0% | 0,15 |

Leitura: as medidas de drawdown (MaxDrawdown, AverageDrawdown, CDaR, EDaR) ganharam do peso igual por 7,5 a 10,2 p.p. ao ano; CVaR empatou (+0,47 p.p.) e SemiDeviation empatou para baixo. Nenhuma chegou perto do BOVA11: a melhor ficou 6,48 p.p. ao ano atrás, com o dobro da volatilidade e drawdown de −50%.

## Pesos por ano de avaliação

Detalhe completo em `pesos_skfolio.csv`. Padrões que importam:

- Concentração extrema sem teto: MaxDrawdown pôs 89,8% em ALLD3 para 2026; CDaR pôs 75,7% em TASA4 para 2024 e 73,5% em ALLD3 para 2026; EDaR, 81,8% em TASA4 para 2024.
- MGLU3 e HAPV3 recebem peso zero na maioria dos anos e medidas: o otimizador foge deles, e é dessa fuga que vem boa parte do ganho contra o peso igual.
- Os pesos mudam muito de um ano para outro (TASA4 de 75,7% a 0% no CDaR entre 2024 e 2025): giro alto e instabilidade típica de otimização sem regularização nem teto.

## Limitações (leia junto com os números)

1. **Viés de seleção do universo:** os sete papéis foram escolhidos pelo consenso de abril/2026 e avaliados de 2023 em diante. Os pesos são fora da amostra de estimação, mas a escolha dos papéis olhou para o futuro em relação a 2023–2025. O teste compara dimensionamentos dentro deste conjunto; não prova nada sobre selecionar papéis.
2. **Uma janela só, quatro rebalanceamentos:** 2023–2026, sem teste de significância nem placebo. Diferenças de 7–10 p.p. em quatro anos com volatilidade de 37% são compatíveis com sorte de concentração.
3. **Sem teto nem regularização:** pesos de 75–90% num papel são decisão do otimizador, não desenho operável declarado. Com teto (ex.: 30%), o resultado seria outro e não foi testado.
4. **Preços yfinance ajustados**, não B3 oficial; proventos entram pelo ajuste de preço, sem retenção de IR, igual para todas as variantes e para o BOVA11.
5. **Custo simples:** 25 bps sobre giro, sem spread por papel nem impacto; papéis menos líquidos pagariam mais.
6. Solver trocado (ECOS no lugar do CLARABEL, que falhou); soluções de canto podem variar levemente entre solvers.

## Arquivos

- `teste_skfolio.py` — script documentado e reproduzível (exige skfolio==1.18.8 e yfinance).
- `resultado_skfolio.csv` — tabela acima em números.
- `pesos_skfolio.csv` — pesos dos sete papéis por medida e ano.
