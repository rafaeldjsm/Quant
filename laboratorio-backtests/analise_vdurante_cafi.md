# Análise do repositório vdurante/PenseRico-CAFI (30/12/2026)

Somente leitura pelo conector GitHub. Nada instalado, nada executado.

## Inventário

vdurante tem 10 repositórios públicos. O da extensão é
`PenseRico-CAFI`, criado em 28/01/2020, JavaScript, 0 estrelas,
0 forks, sem descrição. Contém um único arquivo,
`script.user.js`, 4.199 bytes, versão 0.8 do userscript.
Quatro commits, todos entre 28/01 e 03/02/2020, mensagens
"update". Sem README, sem licença, sem testes. Abandonado
desde fevereiro de 2020; o `updated_at` de 2024 é metadado
da conta, não commit.

## Segurança

- `@grant none` e `@match` restrito ao tópico da CAFI.
- Nenhuma requisição de rede no código: sem fetch, XHR,
  WebSocket, beacon ou carregamento externo. Não coleta,
  não exfiltra, não lê cookie nem storage.
- Usa o jQuery já carregado pela página do Discourse.
- Risco residual é o de qualquer userscript: roda no
  contexto da página logada e a fonte de atualização é o
  GreasyFork, fora do GitHub. O código auditado aqui é o
  do repositório; não confere byte a byte com o GreasyFork.
- Efeito colateral local: destrói parte do DOM ao contar
  (remove elementos que não sejam p, ul, br, li, ol e
  reescreve o innerHTML destacando tickers). Recarregar a
  página restaura. Não altera nada no servidor.

## Os dois bugs declarados, confirmados no código

1. Menção conta como voto: a regex `/(\w{3,4}\d{1,2})/gi`
   varre todo o texto do post. Qualquer padrão tipo ABCD1
   vira voto, inclusive em comentário, citação ou palavra
   comum com número. Pior: `\w` aceita dígito e underscore,
   então falsos positivos são mais amplos que ticker.
2. Ticker incompleto ignorado: sem dígito, sem match.
   ITUB não conta, como o autor declarou.

Bugs não declarados:

3. Corte arbitrário: se o post tem mais de 10 tickers
   únicos, mantém só os 8 primeiros na ordem do texto.
   Post de discussão longa vira voto truncado silencioso.
4. Fusão de classes com dupla contagem: `organizeVotes`
   soma os votos das classes na classe principal, mas não
   remove as linhas originais da saída. A tabela final
   lista a classe fundida e as classes separadas, somando
   duas vezes quem somar a coluna.
5. Último post do usuário substitui o anterior
   (personVotes decrementa e troca). Isso é correto para
   voto revisado, mas também faz um comentário posterior
   com ticker apagar o voto verdadeiro anterior.
6. Rolagem automática com temporizadores fixos de 10 a 15
   segundos; em tópico longo é lento e pode parar antes
   de carregar tudo se a altura estabilizar por engano.

Qualidades: deduplica ticker repetido no mesmo post,
destaca visualmente o que contou, saída em TSV pronta
para Excel, código curto e legível para auditar.

## Comparação com nosso parser de auditoria

Nosso `cafi_votos_parse.py` lê o tópico inteiro pela API
pública do Discourse, 5.597 posts, sem rolagem nem DOM,
e foi validado contra as composições oficiais publicadas:
7,44 de 8 acertos médios no top 8 desde nov/2018. Sofre
dos mesmos dois bugs em grau menor, porque também extrai
ticker de texto livre, mas tem validação externa e
histórico completo. A extensão conta só a partir do post
marcado, na sessão do usuário, sem validação.

## Veredito

Código honesto e seguro no que foi lido, coerente com o
post do autor, mas parado desde 2020, sem licença (uso e
modificação sem permissão formal, apesar do convite no
fórum) e com o bug de dupla contagem na fusão de classes.
Não vale aproveitar código; vale a ideia de conferência
visual lado a lado num mês corrente, se um dia quisermos
medir o erro dos dois parsers contra a contagem oficial.
