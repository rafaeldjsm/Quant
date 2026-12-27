# DCF com fade de dez anos (anos 6–15) — 27/12/2026

Pedido de Rafael a partir da nota sobre fade period (MoatScope, *How to
Model a Fade Period as Returns Normalize*, acessado em 27/12/2026):
crescimento e ROIC caindo em linha reta dos anos 6 a 15, reportando a
fatia do valor terminal, na mesma régua top10 com e sem 2020.
Pesquisa sem dinheiro real; paper, ADVFN e painel não foram alterados.

## Conclusão em palavras simples

O fade fez o que a nota prometia na composição do valor: a fatia
mediana do valor terminal caiu de 76% do EV no DCF vigente para 48%
no fade com WACC atual (43% com WACC completo), perto dos ~46% do
exemplo ilustrativo da fonte. E o ranking melhorou: fade com WACC
atual e ROIC terminal igual ao WACC rendeu CAGR geométrico de
22,69% completo e 11,57% sem 2020, o melhor DCF puro testado até
aqui nos dois cortes, acima do BOVA11 sem 2020 (+0,80 p.p.).

A ressalva que as ablações impõem: a maior parte do ganho não vem do
fade em si, vem de segurar o crescimento inicial constante nos anos
1–5 (o desenho da fonte), em vez de já fazê-lo cair como o controle
vigente faz. Só essa mudança, sem fade nenhum (cliff), já entrega
21,97% / 9,84% sem 2020. O fade acrescenta +0,72 p.p. completo e
+1,73 p.p. sem 2020 sobre o cliff. Dentro do fade, quem trabalha é
o crescimento: fade só de g rende quase o mesmo que o fade completo
(22,50% / 11,36%); fade só de ROC rende menos (21,70% / 9,56%).

Contra o melhor modelo vigente, o GB evoluído log(EV), o fade não
troca nada no critério padrão (maior excesso, período completo):
31,40% contra 22,69%. Sem 2020 o fade fica acima do GB (11,57%
contra 10,54%), com volatilidade bem menor (42% contra 84% ao ano),
mas são 5 cortes anuais e já são muitas variantes DCF testadas na
mesma amostra: candidato registrado, não adoção.

## Premissas declaradas

- Régua: walk-forward, cortes de abril de 2020–2025, top10
  equiponderado por desconto de equity (equity intrínseco do DCF /
  valor de mercado − 1), exposição total, **sem caixa** (peso de
  caixa 0%; nenhum rendimento de caixa entra; o Sharpe citado usa
  caixa ilustrativo de 10% a.a. só como referência), custo de
  25 bps sobre o giro, sem IR, CAGR geométrico.
- Benchmarks na mesma régua: BOVA11 16,88% completo e 10,78% sem
  2020; universo equiponderado (empresas elegíveis do painel
  corrigido em cada corte, 35–62 por ano, rebalanceado a cada corte)
  14,70% e 2,64% sem 2020.
- DCF: NOPAT = EBIT × (1 − 34%); crescimento inicial =
  `cresc_lucro_exp` com caps vigentes [−5%, +25%] e ≤ 80% do ROC;
  ROC atual com clip [5%, 40%]; FCFF = NOPAT × (1 − g/ROC).
- Fade: anos 1–5 com g inicial e ROC constantes; anos 6–15 com g em
  linha reta até 4% e ROC em linha reta até o ROIC terminal
  (ano 6 = 1/10 do caminho, ano 15 = destino); terminal de Gordon
  a partir do ano 16 com g = 4%. ROIC terminal = WACC (conservador)
  ou WACC + 3 p.p. (meio-termo da fonte).
- WACC atual: Ke 15%, Kd 8% pós-imposto, pesos a mercado. WACC
  completo: Kd da despesa financeira + alíquota efetiva + beta
  Hamada setorial (`dcf_wacc_empresa.py`).
- Fatia do valor terminal = VP do terminal / EV, por empresa-ano
  com EV > 0 (305 de 305 nos cortes); mediana no universo elegível
  e mediana nas top10 selecionadas.
- Controles reproduzidos na mesma rodada: DCF vigente sem
  convergência (fade de g anos 1–5, ROC constante, terminal ano 5)
  e ROC→WACC em 10 anos da rodada anterior; ambos bateram os
  números já registrados (19,35%/7,44% e 20,79%/9,26%).

## Resultados (CAGR geométrico, líquido de 25 bps de giro)

| Modelo | CAGR | Sem 2020 | Exc. BOVA11 | Exc. BOVA11 s/2020 | Exc. universo | Exc. univ. s/2020 | Beta | Alfa | Vol | DD anual | Spearman | Fatia terminal mediana (universo / top10) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DCF vigente sem convergência (controle) | 19,35% | 7,44% | +2,48 | −3,34 | +4,66 | +4,79 | 1,47 | +1,74% | 45,4% | −16,0% | 0,17 | 76% / 81% |
| DCF ROC→WACC 10a (rodada anterior) | 20,79% | 9,26% | +3,91 | −1,52 | +6,09 | +6,62 | 1,48 | +2,74% | 44,3% | −15,4% | 0,17 | 47% / 53% |
| **DCF fade 6–15, WACC atual, ROICterm = WACC** | **22,69%** | **11,57%** | **+5,81** | **+0,80** | **+7,99** | **+8,93** | 1,40 | +4,89% | 42,2% | −12,7% | 0,16 | **48% / 59%** |
| DCF fade 6–15, WACC atual, ROICterm = WACC+3pp | 21,68% | 10,47% | +4,80 | −0,31 | +6,98 | +7,83 | 1,37 | +4,07% | 42,1% | −12,7% | 0,16 | 48% / 60% |
| DCF fade 6–15, WACC completo, ROICterm = WACC | 15,10% | 9,13% | −1,77 | −1,65 | +0,41 | +6,49 | 0,93 | −1,30% | 26,4% | −11,7% | 0,12 | 43% / 55% |
| DCF fade 6–15, WACC completo, ROICterm = WACC+3pp | 15,10% | 9,13% | −1,77 | −1,65 | +0,41 | +6,49 | 0,93 | −1,30% | 26,4% | −11,7% | 0,13 | 43% / 56% |
| Ablação cliff (g/ROC constantes 1–5, terminal ano 5) | 21,97% | 9,84% | +5,09 | −0,93 | +7,27 | +7,20 | 1,48 | +4,33% | 46,0% | −16,1% | 0,16 | 86% / 90% |
| Ablação fade só g 6–15, ROC constante | 22,50% | 11,36% | +5,62 | +0,59 | +7,80 | +8,72 | 1,41 | +4,77% | 42,9% | −14,0% | 0,15 | 48% / 59% |
| Ablação fade só ROC 6–15, g cai a 4% no ano 6 | 21,70% | 9,56% | +4,83 | −1,22 | +7,01 | +6,91 | 1,49 | +3,82% | 45,7% | −14,4% | 0,17 | 32% / 37% |
| GB evoluído vigente log(EV) (referência) | 31,40% | 10,54% | +14,52 | −0,23 | +16,70 | +7,90 | 2,18 | +14,73% | 83,5% | −4,8% | 0,18 | — |

Excessos em p.p. de CAGR. Sharpe sobre caixa ilustrativo de 10%
(retornos anuais, 6 observações, leitura grosseira): fade atual
0,43; controle 0,34; conv10 0,38; GB vigente 0,42. Giro médio anual
do fade atual: 1,36× (troca média de ~7 das 10 posições por corte),
igual ao controle.

Retornos anuais do fade atual (ROICterm = WACC): 2020 +97,26%,
2021 +6,98%, 2022 −7,90%, 2023 +30,06%, 2024 −12,69%, 2025 +54,54%.
Top10 de 2025: ANIM3, JSLG3, MYPK3, COGN3, MOTV3, EGIE3, FIQE3,
KEPL3, HBOR3, POMO4 (composição completa no CSV).

## Fatia do valor terminal

- Controle vigente: mediana 76% do EV (p25 63%, p75 80%); nas top10
  selecionadas, 81%. É o penhasco que a nota critica, presente aqui.
- ROC→WACC 10a: 47% / 53% nas top10. O fade 6–15 não reduz a fatia
  além do que a convergência em 10 anos já reduzia, porque o
  explícito mais generoso (g constante por 5 anos) empurra valor
  para os anos 6–15.
- Fade atual: 48% (p25 20%, p75 55%) / 59% nas top10. Fade completo:
  43% / 55%. Quem é selecionado pelo desconto continua tendo
  terminal mais pesado que a mediana do universo: o desconto mora
  em parte no trecho menos observável, mesmo com fade.
- Ablação cliff: 86% / 90% — segurar g e ROC por 5 anos e cair no
  Gordon é a versão mais dependente do terminal de todas, e mesmo
  assim rendeu quase o mesmo que o fade. Fatia terminal baixa é
  honestidade de composição, não garantia de ranking.

## Sensibilidade de concentração (mesma régua, top5/top20)

| Modelo | Top5 | Top5 sem 2020 | Top20 | Top20 sem 2020 |
|---|---:|---:|---:|---:|
| Controle | 27,28% | 10,70% | 16,49% | 3,05% |
| ROC→WACC 10a | 19,27% | 10,70% | 16,46% | 4,73% |
| Fade atual | 31,66% | 15,29% | 17,39% | 4,01% |
| Fade completo | 21,54% | 17,21% | 15,75% | 4,24% |
| Cliff | 30,38% | 13,94% | 17,26% | 3,86% |
| Fade só g | 29,88% | 13,42% | 18,46% | 5,14% |

O ganho do fade sobre o controle sobrevive no top20 completo, mas
sem 2020 no top20 quem lidera é o fade só de g. Concentração ajuda
todas as variantes; nenhum número de top5 deve virar manchete.

## Leitura e limites

1. O fade é conceitualmente o desenho certo (excesso de retorno
   erode em rampa, não em penhasco) e aqui também foi o melhor DCF
   puro nos dois cortes. Mas a decomposição mostra que o motor foi
   parar de derrubar o crescimento já nos anos 1–5. Se a pergunta é
   "fade ou não", a comparação limpa é cliff contra fade: +0,72 p.p.
   completo, +1,73 p.p. sem 2020, com drawdown anual melhor
   (−12,7% contra −16,1%).
2. WACC completo continua instável entre desenhos: foi o pior no
   fade completo (15,10%), embora sem 2020 fique em 9,13% com beta
   0,93 e vol 26%. O Kd contábil segue sendo a peça suspeita, como
   nas rodadas anteriores.
3. ROIC terminal = WACC+3pp piorou o fade atual (21,68%/10,47%) e
   não mudou o completo: prêmio terminal não pagou nesta amostra.
4. Amostra curta (6 cortes, 5 sem 2020), muitas variantes DCF já
   testadas nela (convergência 5a/10a, WACC peças, fade, ablações):
   o melhor da família carrega viés de seleção entre variantes.
   Spearman do fade (0,16) não supera o do controle (0,17): o ganho
   é de cauda/top10, não de ordenação geral.
5. Nada muda no paper: pelo critério padrão (maior excesso
   completo), o GB evoluído vigente segue ganhador. O fade entra
   como candidato a DCF puro de referência e como insumo possível
   (log do EV com fade) para teste futuro, se Rafael quiser.

## Arquivos

- `dcf_fade_10anos.py` — script documentado e reproduzível.
- `dcf_fade_10anos.csv` — resultado por variante (com retornos
  anuais e top10 por ano).
- `dcf_fade_10anos_previsoes.csv` — desconto e fatia terminal por
  empresa-ano.
- `dcf_fade_10anos.png` — curvas base 100 (log) anotadas com CAGR,
  exposição e custo, e barras da fatia terminal mediana.
- Fonte do desenho: https://moatscope.com/blog/modeling-fade-period-as-returns-normalize
