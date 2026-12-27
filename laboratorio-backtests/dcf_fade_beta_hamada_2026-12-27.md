# DCF fade 6–15 com WACC só-beta (beta setorial Hamada) — 27/12/2026

Pedido de Rafael: fazer o que a literatura recomenda (Damodaran,
Alexandre Póvoa) — beta setorial Hamada — na variante que faltava:
fade de dez anos (anos 6–15) com WACC só-beta, sem o Kd contábil da
despesa financeira. Pesquisa sem dinheiro real; paper não alterado.

## De onde vem o beta aqui (medido, não referência externa)

Não é tabela do Damodaran: é **medido no próprio universo**, em
`dcf_wacc_empresa.py`, em quatro passos por corte anual:

1. Beta de mercado de cada papel contra o BOVA11, retornos diários
   ajustados dos 504 pregões anteriores ao corte de 15/abril
   (mínimo 250 pares). Mediana nos cortes 2020–2025: 0,92.
2. Desalavancagem por Hamada com o D/E a mercado da própria empresa
   e alíquota efetiva: beta desalavancado, mediana 0,60, clip
   [0,2; 1,8].
3. **Mediana setorial** do beta desalavancado no ano (mínimo 3
   empresas, senão mediana geral): mediana 0,60. É aqui que entra
   o "setorial": o risco operacional é o do setor, não o do papel.
4. Realavancagem pela estrutura da empresa: beta Hamada final,
   mediana 0,88 (p10 0,61, p90 1,60), clip [0,3; 2,5].
   Ke = 10% + beta × 5% (mediana 14,4%); WACC só-beta com Kd
   presumido 8% pós-imposto e pesos a mercado: mediana 12,1%,
   contra 12,5% do WACC atual (Ke fixo 15%).

## Premissas

Régua idêntica a 26–27/12: walk-forward cortes abril 2020–2025
(n 35–62/ano), top10 equiponderado por desconto equity, exposição
total sem caixa, custo 25 bps sobre o giro, sem IR, CAGR
geométrico. BOVA11 16,88% completo / 10,78% sem 2020; universo
equiponderado 14,70% / 2,64%. Fade: g e ROC constantes anos 1–5,
linha reta anos 6–15 até g=4% e ROC=WACC, Gordon ano 16.
Comparadores reproduzidos bateram os registrados (fade atual
22,69%/11,57%; fade completo 15,10%/9,13%; só-beta sem fade
20,88%/8,67%; GB 31,40%/10,54%).

## Resultados (CAGR geométrico, líquido de 25 bps)

| Modelo | CAGR | Sem 2020 | Exc. BOVA11 | Exc. s/2020 | Exc. universo | Exc. univ. s/2020 | Beta | Vol | DD anual | Spearman | Fatia terminal univ./top10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Fade 6–15 só-beta Hamada** | **21,48%** | **10,11%** | **+4,60** | **−0,66** | +6,78 | +7,47 | 1,35 | 41,0% | −8,7% | 0,16 | 51% / 58% |
| Fade 6–15 WACC atual | 22,69% | 11,57% | +5,81 | +0,80 | +7,99 | +8,93 | 1,40 | 42,2% | −12,7% | 0,16 | 48% / 59% |
| Fade 6–15 WACC completo | 15,10% | 9,13% | −1,77 | −1,65 | +0,41 | +6,49 | 0,93 | 26,4% | −11,7% | 0,12 | 43% / 55% |
| Só-beta Hamada sem fade | 20,88% | 8,67% | +4,01 | −2,11 | +6,19 | +6,03 | 1,46 | 45,0% | −11,5% | 0,18 | 78% / 80% |
| GB evoluído vigente log(EV) | 31,40% | 10,54% | +14,52 | −0,23 | +16,70 | +7,90 | 2,18 | 83,5% | −4,8% | 0,18 | — |

Retornos anuais fade só-beta: 2020 +98,54%, 2021 −1,57%,
2022 −7,22%, 2023 +24,87%, 2024 −3,13%, 2025 +46,55%. Giro médio
1,24×/ano, Sharpe sobre caixa ilustrativo 10%: 0,40. Top10 2025:
ANIM3, EGIE3, FIQE3, KEPL3, MOTV3, LEVE3, POMO4, SMTO3, MYPK3,
JSLG3 (completo no CSV).

## Leitura

1. **A combinação da literatura não venceu nesta amostra.** Fade +
   beta Hamada (21,48%/10,11%) ficou abaixo do fade com WACC atual
   genérico (22,69%/11,57%) nos dois recortes: −1,21 p.p. completo
   e −1,46 p.p. sem 2020. Sem 2020, só o fade atual continua acima
   do BOVA11 (+0,80); o só-beta fica −0,66.
2. Mas o fade ajudou o só-beta: contra só-beta sem fade, +0,60 p.p.
   completo e +1,44 p.p. sem 2020, com drawdown anual melhor
   (−8,7% contra −11,5%) e fatia terminal de 78% para 51%.
   E ficou muito acima do fade WACC completo (15,10%/9,13%),
   confirmando que a peça que derruba o completo é o Kd contábil,
   não o beta.
3. Por que o beta não repetiu o ganho de 26/12? Naquela rodada o
   beta melhorou o DCF vigente (19,35%→20,88%). Com fade, o Ke
   específico muda também o ROIC terminal (=WACC) e o desconto de
   15 anos: empresa de beta alto ganha WACC alto, terminal menor e
   desconto maior — o efeito líquido no ranking foi negativo aqui.
   Spearman igual (0,16): diferença é de cauda/top10, não ordenação.
4. **Veredito pelo maior excesso (critério padrão, completo vs
   BOVA11): nada troca.** GB vigente 31,40% (+14,52) segue ganhador;
   melhor DCF puro continua o fade WACC atual (22,69%, +5,81).
   Fade só-beta entra como segundo DCF, conceitualmente o mais
   defensável, sem adoção e sem mexer no paper.
5. Ressalvas: 6 cortes, muitas variantes na mesma amostra (viés de
   seleção entre variantes), beta medido com ruído de papel ilíquido
   atenuado pela mediana setorial, Rf/prêmio fixos (10%/5%), Kd
   presumido. Beta individual por empresa continua não rodado —
   e a literatura recomenda contra ele, pelo ruído.

## Arquivos

- `dcf_fade_beta_hamada.py` / `.csv` / `_previsoes.csv` / `.png`
  (curvas base 100 log anotadas, exposição e custo declarados).
