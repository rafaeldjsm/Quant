# Organização dos repositórios quant — 02/01/2027

Ordem de Rafael em 02/01/2027: subir tudo para o repositório,
podendo ser no aberto, do jeito que ficasse melhor organizado.
Material de terceiros sem licença clara e dados sensíveis
continuam no privado, declarados abaixo. Nada foi apagado.

## Auditoria (antes da subida)

- Laboratório local: 833 arquivos, cerca de 787 MB, dos quais
  cerca de 684 MB são caches brutos regeneráveis da CVM
  (zips DFP/ITR e pickles de preços).
- Quant (público), `laboratorio-backtests/`: 284 arquivos,
  10,8 MB. Todos os 281 arquivos locais correspondentes
  idênticos por hash de blob; nenhuma divergência.
- Quant2 (privado), `laboratorio-backtests/`: 389 arquivos,
  62,6 MB, incluindo bases grandes divididas em partes
  `.parteNN`. Todos os 363 arquivos locais correspondentes
  idênticos; nenhuma divergência.
- Faltavam nos dois: 209 arquivos locais, dominados por
  caches binários e imagens.
- Varredura de segredos nos textos do laboratório
  (chaves privadas, tokens GitHub/AWS, bearer, atribuições
  de api_key/secret/password/senha, credenciais em URL):
  zero ocorrências.

## O que subiu nesta rodada

Para o Quant público, em `laboratorio-backtests/`:
textos, código e dados próprios que faltavam — análises
SSRN/vdurante/skfolio, correlação e fronteira da top10,
descasamento (limiar, preço alinhado), trades CCI,
eventos PEAD, série TSMOM, previsões do modelo de retorno,
caches de preços em CSV e bases TTM
(`ttm_12meses_escores.csv`, `ttm_documentos.csv`,
`ttm_documentos_ttm.csv`). Arquivo acima do limite do
conector sobe dividido em `.parteNN` de até cerca de
900 KB; concatenar as partes na ordem restaura o arquivo
byte a byte. As partes privadas antigas das bases TTM
ficam como histórico, sem apagar.
e os CSVs extraídos dos caches CVM
(`ttm_cache/dfp_extraido_*.csv`, `ttm_cache/itr_extraido_*.csv`,
`resultados_magic/cvm_cache/dfp_extraido_*.csv`,
`mapa_tickers.csv`), que preservam a reprodutibilidade
sem os zips brutos.

Para o Quant2 privado, em `laboratorio-backtests/`:
`cafi_posts_cache.json` em partes `.parteNN` (5.597 posts de terceiros do fórum
Pense Rico, sem licença clara para republicação) e
`planilhas_valuation_inventario.json` (inventário de
planilhas de terceiro com identificadores do Drive).

## O que não sobe pela via do conector

- Imagens PNG (37 na raiz e demais), planilhas XLSX,
  NPZ e pickles: o conector só aceita texto UTF-8.
  Continuam no pacote datado local; os gráficos têm
  código e CSV ao lado no repositório.
- Zips brutos DFP/ITR da CVM (cerca de 684 MB com os
  pickles): fonte pública regenerável pelos scripts;
  os extraídos em CSV subiram.
- `__pycache__/` e `.pytest_cache/`: gerados, fora.
- Zip do pacote completo: binário grande, fica no chat,
  conforme a convenção; o manifesto do pacote sobe em
  texto.

## Regra daqui em diante

Próprio (texto, código, dados derivados) vai ao Quant
público em `laboratorio-backtests/`. Terceiro sem licença
clara, dado sensível e base bruta de terceiro vão ao
Quant2 privado. Atualizado sobe onde já estava, sem
duplicar entre os dois, salvo base grande que ganha
versão integral pública mantendo as partes privadas
como histórico.
