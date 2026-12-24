# Notebooks_check — inventário, diagnóstico e plano de melhoria

Lista criada em 14/12/2026 no Google Drive,
25 notebooks. Análise feita sobre cópias baixadas em 14/12/2026: células,
imports, funções, títulos e erros salvos. Nenhum notebook original foi
alterado.

## Leitura geral

A lista não é aleatória: ela conta uma história. O núcleo é um **pipeline
fundamentalista** construído entre 2021 e 2025 — scraping de indicadores,
limpeza, seleção de variáveis e tentativa de explicar preço/retorno com
regressão. Em volta dele, três satélites: estatística/ML de estudo
(árvores, KNN, bootstrap, stepwise), utilitários de extração (PDF, B3,
dividendos) e rascunhos.

O problema central não é falta de código — são mais de 9 mil linhas somadas.
É **duplicação e ausência de conclusão registrada**: as mesmas funções de
stepwise aparecem em 5 notebooks; há dois `tabPdf` e dois `feature
selection`; quase nenhum notebook termina com "o que aprendi / o que vale".
A organização certa é promover poucos a âncoras, extrair o código repetido
para módulos e arquivar o resto com uma linha de justificativa.

## Grupo 1 — Pipeline fundamentalista (o núcleo)

| Notebook | Tamanho | O que é | Diagnóstico | Destino sugerido |
|---|---|---|---|---|
| `scrap23_fund.ipynb` | 164 células, 1.169 linhas | Scraping + EDA + seleção (Boruta, stepwise, XGBoost, LazyPredict) | O mais completo da geração 2023; mistura coleta, limpeza e modelagem | Âncora histórica; extrair coleta para módulo |
| `feature selection .ipynb` | 209 células, 2.014 linhas | Evolução 2025: Fundamentus/Status, merge, SHAP | Grande demais; 1 erro salvo; sem conclusão | Fundir com o próximo |
| `feature selection_ivest .ipynb` | 264 células, 2.977 linhas | Recomeço só com InvestSite ("Fundamentus e Status tinham muitos erros") | O maior; a decisão de trocar de fonte está registrada — raro e valioso | **Âncora principal** do tema |
| `dados_fundamentalistas_cvm.ipynb` | 53 células, 575 linhas, 0 markdown | Coleta CVM com janela móvel de 12 meses | Código forte, documentação zero; é a base point-in-time que usamos no backtest | **Âncora**; documentar e virar módulo |
| `Explorando_a_API_Fundamentus.ipynb` | 40 células, 40 linhas | Exploração da biblioteca `fundamentus` | Curto e didático | Manter como referência de API |
| `Copy of 20210217 - Webscraping...` | 90 células | Live de 2021, indicadores com BeautifulSoup | Origem de tudo; código datado, 1 erro salvo | Arquivar como origem |
| `alavancagemb3.ipynb` | 3 células, 85 linhas | Scraping Fundamentus focado em alavancagem | Recorte pequeno do pipeline | Arquivar/fundir |
| `note_rascunho_2026.ipynb` | 4 células, 2 erros salvos | Rascunho de ranking por indicadores | Rascunho quebrado | Arquivar |
| `dividendos_b3.ipynb` | 10 células, 82 linhas | API da B3 para proventos (base64) | Utilitário limpo e reutilizável | Virar função em módulo |
| `codigos_importantes_acoes.ipynb` | 9 células, 519 linhas | Coletânea: CVM, Selic/BCB, VaR paramétrico, volatilidade EWMA | Nome diz tudo: gaveta de códigos bons sem dono | Desmembrar em módulos |
| `Aprendendo_yf_TCD.ipynb` | 33 células, 44 linhas | Nivelamento yfinance | Estudo inicial | Arquivar |

**Melhoria estrutural do grupo:** o pipeline inteiro deveria virar três
módulos testados — `coleta_cvm.py`, `coleta_mercado.py` (B3/dividendos/
preços) e `selecao_variaveis.py` — com os notebooks virando apenas
consumidores. Hoje cada notebook recopia coleta e limpeza, e é por isso
que corrigir um erro exige caçar em cinco lugares. A lição metodológica
dos `feature selection` também precisa ser registrada: seleção de
variáveis com stepwise/Boruta sobre a mesma amostra usada para avaliar
infla o R²; o desenho honesto é seleção dentro do treino, avaliação fora
(ver `classificacao_sintetica_armadilhas.py` no laboratório).

## Grupo 2 — Estatística e ML de estudo

| Notebook | Tamanho | Diagnóstico | Destino |
|---|---|---|---|
| `Arvores_de_Decisao.ipynb` | 24 células, 15 markdown | Didático, bem estruturado | Manter; combina com o Handbook |
| `Analise_Best_Books_Ever_knn.ipynb` | 50 células, 323 linhas | KNN com pipeline de pré-processamento correto (imputação + escala) | **Âncora** de ML clássico |
| `bootstrap_jun25.ipynb` | 11 células, 146 linhas | IC por bootstrap e regressão; código dentro de markdown | Extrair código para células executáveis |
| `forward_backward__stepwise.ipynb` | 1 célula, 71 linhas | Só as funções de stepwise | Virar módulo `selecao_variaveis.py` |
| `strava_nov23_select_features.ipynb` | 61 células, 634 linhas | Seleção de variáveis aplicada a corrida/Strava | Âncora do tema esporte; mesmo módulo de seleção |
| `EDOs.ipynb` | 8 células, 24 linhas | Sympy/EDO, rascunho | Arquivar |
| `geral.ipynb` | 4 células | Otimização solta (scipy) | Arquivar |

## Grupo 3 — Aplicações e utilitários

| Notebook | Tamanho | Diagnóstico | Destino |
|---|---|---|---|
| `PanelData_Dash.ipynb` | 60 células, 192 linhas | Dashboard Panel/HoloViews de dados em painel | **Âncora** de visualização; atualizar libs |
| `dcf_aie.ipynb` | 12 células, 190 linhas | DCF com WACC e Monte Carlo (2026, o mais recente) | **Âncora**; ligar ao laboratório quant |
| `tabPdf.ipynb` | 136 células, 1.311 linhas | Extração de tabelas PDF (tabula/pdfplumber) + nomes/cargos Conab | Âncora de extração; separar parte Conab |
| `tabpdf.ipynb` | 15 células, 25 linhas | Teste camelot/tabula, 1 erro | Arquivar (duplicado menor) |
| `tentanto_livro_xp.ipynb` | 9 células, 167 linhas | Baixar livro HTML e converter em PDF | Utilitário; arquivar após uso |
| `estudos_jun26.ipynb` | 21 células, 127 linhas | Decorators, cache, pydantic | Manter como estudo de Python |
| `Introduction to ChatGPT.ipynb` | 4 células, 0 código | Só link do DataCamp | Arquivar |

## Plano de melhoria, em ordem

1. **Extrair o módulo de seleção de variáveis** (stepwise aparece em 5
   notebooks) com testes — ganho imediato, risco baixo.
2. **Documentar e modularizar `dados_fundamentalistas_cvm`** — é a peça
   que já provou valor no backtest point-in-time.
3. **Fechar os dois `feature selection`** com uma página de conclusão cada
   (o que foi selecionado, com que critério, o que não se sustenta fora
   da amostra) e eleger o `_ivest` como âncora única.
4. **Desmembrar `codigos_importantes_acoes`** em funções com dono.
5. **Arquivar 7 rascunhos/duplicados** com uma linha de motivo cada:
   EDOs, geral, Introduction to ChatGPT, tabpdf (menor),
   note_rascunho_2026, Aprendendo_yf_TCD, Copy of Webscraping (origem).
6. **Padrão para os âncoras restantes:** célula inicial com objetivo,
   fonte e data; célula final com conclusão e limitações. É o que falta
   em praticamente todos.

Âncoras finais sugeridas (7): feature selection_ivest,
dados_fundamentalistas_cvm, Analise_Best_Books_Ever_knn,
PanelData_Dash, dcf_aie, tabPdf, strava_nov23_select_features.

## Progresso

- 14/12/2026: passo 1 concluído. Módulo `selecao_variaveis.py` criado
  (forward, backward e bidirecional; critérios R² ajustado, AIC, BIC e
  CV-R²; histórico auditável), com 6 testes passando. Correções sobre o
  original: sem dependência de fórmula textual (nomes com espaço/acento
  funcionam), melhora estrita em vez de `>=`, backward não quebra ao
  esvaziar. Demonstração sintética (3 reais + 17 ruídos): R² ajustado
  selecionou as 3 reais + 3 ruídos; BIC e CV-R² selecionaram só as 3.
- 14/12/2026 (v2, a pedido): stepwise manual substituído pelo
  SequentialFeatureSelector do scikit-learn e todos os métodos dos
  notebooks viraram eleitores de um sistema de votos (SFS forward/backward,
  RFECV, SelectKBest-F, mutual info, LassoCV, Ridge, Boruta, RF permutação),
  com pesos e estabilidade bootstrap. 7 testes passando. Demonstração
  sintética: variáveis reais com 9/9, 9/9 e 8/9 votos; melhor ruído 4/9.
- 14/12/2026 (v3): eleitores MRMR e Probe (Feature-engine 1.9.4) e
  knockoffs (knockpy, FDR 10%) adicionados, cada um documentado no código
  com ideia, parâmetros de ajuste e modos de falha. Eleição sintética com
  12 eleitores: reais com 11/12, 11/12 e 9/12 votos; melhor ruído 5/12.
  Knockoffs não selecionaram nada com n=200 e p=20 — conservadorismo
  esperado do controle de FDR em amostra pequena, registrado no código.
- 14/12/2026: eleição do múltiplo em dados reais CVM point-in-time
  (eleicao_multiplo_cvm.py): alvo EBIT/EV, 399 empresa-ano 2019-2026,
  residualizado por setor e ano. Eleitas: div_liq_ebit 11/12 (relação
  em parte mecânica, dívida entra no EV), log_receita 10/12,
  log_liquidez 8/12, roe e mrg_ebit 7/12; roc só 3/12.
- 15/12/2026: dados_fundamentalistas_cvm modularizado
  (dados_fundamentalistas_cvm.py + 3 testes): download DFP/ITR,
  consolidação com escala de moeda corrigida, filtro consolidado vs
  individual, rolling 12m, último balanço, capital de giro.
- 16/12/2026: feature_selection_ivest_documentado.ipynb criado a partir
  da cópia do âncora, sem alterar o original no Drive: documentação da
  escolha EBIT/EV vs EV/EBIT/P/L no início e continuação executada ao
  final com sistema de votos, regressões com efeitos fixos e validação
  temporal (seleção em 2019-2022, teste em 2023-2026). Conclusão: eleição
  instável no tempo e generalização fraca (R2 de teste ~0,02 no top 5 do
  treino; ~0,07 com todas as candidatas em Ridge).
- 16/12/2026: backtest de valor intrínseco relativo
  (valor_intrinseco_backtest.py): walk-forward 2020-2025, top 10/20 por
  desconto estimado, benchmarks universo/BOVA11. Descoberta crítica:
  ações em milhares em parte da composição de capital da CVM (55
  empresa-ano corrigidas); resultados anteriores baseados nesse painel
  precisam ser refeitos. RF log(EV) top10 CAGR 30,5% vs universo 13,5%
  e BOVA11 16,9%, mas beta/volatilidade altos e forte concentração no
  rebote de 2020.
- 16/12/2026: correções de escala refeitas em toda a cadeia CVM:
  magic_backtest_cvm corrigido na fonte com teste; Fórmula Mágica,
  sensibilidade, média móvel, eleições do múltiplo/retorno, janelas/
  fator, notebook documentado e valor intrínseco reexecutados;
  comparação mesma régua em comparacao_valor_magic.py/.csv.

## Crescimento exponencial penalizado (16/12/2026)

A pedido registrado, `crescimento_exponencial.py` estima crescimento médio de receita e lucro por regressão de log(y) contra o tempo em 5 DFPs (4 intervalos), com versão penalizada que subtrai da inclinação a magnitude média das quedas anuais. Lucro negativo usa asinh. Testes em `test_crescimento_exponencial.py` (3 passando).

Resultados com as 4 variáveis novas (`cresc_receita_exp`, `cresc_receita_exp_pen`, `cresc_lucro_exp`, `cresc_lucro_exp_pen`):

- Eleição do múltiplo EBIT/EV (408 empresa-ano; painel menor por exigir histórico): crescimento de lucro exponencial 5/12 votos, penalizado 1/12; receita exponencial 2/12, penalizada 2/12. Topo segue ROE 10/12, dívida líquida/EBIT e liquidez 9/12.
- Eleição do retorno futuro: crescimento de lucro exponencial tem Spearman residualizado +0,099 (acima do earnings yield, +0,094), 4/12 votos e estabilidade 0,60; penalizado +0,077 e 0/12. Crescimento de receita é negativo (-0,037/-0,028).
- Valor intrínseco, ablação no mesmo painel top 10: adicionar crescimento eleva RF log(EV) de 24,1% para 28,5% de CAGR, OLS de 16,7% para 21,2%, yield Ridge de 17,7% para 22,4%; só gradient boosting piora (26,2% para 25,2%). Universo do painel com histórico: CAGR 14,5%; BOVA11 16,9%. RF sem 2020: 11,8%.
- Leitura: crescimento de lucro ajuda; penalidade por quedas, na forma atual (lambda=1), piora o sinal nas eleições. Testar penalidade mais suave é o próximo passo natural.

### Lambda da penalidade (16/12/2026)

`teste_lambda_penalidade.py` comparou lambda 0 / 0,25 / 0,5 / 1,0. Spearman residualizado do crescimento de lucro com excesso de retorno: +0,100 / +0,090 / +0,084 / +0,076; com o múltiplo: +0,273 / +0,273 / +0,265 / +0,252. No valor intrínseco top 10, RF fica em 28,5% para qualquer lambda entre 0,25 e 1,0 (26,0% sem penalidade, 24,1% sem crescimento). Penalidade não melhora o sinal univariado; lambda=0,25 virou o padrão da versão penalizada por preservar quase todo o sinal mantendo a punição conceitual à queda intermediária. Com exp + pen25 nas features, RF top 10 segue 28,5% (11,8% sem 2020), yield Ridge 21,6%.

## DCF com FCFF e WACC (16/12/2026)

`dcf_valor_intrinseco.py` (3 testes): NOPAT=EBIT*(1-34%) crescendo à taxa exponencial do lucro sem penalidade (limitada a [-5%,25%], fade em 5 anos até g terminal 4%), FCFF=NOPAT*(1-g/ROC), WACC por empresa com Ke=15% (Rf 10% + ERP 5%, beta 1), Kd pós-imposto 8%, pesos a mercado (mediano 12,5%). Desconto = (EV DCF - dívida líquida)/valor de mercado - 1.

Backtest 2020-2025, mesma régua: DCF top 10 CAGR 18,1% (5,7% sem 2020), excesso +3,6 p.p. vs universo (14,5%) e +1,3 vs BOVA11 (16,9%), Spearman desconto-retorno 0,170. Com penalidade lambda=0,25: 19,1% (7,4% sem 2020). Controle g=0: 13,7% — o crescimento estimado adiciona sinal. WACC +/-2 p.p.: 19,4% nos dois casos top 10, ranking sensível à premissa. Abaixo do RF de valor relativo (28,5%) e do earnings yield simples (20,8%), acima de Greenblatt (16,6%) na mesma régua.

## PSBe (17/12/2026)

Fórmula de fórum recuperada de `PSBe.ipynb`/`PSBe2.ipynb` (2021) e da planilha "Valuation / PSBe - Preço Sugerido pelo Balanço, Exponencial no lucro": Valor = PL + RL + RNO + (LL-RNO)*|ML|^(-k|ML|), k=7,65 original, k=7 na planilha. O termo exponencial é um múltiplo P/L implícito sobre o lucro operacional, com pico de ~16,6x em margem de 36,8% (1/e). Nos notebooks a otimização era feita k por correlação contemporânea com o valor de mercado (calibração, não previsão); k walk-forward aqui ficou entre 7,75 e 9,0.

Teste em `psbe_valor_intrinseco.py` (3 testes), mesma régua 2020-2025: PSBe k=7,65 top 10 CAGR 23,6% (5,4% sem 2020), excesso +9,0 p.p. vs universo e +6,7 vs BOVA11, Spearman 0,190; sem RNO (como na planilha) 24,7%, Spearman 0,202, excesso +7,9 vs BOVA11. Acima de earnings yield simples (20,8%) e DCF (18,1%), abaixo de RF/GB (28,5%/28,8%); beta ~1,9 contra o IBOV e resultado concentrado em 2020, como os demais.

## Variáveis do PSBe em modelos (18/12/2026)

`psbe_variaveis_modelos.py`: só as variáveis do PSBe (log patrimônio, log receita, asinh lucro, RNO/receita, margem líquida), alvo log valor de mercado, walk-forward 2020-2025, OLS/Ridge/RF/GB/MLP. Eleição de importância (12 eleitores): log receita 11/12, log patrimônio e asinh lucro 8/12, RNO/receita e multiplicador PSBe 7/12, margem líquida só 4/12. Permutação fora da amostra no RF: lucro 0,32, patrimônio 0,25, receita 0,14, margem ~0. Top 10: GB com variáveis cruas CAGR 28,3% (excesso +11,5 p.p. vs BOVA11, quase o GB completo de 28,8%); OLS cruas 25,6% com maior Spearman (0,206); MLP fraca (17,1%, drawdown anual -32,5%). Adicionar o termo exponencial/log PSBe como feature piorou quase todos: a lógica está nas variáveis-âncora de valor (patrimônio, receita, lucro), não na forma funcional do fórum.

## PCA no modelo de valor (18/12/2026)

`teste_pca_valor.py`: PCA 90% da variância (só no treino) antes de cada família, log(EV) completo. Lineares melhoram no período cheio (OLS 21,2%->23,7%, Ridge 15,5%->19,0% de CAGR top 10) mas pioram sem 2020; árvores desabam (RF 28,5%->13,9%, GB 28,8%->21,2%) porque a rotação destrói os cortes alinhados aos eixos; MLP continua ruim. Sem 2020, nenhum método fundamentalista além do RF sem PCA bateu o IBOV (+1,0 p.p.).

## EstrategioMes_aMes (18/12/2026)

Notebook de 7 células: blocos de 21 pregões em AGRO3, fica comprado no bloco seguinte se o retorno do bloco acelerou vs. o anterior (segunda derivada, não momentum), caixa a 0%, sem custos, 3 anos, um ativo. Teste em `backtest-lab/estrategia_mes_a_mes.py`, mesma régua 2019-hoje, 10 ações: aceleração CAGR 14,0%, drawdown -12,5%, excesso -6,3 p.p. vs B&H e +5,5 vs BOVA11, alfa ~0; momentum simples pior (10,8%). Sensibilidade à âncora dos blocos é o achado: deslocar o início em 0-20 pregões move o CAGR de 11,1% a 19,6% (mediana 14,5%) — sinal frágil à fase arbitrária. Em AGRO3 sozinha, 3,3%.
Ajustes v2 (`estrategia_mes_a_mes_v2.py`): mês civil CAGR 16,8%; blocos sobrepostos com posição fracionária 17,3%, Sharpe sobre caixa 0,71, drawdown -12,4%, excesso +8,8 p.p. vs BOVA11 — melhor variante e sem dependência de fase; aceleração como filtro sobre EMA 9/21 corta drawdown para -6,6% (civil) / -9,8% (sobreposto) com CAGR 13,9%/15,5%.

## Valuation_FCFF4 (18/12/2026)

Notebook de 88 células/2.486 linhas (2021): base CVM própria DFP+ITR, FCFF=NOPAT+D&A-dNCG-CAPEX, receita por regressão exponencial curve_fit, margens saneadas por Chauvenet, beta contábil+semi-beta CAPM+Hamada+ajuste de caixa, Ke build-up, perpetuidade 3%, erro de estimação do ajuste. Teste fiel simplificado em `valuation_fcff4_corrigido.py`: versão corrigida (fade, teto 15%) top10 CAGR 8,9% e top20 16,6%; versão fiel sem correção (sem fade, teto 50%) top10 20,8% e top20 18,0%, Spearman ~0,14. As correções de prudência custaram retorno nesta amostra concentrada no rebote.

## empresas_b3 (18/12/2026)

EDA de férias jul/2023, 90 células: Fundamentus+setores B3, outliers IQR/Chauvenet/Mahalanobis, ANOVA/MANOVA, VIF, PCA, clusters. Erros: '-' vira zero falso, classes duplicadas, vm/X_train/dfr indefinidos de sessão anterior, PCA e silhueta sem padronização consistente, k=2 arbitrário, ANOVA/MANOVA sem pressupostos com financeiras e outliers. Ideia latente testada em `empresas_b3_melhorado.py`: earnings yield percentil dentro do cluster k-means (k por silhueta, quase sempre 2, divisão por tamanho) top10 CAGR 19,2%, Spearman 0,093, pior que earnings yield puro 20,8%/0,191. Neutralizar por cluster destruiu sinal, como o fator tamanho/liquidez.
Ideia original registrado testada em `empresas_b3_cluster_vencedor.py`: clusterizar no corte, medir desempenho do cluster em 12m, no corte seguinte comprar as mais similares ao centroide vencedor. Resultado 2021-2025: top10 CAGR -3,5%, top20 -1,9%, contra universo 2,5% e BOVA11 10,8% no mesmo recorte. Perseguir o perfil vencedor é momentum de características e sofreu reversão em 4 dos 5 anos.
Cluster em dados antigos e janela 5a (`backtest-lab/cluster_antigo_5anos.py`, hipótese do perdedor pré-registrada no cabeçalho): cortes 2013-2019 existem, 25-48 empresas. Janela 1a carteiras 2014-2019: perdedor CAGR 5,0%, vencedor 8,0%, universo 8,1%, BOVA11 7,4% — hipótese do perdedor falhou fora da amostra. Janela 5a sobreposta: perdedor 18,3% a.a. vs universo 15,4%, vencedor 11,4%, mas inclui anos recentes que geraram a hipótese.

## backtest Previsao simulacao de preco de acoes (18/12/2026)

Monte Carlo GBM + bootstrap 22 dias em TIMS3 (mar/2021). Erros: amostra de ~35 pregões para drift, desalinhamento de 1 dia, escolha da melhor de 1.000 simulações por MAE, normalidade testada em preços lognormais simulados, bootstrap iid sem usar a amostra saneada, IC analítico misturando escalas de variância e taxa livre de risco americana, sem semente. Versão corrigida em `backtest-lab/previsao_simulacao_corrigida.py`: janela 252, 89 origens walk-forward, cobertura/PIT. GBM bem calibrado: cobertura 80% de 75-81%, 95% de 93%, PIT ~0,50. Bootstrap em blocos subestima largura.
Fundamentalista+técnico (`backtest-lab/fundamentalista_tecnico.py`): top10 GB log(EV) com exposição diária por aceleração sobreposta CAGR 19,2% DD -22,4% Sharpe 0,59; com EMA 22,2% DD -24,8% Sharpe 0,70; puro 29,0% DD -32,6% Sharpe 0,71. Filtro técnico reduz risco e retorno na mesma proporção, sem melhorar Sharpe; sem 2020 todos ~10,5-11,8%.
Correção: melhor técnico na régua comum era a classificação logística de entrada. Fundamentalista GB + logística: CAGR 25,7%, sem 2020 15,6%, vol 16,0%, Sharpe 0,91, drawdown -17,0% — melhora Sharpe, drawdown e resultado sem rebote contra o puro, ao custo de CAGR cheio menor.
Classificadores de entrada: logística usa 15 features técnicas; RF e GB também testados no BOVA11. GB como filtro das escolhas fundamentalistas: CAGR 14,1%, Sharpe 0,31, DD -27,4% — bem pior que logística, apesar de melhor no BOVA11 isolado, por turnover alto.
Cruzamento EMA + inclinação positiva da rápida (5d) sobre escolhas GB: melhor par dentro da amostra 21/50 CAGR 22,4% Sharpe 0,85 DD -14,2%, platô 9/50 e 12/50 quase iguais; walk-forward anual honesto CAGR 19,3% Sharpe 0,64 DD -14,5%. Abaixo da logística (Sharpe ~0,90), acima do EMA puro em risco.
Dimensionamento 20% por sinal positivo (máx. 5 posições, prioridade ranking GB): logística piora para Sharpe 0,59 DD -36% por concentração; EMA 9/21 CAGR 26,7% Sharpe 0,68; cruzamento+inclinação 9/50 CAGR 23,3% sem2020 12,3% Sharpe 0,66 DD -26,6% exposição 59%; aceleração fracionária escalada Sharpe 0,72 mas exposição só 31% e 9,3 posições pequenas, fora do espírito 20%; binária Sharpe 0,50. Concentrar em 20% aumenta risco vs 10% diversificado.
Cauda de canguru (Elder) nas escolhas GB, vaga 10%: sinal raro, carteira fica quase sempre em caixa, CAGR ~9-10% (caixa), retorno médio por trade +0,2% em 3d caindo com prazo, win rate ~41%. Com divergência MACD quase não opera. Não serve como filtro principal; no máximo gatilho de entrada.
VPL do DCF como variável: log_vpl_dcf correlaciona 0,80 com log_ev; adicionado ao modelo piora RF (28,5->24,8%) e GB (28,8->26,6%), melhora Ridge. Desconto_dcf direto melhora RF para 31,3% e GB 30,8%, mas contém preço no denominador, vazamento mecânico parcial, interpretar com cautela.
Eleitas >60% (eleição do múltiplo, 12 eleitores): roe, div_liq_ebit, log_liquidez, log_receita. Só elas: OLS 23,6% e Ridge 24,7% melhoram vs base 15; RF desaba para 10,5%; GB 23,3%. Com log_vpl_dcf: GB 28,7% empata base, OLS 28,7%. Nenhuma régua de corte tinha sido definida; eleição do retorno não teve variável >60%.
EV/EBIT dentro do setor por ROIC/ROE (ideia registrada): setores têm mediana de 3 empresas no universo, regressão instável; top10 CAGR 14-16%, excesso negativo vs BOVA11. Razoável em teoria, inviável com poucos pares por setor.
Clusters (10) em vez de setor, maior desconto EV/EBIT de cada: regressão ROIC+ROE CAGR 15,4% excesso -1,5pp vs BOVA; mediana 12,6%; só ROIC 9,6%. Melhor que setor em estabilidade, ainda abaixo dos modelos fundamentalistas.
Curiosidade pares descorrelacionados: 5 pares de menor correlação diária do ano anterior, CAGR 9,9%, sem2020 0,6%, excesso -7,0pp vs BOVA. Descorrelação passada não é sinal de retorno.
Checklist qualidade estilo Status Invest, 12 votos: top10 CAGR 12,6% sem2020 -0,5%, excesso -4,3pp vs BOVA; 9+ votos 9,9%; 10+ votos 0,7%. Qualidade sem desconto não gera excesso; mercado já precifica.
Transformações Box-Cox/potências e interações: não melhoram eleitas5 (linear 27,7-27,9% segue melhor); base15 todas potências+Ridge 26,8% melhora linear 24,6% mas abaixo GB. Produto x1*x2 = termo de interação.
Fica para estudar transformações Box-Cox/interações mais a fundo depois (18/12/2026), sem pressa; retomar quando for retomado.
Top20 com 10% por sinal até saldo: logística CAGR 23,5% Sharpe 0,63, pior que top10 10% (25,3%/0,90); ranks 11-20 diluem. Pura sem filtro 31,4% por deixar vencedores correrem sem rebalancear.
Fibonacci sistematizado: níveis placebo 30% e 55% rendem igual ou mais que 38,2/50/61,8; nada de especial nos números da sequência. Melhor Sharpe 0,68 no placebo 30%/60d, abaixo logística 0,90.
Preferência registrada (18/12/2026): quando perguntar "qual o melhor", comparar sempre pelo maior excesso. A carteira agradou que deixa vencedores correrem sem mexer enquanto o papel permanece, pela menor rotatividade e custos.
Paper trading combinado 18/12/2026: R$100 mil fictícios desde 21/12/2026, top10 GB corte abr/2026 + logística diária, resumo semanal.
