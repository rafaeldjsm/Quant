# Como corrigi preço x ações — passo a passo

Rafael, você disse que esse foi justamente o ponto que travou suas
análises anteriores. A ideia central é simples: **preço e número de
ações precisam estar na mesma data e na mesma unidade**. No painel,
não estavam.

## 1. O nó

O número de ações vinha da CVM, contemporâneo ao corte: quantas ações
existiam naquele ano. Já o preço vinha do yfinance, cujo `Close` é
retroajustado por splits e bonificações posteriores. Ou seja, o preço
antigo já vinha dividido pelos desdobramentos que ainda nem tinham
acontecido na data do corte.

Multiplicar os dois mistura duas épocas:

```text
valor de mercado errado = preço de hoje em escala pós-split
                        x ações da época, pré-split
```

O resultado subestima o valor de mercado antigo pelo fator dos splits
posteriores. Em grupamento acontece o inverso: superestima.

## 2. Exemplo concreto: CPLE3 no corte de 2017

Dados da auditoria (`auditoria_painel_preco_acoes.csv`):

- Preço no painel: R$ 2,399
- Ações na época: 286.517.408
- Split posterior: x10 em 12/03/2021

Conta original:

```text
2,399 x 286.517.408 = R$ 687,4 milhões
```

Mas em 2017 a ação ainda não tinha desdobrado. O preço que um
investidor via no pregão era dez vezes maior:

```text
preço contemporâneo = 2,399 x 10 = R$ 23,99
valor de mercado    = 23,99 x 286.517.408 = R$ 6,87 bilhões
```

Só essa linha estava subestimada por um fator 10. O mesmo padrão
aparece em RIAA3 2018 (preço R$ 17,66, split posterior x8, preço
contemporâneo R$ 141,31) e em 131 das 133 linhas afetadas, todas com
fator verificável na lista de splits do próprio yfinance.

## 3. A fórmula da correção

Para cada linha do painel:

```text
fator = produto dos splits posteriores à data do corte
preço contemporâneo = preço do yfinance x fator
```

Em pseudocódigo:

```python
# splits: lista de (data, fator) do ticker, ex. [(2021-03-12, 10.0)]
fator = produto(f for data, f in splits if data > data_do_corte)
preco_contemporaneo = preco_yfinance * fator
valor_mercado = preco_contemporaneo * acoes_da_epoca
```

Equivale a manter o preço e multiplicar as ações pelo mesmo fator.
Escolhi corrigir o preço porque as ações da CVM conferem com o LPA
(lucro por ação) na razão ~1,00 onde há LPA positivo: o lado certo da
conta era o das ações.

## 4. Os três casos especiais

**Units.** TAEE11 e ALUP11 são 1 ON + 2 PN; KLBN11 é 1 ON + 4 PN. O
preço da unit era multiplicado pelo total de ações, superestimando o
valor por 3x ou 5x. Correção: dividir o preço da unit pela
composição (aproximação ON ≈ PN, declarada). Exemplo TAEE11 2021:
R$ 39,23 / 3 = R$ 13,08 por ação.

**Grupamento.** ESPA3 teve grupamento 10:1 em junho de 2026, que
retroajustou o preço de abril do corte de 2026 para cima. Fator 0,1:
o preço contemporâneo é um décimo do exibido. É o mesmo mecanismo,
com fator menor que 1.

**Emenda sem split declarado.** UGPA3 tem um trecho anterior a
junho/2021 escalado por ~1/2,1933 além do split 2:1 de 2019, sem
evento declarado que explique. Aí o fator é empírico: o preço
corrigido de abril/2016 fica R$ 73,67, contra ~R$ 72,42 em fonte
externa da época. Confiança média, e a sensibilidade é grande: só o
tratamento dessas 2 linhas move o CAGR do GB base entre 25,25% e
29,31%. É fragilidade de amostra pequena, não precisão do fator.

## 5. Como conferi que a correção faz sentido

- O número de ações confere com o LPA (razão ~1,00), então ele não
  era o lado errado.
- VM/receita mediano do painel sobe de 1,03 para 1,20 e o percentil
  90 cai de 3,63 para 3,19: menos empresas absurdamente baratas ou
  caras por erro de escala.
- No corte de 2026, as 3 units saem do topo de VM/receita.
- Replicando o painel original, a cadeia reproduz os números antigos
  do placar (GB 28,84% etc.), então a diferença vem da correção, não
  de mudança de código.

## 6. Receita para as suas análises antigas

Se você travou nisso antes, provavelmente foi aqui: qualquer fonte de
preço ajustado (yfinance, e a maioria das APIs) entrega preço em
escala de hoje. Para valor de mercado histórico há dois caminhos
consistentes, e só dois:

1. **Preço contemporâneo x ações da época** (o que fiz): desfazer o
   retroajuste multiplicando pelos splits posteriores.
2. **Preço ajustado x ações ajustadas**: multiplicar as ações da
   época pelos splits posteriores, mantendo o preço como veio.

O erro é misturar: preço ajustado com ações da época, ou preço da
época com ações de hoje. E units pedem sempre a divisão pela
composição antes de multiplicar pelo total de ações.

Limites declarados: aproximação ON ≈ PN nas units, fator empírico na
UGPA3, e a correção trata de splits/bonificações; proventos em
dinheiro não entram no `Close` com `auto_adjust=False`, então não
precisavam de tratamento aqui.

Arquivos: `auditoria_painel_preco_acoes.py/.csv` (linha a linha, com
fator e confiança), `auditoria_painel_splits_yfinance.csv` e o
relatório `auditoria_painel_preco_acoes_2026-12-21.md`, todos em
`backtest-lab/`.
