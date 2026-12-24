# Auditoria preço x ações do painel de treino — 21/12/2026

Decisão registrada: auditar preço vezes ações de todo o painel e
reexecutar a cadeia, em vez de só registrar ressalva sobre UGPA3.

## Diagnóstico

- O `preco` do painel é o Close do yfinance (cache `precos.pkl`,
  `auto_adjust=False`), conferido igual ao cache em todas as linhas.
  O Yahoo retroajusta o Close por splits e bonificações posteriores
  à data. O `acoes` é contemporâneo (composição de capital CVM da
  DFP anterior ao corte, ou lucro_controlador/LPA; conferência
  ações/LPA bate em ~1,00 onde há LPA positivo). Preço
  retroajustado x ações contemporâneas subestima o valor de
  mercado pelo fator dos splits posteriores (superestima em
  grupamentos).
- Units: ALUP11 e TAEE11 são 1 ON + 2 PN, KLBN11 é 1 ON + 4 PN;
  preço da unit x total de ações superestimava o valor de mercado
  por 3x/5x. Correção divide pela composição, aproximação ON≈PN
  declarada.
- Emendas sem split declarado: UGPA3 jun/2021 (trecho anterior
  escalado por ~1/2,1933 além do split 2:1 de 2019; preço
  contemporâneo de abr/2016 ~R$ 72,42 em fonte externa contra
  R$ 73,67 corrigido, confiança média). DASA3 abr/2021, NATU3
  jul/2025 e RAIZ55 nov/2026 não têm linha de painel no trecho
  afetado. NATU3 set/2019: split listado mas não retroajustado
  (salto de -48,4% na série); linhas 2016-2018 já contemporâneas,
  sem correção.
- A correção de escala x1000 de `carregar_painel()` era falso
  positivo em ETER3 2021 e PCAR3 2024 (ações conferem com LPA);
  excluía as 2 linhas. No painel corrigido elas voltam.

## Contagem

473 linhas auditadas (403 painel 2016-2025 + 70 corte 2026).
133 afetadas: 129 no painel (38 tickers; 2016: 9/17, 2017: 12/18,
2018: 11/30, 2019: 13/33, 2020: 11/35, 2021: 16/43, 2022: 16/56,
2023: 12/52, 2024: 15/57, 2025: 14/62) e 4 no corte 2026 (3 units
+ ESPA3, grupamento 10:1 de jun/2026 retroajustando o preço de
abril). 131 corrigidas com fator verificável (confiança alta),
2 com fator empírico (UGPA3, média). Maiores fatores: CPLE3 2017
x10, RIAA3 2018/2019 x8, KEPL3 2019 x6, SLCE3 x5,445, RADL3
x5,304, UGPA3 x4,387. Sanidade: VM/receita mediano do painel sobe
de 1,03 para 1,20 e o p90 cai de 3,63 para 3,19; no corte 2026 as
3 units saem do topo de VM/receita.

Arquivos: `auditoria_painel_preco_acoes.py/.csv`,
`auditoria_painel_splits_yfinance.csv`,
`notebooks-fundamentalistas/painel_valor_intrinseco_corrigido.csv`,
`notebooks-fundamentalistas/corte_2026_corrigido.csv`,
`notebooks-fundamentalistas/valor_intrinseco_previsoes_corrigido.csv`,
`reexecutar_cadeia_corrigida.py`,
`reexecucao_cadeia_corrigida_resultado.csv`,
`gb_logistica_corrigido.py/.csv` (resultado),
`selecao_2026_original.csv`, `selecao_2026_corrigido.csv`.
Originais intactos; correção em arquivos novos datados pela seção
do placar.

## Reexecução (mesma régua do placar)

Walk-forward abr/2020-2025, top10 equiponderado, custo 25 bps,
CAGR geométrico, BOVA11 16,88%, universo 14,53% antes e 14,70%
corrigido. A replicação do painel original reproduz o placar
(GB 28,84%, RF 28,50%, eleitas 28,72%/28,67%, PSBe 23,57%).

| Variante | Antes | Corrigido | Sem 2020 corr. | Excesso BOVA11 |
|---|---:|---:|---:|---:|
| Eleitas-60+DCF OLS | 28,67% | 27,54% | 7,76% | +10,66 p.p. |
| GB+DY+div/patrimônio | 28,97% | 26,54% | 7,35% | +9,66 p.p. |
| GB log(EV) base | 28,84% | 25,25% | 6,05% | +8,37 p.p. |
| Eleitas-60+DCF GB | 28,72% | 22,70% | 5,31% | +5,82 p.p. |
| OLS log(EV) | 21,19% | 21,91% | 5,84% | +5,04 p.p. |
| Random Forest | 28,50% | 20,23% | 4,36% | +3,35 p.p. |
| PSBe seletor | 23,57% | 18,40% | 3,18% | +1,52 p.p. |

Pelo maior excesso no recorte completo, o melhor corrigido é
eleitas-60+DCF OLS; sem 2020 nenhum bate o BOVA11 (10,82%).
Sensibilidade declarada: só o tratamento das 2 linhas UGPA3 move
o GB base entre 25,25% (fator 2,1933), 27,39% (fator 2,0) e
29,31% (excluir as linhas) — fragilidade de amostra pequena, não
precisão do fator.

GB+logística diária (vaga 10%, caixa 10%/ano, 10 bps): CAGR
20,06% contra 25,67% antes; sem 2020 12,97% contra 15,54%;
Sharpe sobre caixa 0,66; drawdown -17,23%; exposição 41,98%.
Excesso completo +2,93 p.p. vs BOVA11 e -3,51 p.p. vs buy & hold
do top10 corrigido (23,57%); sem 2020 +1,96 e +5,42 p.p. O teste
nulo ajustado (p=0,852) vale para o top10 antigo; refazê-lo sobre
o corrigido é o próximo passo para manter a leitura.

## Seleção 2026 e paper

GB base corrigido top10: ALLD3, RIAA3, HBOR3, CSED3, HAPV3, POSI3,
TASA4, ESPA3, JALL3, BRAV3. RAIZ55 cai para 11º (desconto 10,73
para 1,38), LJQQ3 para 12º, JSLG3 sai do top15. Contra o paper em
curso, saem RAIZ55, LJQQ3 e JSLG3, entram CSED3, TASA4 e ESPA3
(7/10 de sobreposição). Modelo evoluído corrigido: ALLD3, HAPV3,
RIAA3, POSI3, CASH3, JALL3, TASA4, LJQQ3, BRAV3, CSED3. Descontos
continuam altos (ALLD3 7,73) por extrapolação do GB, não por
preço errado das linhas de 2026.

Nenhuma operação nem alteração na ADVFN foi feita. Trocar a
seleção do paper (e do espelho Paper_Trade e da agressiva top5,
que também carrega RAIZ55/LJQQ3) é decisão registrada.
Pesquisa sem dinheiro real, não é recomendação de investimento.
