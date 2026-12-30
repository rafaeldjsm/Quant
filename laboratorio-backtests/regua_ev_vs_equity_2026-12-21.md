# Régua de ranking: desconto de EV x desconto de equity — 21/12/2026

Estudo privado de preparação. Não altera paper, ADVFN, painel, site nem
GitHub, e não decide a troca de régua: só executa o backtest que faltava
antes de qualquer decisão (ver `investigacao_alld3_2026-12-21.md`).

## Conclusão primeiro

Critério padrão de Rafael: **maior excesso vs BOVA11**, CAGR geométrico,
top 10 equiponderado, cortes de abril 2020-2025 walk-forward, custo de
25 bps sobre o giro, painel corrigido preço×ações.

- **GB evoluído (o do paper/painel): a régua EV melhora nos dois
  recortes.** CAGR completo 26,54% (equity) → **31,40% (EV)**, excesso
  vs BOVA11 +9,66 → **+14,52 p.p.**; sem 2020, 7,35% → **10,54%**,
  excesso −3,43 → **−0,23 p.p.** É o maior excesso das 8 linhas
  (4 modelos × 2 réguas) nos dois recortes, mas **continua sem bater o
  BOVA11 sem 2020** e o ganho vem de poucos nomes em poucos anos
  (detalhe abaixo), com beta maior (1,99 → 2,18).
- **GB base: troca de sinal entre recortes.** Completo piora
  (25,25% → 24,78%; excesso +8,37 → +7,90 p.p.), sem 2020 melhora
  (6,05% → 8,15%; excesso −4,73 → −2,63 p.p.). A piora completa é
  quase toda a carteira de 2020 (−32,88 p.p. naquele ano).
- Sensibilidade: OLS praticamente neutro (21,91% → 21,93% completo;
  5,84% → 5,85% sem 2020); Random Forest piora no completo
  (20,23% → 18,80%) e melhora sem 2020 (4,36% → 4,94%).
- Ou seja: **não há veredito uniforme "EV é melhor"**. Há um resultado
  forte no modelo evoluído e resultados mistos/neutros nos demais,
  sobre 6 carteiras (5 sem 2020). Superioridade robusta da régua não
  está provada; o que está provado é que ela não destrói o sinal e, no
  modelo em uso, historicamente teria ajudado.

## Validação (porta obrigatória, passou)

Antes de olhar a régua EV, a régua equity foi reproduzida a partir das
previsões walk-forward salvas da cadeia corrigida
(`notebooks-check/valor_intrinseco_previsoes_corrigido.csv`, saída de
`reexecutar_cadeia_corrigida.py` sobre o painel corrigido). Desvios
contra o publicado (placar consolidado e `campeao_sem2020_2026-12-21.md`),
tolerância 0,05 p.p.: GB base 25,25%/6,05%/excesso +8,37 (desvios
≤0,005 p.p.); evoluído 26,54%/7,35%/+9,66 (≤0,003 p.p.); BOVA11
completo 16,88% (−0,002); universo 14,70%/2,64% (≤0,003).

**Achado sinalizado, não corrigido silenciosamente:** o BOVA11 sem 2020
recalculado da série anual das previsões é **10,78%**, não os 10,82%
publicados (desvio −0,04 p.p.; `campeao_sem2020.py` fixava 10,82 como
constante). Os excessos sem 2020 desta nota usam 10,78%, consistente
com as carteiras; contra 10,82% todos seriam 0,04 p.p. menores (ex.:
evoluído EV −0,28 p.p. em vez de −0,23 p.p.). Nada muda de sinal.

Método sem retreino: o treino continua log(EV) com hiperparâmetros
fixos; o EV estimado é recuperado por identidade exata do desconto de
equity gravado, `EV estimado = (1 + desconto_equity) × valor de mercado
+ dívida líquida`, e `desconto_EV = EV estimado / EV real − 1`
(fórmula de Rafael). Equivalentemente,
`desconto_EV = desconto_equity × valor de mercado / EV real`: empresa
alavancada (dívida líquida > 0) tem o desconto de equity amortecido na
régua EV; empresa com caixa líquido, amplificado. É esse fator, e só
ele, que reordena. Spearman entre as duas réguas por corte: 0,95-0,99
(2026, fora deste backtest, era 0,978).

Denominadores conferidos nas 305 linhas (cortes de 35 a 62 empresas):
EV real > 0 em todas, valor de mercado > 0 em todas, dívida líquida
negativa (caixa líquido) em 56. Equity estimado ≤ 0 em 4 linhas (GB
base e evoluído), 6 (OLS) e 7 (RF) — desconto de equity abaixo de
−100%, fundo do ranking nas duas réguas, sem tratamento especial. EV
estimado > 0 em todas, como manda `exp(log EV)`. Faixas: desconto de
equity do evoluído de −219,7% a +2.613,0%; desconto de EV de −92,8% a
+796,9% (a régua EV comprime a cauda, porque o denominador inclui a
dívida).

## Resultado completo (mesma régua histórica)

Benchmarks: BOVA11 16,88% completo / 10,78% sem 2020; universo
equiponderado 14,70% / 2,64%. Excesso em p.p. de CAGR.

| Modelo | Régua | CAGR % | CAGR sem2020 % | Exc. BOVA | Exc. BOVA sem2020 | Exc. universo | Exc. universo sem2020 | Beta | Giro médio* |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GB log(EV) base | equity | 25,25 | 6,05 | +8,37 | −4,73 | +10,55 | +3,40 | 2,12 | 1,68 |
| GB log(EV) base | EV | 24,78 | 8,15 | +7,90 | −2,63 | +10,08 | +5,51 | 1,72 | 1,68 |
| GB+DY+div/patrimônio (evoluído) | equity | 26,54 | 7,35 | +9,66 | −3,43 | +11,84 | +4,71 | 1,99 | 1,64 |
| GB+DY+div/patrimônio (evoluído) | EV | 31,40 | 10,54 | +14,52 | −0,23 | +16,70 | +7,90 | 2,18 | 1,68 |
| OLS log(EV) [sensibilidade] | equity | 21,91 | 5,84 | +5,04 | −4,94 | +7,22 | +3,19 | 1,45 | 1,44 |
| OLS log(EV) [sensibilidade] | EV | 21,93 | 5,85 | +5,05 | −4,93 | +7,23 | +3,21 | 1,63 | 1,56 |
| Random Forest log(EV) [sensibilidade] | equity | 20,23 | 4,36 | +3,35 | −6,42 | +5,53 | +1,72 | 1,82 | 1,52 |
| Random Forest log(EV) [sensibilidade] | EV | 18,80 | 4,94 | +1,92 | −5,84 | +4,10 | +2,30 | 1,41 | 1,56 |

\* Giro médio dos rebalanceamentos 2021-2025, soma |mudança de peso|
(escala 0-2; 1,68 ≈ troca de 84% da carteira por ano). Custo de 25 bps
sobre o giro já líquido nos retornos; a régua EV não muda o giro de
forma relevante. Alfa de Jensen vs BOVA11 (caixa 10%, definição
original): base 8,07% → 7,74%; evoluído 9,65% → 14,73%; OLS 6,54% →
5,61%; RF 2,74% → 2,63%. Volatilidade anual (6 pontos): evoluído
75,0% → 83,5%; base 76,5% → 62,3%.

Retornos anuais das carteiras GB (líquidos de custo), %:

| Corte | Base equity | Base EV | Evoluído equity | Evoluído EV | BOVA11 | Universo |
|---|---:|---:|---:|---:|---:|---:|
| 2020 | 187,91 | 155,03 | 187,91 | 211,80 | 52,79 | 99,84 |
| 2021 | −6,31 | −6,36 | −0,84 | −0,84 | −3,92 | −8,23 |
| 2022 | −11,36 | −11,36 | −2,34 | −2,34 | −7,71 | −12,56 |
| 2023 | 32,77 | 35,50 | 22,68 | 35,10 | 17,96 | 19,10 |
| 2024 | −10,82 | 1,53 | −9,47 | −4,82 | 3,83 | −8,27 |
| 2025 | 36,38 | 29,57 | 32,57 | 32,58 | 53,61 | 29,97 |

## Trocas de composição (EV contra equity, mesmo modelo)

GB evoluído: 10 vagas trocadas em 6 carteiras. 2021 e 2022 idênticas;
2025 troca 4 nomes e o retorno não muda (+0,00 p.p.). O ganho inteiro
vem de 2020 (+23,89 p.p. no ano; entram UNIP6/TUPY3, saem BEEF3/MYPK3),
2023 (+12,42 p.p.; entram PRNR3/CSED3/LJQQ3, saem ESPA3/DXCO3/MYPK3) e
2024 (+4,65 p.p.; entra RAPT4, sai VVEO3). Sem 2020, o ganho de
+3,19 p.p. de CAGR é 2023+2024.

GB base: 11 vagas trocadas. Perde em 2020 (−32,88 p.p.; entram
UNIP6/TRIS3, saem CSNA3/BEEF3 — CSNA3 rendeu +546% no ano) e em 2025
(−6,80 p.p.; 5 trocas), ganha em 2024 (+12,35 p.p.; entram KEPL3/TIMS3,
saem JSLG3/VVEO3) e 2023 (+2,73 p.p.). OLS: 8 trocas, efeitos que se
cancelam. RF: 13 trocas, perde 2020 e 2025, ganha 2021-2024.

Mecanismo das trocas, nos 4 modelos: quem sai na régua EV é
sistematicamente alavancado (dívida líquida/valor de mercado mediano
de quem sai: 1,6-2,1; de quem entra: −0,07 a +0,10). A régua de equity
premia desconto amplificado por alavancagem; a de EV, não. Isso é
coerente com beta menor na régua EV em 3 dos 4 modelos (a exceção é
justamente o evoluído, 1,99 → 2,18).

## Leitura honesta

1. O sinal de ranking como um todo **não** melhora na régua EV: o
   Spearman desconto×retorno futuro (305 linhas) cai nos 4 modelos
   (base 0,211 → 0,188; evoluído 0,201 → 0,184; OLS 0,152 → 0,139;
   RF 0,194 → 0,178). O ganho do evoluído é efeito de cauda top 10 em
   anos específicos, não de ordenação geral melhor.
2. É diferença de poucos nomes/anos: no evoluído, 6 trocas em 3 anos
   respondem por tudo; 2 anos sem troca nenhuma. Com 5-6 carteiras,
   isso é compatível com sorte de seleção — o mesmo aviso do teste
   nulo de seleção vale aqui, e nenhuma significância é alegada.
3. Mesmo na régua EV, nenhum dos 4 modelos bate o BOVA11 sem 2020
   (o mais perto é o evoluído, −0,23 p.p.); contra o universo, todos
   batem nos dois recortes. O excesso completo continua concentrado
   em 2020.
4. A favor da régua EV, fora do backtest: é a fórmula que Rafael
   propôs para leitura (percentual sobre o EV, denominador que não
   explode com alavancagem) e remove um prêmio mecânico a empresas
   muito alavancadas no topo do ranking. Contra: trocar a régua do
   paper muda a seleção de 2026 (saem JALL3/BRAV3, entram AUAU3/MGLU3
   no evoluído, conforme a investigação ALLD3) sem que este estudo
   diga nada sobre esses nomes especificamente.
5. Decisão de trocar ou não a régua do paper/painel é de Rafael; este
   estudo só remove o obstáculo metodológico ("reexecutar o backtest
   nessa régua antes de mexer no paper" — feito, com validação).

## Ressalvas

- 6 carteiras anuais no completo, 5 sem 2020; beta ~2 nos GB e
  volatilidade anual de 60-84% tornam alfa/beta e CAGR muito incertos.
- Viés de sobrevivência residual do universo (lista atual de papéis),
  herdado do painel; cortes pequenos no início (35 empresas em 2020).
- Retornos brutos de IR, líquidos só dos 25 bps de giro; sem impacto
  de liquidez além do filtro do painel.
- "Valor intrínseco" é valor relativo estimado por modelo, não DCF;
  desconto extremo é resíduo/extrapolação, útil para ordenar.
- Pesquisa, sem dinheiro real, não é recomendação.

## Arquivos e reprodução

- `regua_ev_vs_equity_2026-12-21.py` — script documentado em português,
  com a porta de validação (para sem gravar se o equity publicado não
  reproduzir em 0,05 p.p.). `retorno_carteira`/`metricas` replicam
  `valor_intrinseco_backtest.py` linha a linha, sem importar o módulo
  para não disparar a carga do cache de preços; retornos já estão nas
  previsões salvas.
- `regua_ev_vs_equity_2026-12-21.csv` — 8 linhas (modelo × régua) com
  CAGR, excessos, beta/alfa, giro, Spearman, retornos e giros anuais e
  top 10 por ano.
- Rodar: `~/workspace/.venv-ml/bin/python regua_ev_vs_equity_2026-12-21.py`
  (nesta pasta; ~4 s, sem rede).
