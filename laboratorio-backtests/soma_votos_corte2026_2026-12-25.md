# Soma de votos no corte de abril de 2026 (25/12/2026)

Fecha a lacuna declarada em 24/12/2026: os quatro votantes que
não tinham seleção para 2026 (DCF puro, PSBe, Eleitas-60+DCF
OLS e checklist de qualidade) foram gerados a partir do painel
fundamentalista atual (`corte_2026_corrigido.csv`, 70 empresas,
DFP 2025), com as mesmas definições das rodadas anteriores, e
somados aos demais sete métodos. Pesquisa sem dinheiro real;
nenhuma troca executada no paper nem na ADVFN. É composição
vigente: o retorno de 2026 ainda é desconhecido, não é backtest.

## Validação da geração

Antes de votar, os quatro votantes foram recalculados para o
corte de 2025 e conferidos contra os valores gravados:
desconto DCF, desconto PSBe e desconto Eleitas-60+DCF OLS com
diferença máxima 0,00 nas 62 empresas; votos do checklist
idênticos nas 62. O GB desconto % de EV e o DY foram
reutilizados de `selecao_2026_corrigido.csv` (o top10 confere
nome a nome com a paper vigente) e a soma de ranks 16 confere
com a rodada de 24/12. Eleitas-60+DCF OLS treinado só nos
cortes anteriores a 2026 (2016-2025, 403 empresa-ano).

## Mais votadas (aparições no top10, de 11 métodos)

| Posição | Ação | Aparições | Soma de posições | Métodos em que entrou no top10 |
|---:|---|---:|---:|---|
| 1 | ALLD3 | 10 | 38,0 | GB desconto % EV, Eleitas-60+DCF OLS, DCF, PSBe, Bazin, earnings yield, menor EV/EBIT, Magic Formula, cadu 4, soma de ranks 16 |
| 2 | RIAA3 | 9 | 66,0 | GB desconto % EV, DCF, Bazin, earnings yield, menor EV/EBIT, checklist, Magic Formula, cadu 4, soma de ranks 16 |
| 3 | CSED3 | 7 | 135,0 | GB desconto % EV, DCF, earnings yield, menor EV/EBIT, Magic Formula, cadu 4, soma de ranks 16 |
| 4 | BEEF3 | 6 | 179,0 | Eleitas-60+DCF OLS, DCF, PSBe, earnings yield, menor EV/EBIT, Magic Formula |
| 5 | POSI3 | 6 | 182,0 | GB desconto % EV, Eleitas-60+DCF OLS, DCF, PSBe, earnings yield, menor EV/EBIT |
| 6 | MGLU3 | 6 | 242,0 | GB desconto % EV, Eleitas-60+DCF OLS, DCF, PSBe, earnings yield, menor EV/EBIT |
| 7 | POMO4 | 5 | 168,0 | DCF, Bazin, checklist, cadu 4, soma de ranks 16 |
| 8 | MYPK3 | 5 | 208,5 | Eleitas-60+DCF OLS, DCF, PSBe, earnings yield, menor EV/EBIT |
| 9 | GRND3 | 4 | 247,5 | Bazin, checklist, cadu 4, soma de ranks 16 |
| 10 | AUAU3 | 4 | 271,5 | GB desconto % EV, Eleitas-60+DCF OLS, earnings yield, menor EV/EBIT |
| 11 | PETR4 | 4 | 276,0 | Bazin, earnings yield, menor EV/EBIT, cadu 4 |
| 12 | TRIS3 | 4 | 295,0 | Bazin, checklist, cadu 4, soma de ranks 16 |

Desempate pela soma das posições, como na rodada de 24/12.

**Top5 por aparições:** ALLD3, RIAA3, CSED3, BEEF3, POSI3.

**Top10 por aparições:** ALLD3, RIAA3, CSED3, BEEF3, POSI3,
MGLU3, POMO4, MYPK3, GRND3, AUAU3.

Sensibilidade soma de posições (Borda), top10: ALLD3, RIAA3,
CSED3, POMO4, BEEF3, POSI3, TGMA3, MYPK3, LEVE3, ISAE4.

Leitura: ALLD3 só não entra no checklist (10 de 11; em 2022,
USIM5 foi a única unanimidade da série). Seis das dez mais
votadas também estão no top10 desconto % EV da paper (ALLD3,
RIAA3, CSED3, POSI3, MGLU3, AUAU3); o consenso trocaria
CASH3, LJQQ3, HAPV3 e TASA4 por BEEF3, POMO4, MYPK3 e GRND3.
O consenso de 2026 continua diluindo o seletor
mais forte, como no histórico: a votação é registro de
consenso, não recomendação de troca. Pelo critério de maior
excesso, o veredito de 24/12 não muda sem retorno observado.

## Top10 por método (corte 2026)

- GB desconto % EV: ALLD3, RIAA3, CASH3, LJQQ3, HAPV3, AUAU3,
  POSI3, CSED3, TASA4, MGLU3
- Eleitas-60+DCF OLS: ALLD3, HAPV3, MBRF3, RAPT4, MGLU3,
  MYPK3, BEEF3, LJQQ3, POSI3, AUAU3
- DCF puro: ALLD3, BEEF3, RIAA3, CSED3, MYPK3, POSI3, MGLU3,
  MOTV3, ESPA3, POMO4
- PSBe: RAIZ55, BEEF3, MYPK3, HAPV3, HBOR3, ALLD3, RAPT4,
  POSI3, CSNA3, MGLU3
- Bazin DY>=6%: ALLD3, RIAA3, GRND3, JSLG3, TRIS3, FIQE3,
  UNIP6, POMO4, BMOB3, PETR4
- Earnings yield: ALLD3, RIAA3, BEEF3, CSED3, AUAU3, MGLU3,
  POSI3, MYPK3, ESPA3, PETR4
- Menor EV/EBIT: idêntico ao earnings yield (mesmo ranking,
  duplicação declarada em 24/12)
- Checklist de qualidade: RANI3, KEPL3, TGMA3, POMO4, TRIS3,
  VIVA3, GRND3, RIAA3, LEVE3, CPFE3
- Magic Formula: ALLD3, BEEF3, RIAA3, CSED3, LEVE3, MOTV3,
  CPFE3, ISAE4, TGMA3, ALUP11
- Ranking cadu 4: ALLD3, RIAA3, GRND3, TRIS3, PETR4, POMO4,
  CSED3, HBOR3, SUZB3, ISAE4
- Soma de ranks 16: RIAA3, ALLD3, CSED3, TGMA3, POMO4, ISAE4,
  VIVA3, GRND3, ALUP11, TRIS3

## Limites declarados

Nove empresas do corte não têm histórico no painel corrigido
(ALLD3, POSI3, AUAU3, HAPV3, BMOB3, CASH3, JALL3, BRST3,
AURE3) e perdem por construção os três quesitos de histórico
do checklist; é por isso que ALLD3, mesmo com 8 votos, fica
fora do top10 do checklist. AUAU3 não tem DY gravado: inelegível
no Bazin e pior posição onde o DY entra (cadu e soma de ranks).
Duplicação algébrica mantida e declarada: earnings yield e
menor EV/EBIT são o mesmo ranking, e a soma de ranks 16 já
contém os indicadores baratos dos demais votantes. Universo da
lista atual, viés de sobrevivência.

Arquivos: `soma_votos_corte2026.py` (documentado, com a
validação de 2025), `soma_votos_corte2026.csv` (70 empresas),
`soma_votos_corte2026_top10_por_metodo.csv` e o corte 2026
acrescentado aos CSVs históricos
`soma_votos_metodos_fundamentalistas_votos.csv` e
`soma_votos_metodos_fundamentalistas_top10_por_metodo.csv`
(retorno de 2026 em branco, ainda desconhecido).
