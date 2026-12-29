# Conector do Muse

O Muse (agente pessoal da Meta) pode listar, criar, remover e remarcar tarefas, desfazer a última alteração, e ver e registrar o progresso da pessoa na Tehia. O Muse chama a Tehia; a Tehia não manda mensagem pelo Muse. Lembretes continuam no WhatsApp da Tehia.

Desenho e motivos: `openspec/changes/conector-muse-gamificacao/`. Repositório público: nada de endereço, token ou segredo real aqui.

## O que ele oferece

| Ferramenta | O que faz | Escopo |
|---|---|---|
| `ver_progresso` | Pontos, meta, concluídas e sequência de hoje | leitura |
| `proxima_acao` | No máximo uma tarefa pendente | leitura |
| `registrar_conclusao` | Marca a tarefa como feita e soma os pontos | escrita |
| `listar_tarefas` | Pendentes e concluídas hoje: texto, peso e horário | leitura |
| `criar_tarefa` | Anota uma tarefa (texto, peso e horário opcional) | escrita |
| `remover_tarefa` | Tira uma tarefa pendente da lista | escrita |
| `remarcar_tarefa` | Muda dia ou horário de uma tarefa pendente | escrita |
| `desfazer_alteracao` | Desfaz a última anotação, remoção ou remarcação (30 minutos) | escrita |
| `ver_guilda` | Resumo das guildas, só com dados da própria pessoa | leitura |
| `ver_desafios` | Placar por apelido, total e meta do grupo (quando visíveis) e frases de hoje e ontem | leitura |
| `marcar_desafio` | Marca hoje ou ontem num desafio; com mais de um possível, devolve as opções | escrita |

`criar_tarefa` segue as regras da web: até 120 caracteres, peso leve, média (padrão) ou crítica, no máximo 200 pendentes (o teto é um só para web e Muse) e horário só com `AVISOS_WEB_ATIVOS=true`, de agora em diante e em até um ano. A tarefa nasce como as do portal, então entra nos avisos do WhatsApp de quem os ligou. O texto vem pronto do Muse; nada passa por IA da Tehia.

### Remover, remarcar e desfazer

São o mesmo núcleo do "tira o X", do "muda pra tal hora" e do DESFAZ do WhatsApp, sem IA. O `task_id` vem de `listar_tarefas`; tarefa de outra pessoa responde como inexistente. Tarefa concluída não é removida nem remarcada, e nada muda em pontos, meta ou sequência.

- O diário de desfazer é um só por pessoa (30 minutos) para WhatsApp e Muse: `desfazer_alteracao` desfaz a última alteração, venha de onde vier, e o `DESFAZ` alcança o que o Muse fez. Descartar pelo portal não entra no diário. Se algo foi concluído depois, nada é desfeito.
- Repetir a mesma chamada não muda nada: a remoção responde que já estava fora, o mesmo horário não reinicia os toques e o segundo desfazer não acha o que desfazer.
- Remarcar segue a regra de horário da criação (`AVISOS_WEB_ATIVOS`, de agora a um ano).
- Lembretes: tarefa anotada pelo WhatsApp tem o job antigo cancelado e um novo agendado; tarefa do portal ou do Muse não ganha job, a varredura de avisos é quem lembra no horário novo, só para quem ligou os avisos. Removida, o toque agendado não sai.

### Aceite

Para criar, o aceite precisa ser de `2026-12-29` em diante; para remover, remarcar e desfazer, o que cita essas ações (`2026-12-29-tarefas` ou `2026-12-29-tarefas-desafios`). Quem autorizou antes continua conectado com o que já tinha; para ganhar o resto, conecte a Tehia de novo (código novo com `MUSE` no WhatsApp).

`ver_desafios` e `marcar_desafio` só existem com `DESAFIOS_ATIVOS=true`; aí a página de autorização também cita os desafios. Quem autorizou antes não é desconectado e segue com as demais: as de desafio só valem para vínculo com aceite que cite os desafios (`2026-12-28`, `2026-12-29-desafios` ou `2026-12-29-tarefas-desafios`), conferido no servidor a cada chamada. Para liberá-las, conecte a Tehia de novo no Muse, com um código novo (`MUSE` no WhatsApp), e aceite o texto atualizado. O que vai para a Meta passa a incluir apelidos e pontos de quem participa dos desafios. Concluir tarefa nunca marca desafio.

Com `SALAS_ATIVAS=true`, `ver_desafios` traz `session_url` em cada desafio em andamento: o link para entrar numa sessão de 25 minutos pela web (`{WEB_URL_BASE}/desafios/{id}/sala`). Nos demais casos é nulo. O link não diz se há alguém na sessão, nem quem.

## Variáveis

Desligado por padrão. Com `MUSE_ATIVO=true`, a API e o worker recusam subir se faltar URL ou segredo.

| Variável | Uso |
|---|---|
| `MUSE_ATIVO` | Liga o conector e o comando `MUSE` |
| `MUSE_URL_BASE` | Endereço público com HTTPS, sem caminho (`http` só em `localhost`) |
| `MUSE_SEGREDO` | 32 caracteres ou mais; `openssl rand -hex 32`. No Coolify, gerado sozinho (`SERVICE_PASSWORD_64_MUSE`). Igual na API e no worker. Trocar derruba todos os vínculos |
| `MUSE_OAUTH_REDIRECT_URIS` | Endereços de retorno aceitos, separados por vírgula, comparação exata. Vazia recusa todos |
| `MUSE_OAUTH_CLIENT_ID`, `MUSE_OAUTH_CLIENT_SECRET` | Só para cliente pré-registrado; o registro dinâmico não precisa |

## Teste local

1. Suba o Postgres e rode a migração (`uv run alembic upgrade heads`).
2. No ambiente: `MUSE_ATIVO=true`, `MUSE_URL_BASE=http://localhost:8000`, um `MUSE_SEGREDO` de teste e um endereço de retorno local.
3. Fluxo inteiro, da descoberta dos metadados à chamada das ferramentas, sem Muse nem WhatsApp (o segundo usa o cliente OAuth do SDK `mcp`):

   ```bash
   uv run pytest tests/integracao/muse/test_end_to_end.py tests/integracao/muse/test_sdk_client.py
   ```

4. Contra um servidor no ar, com um token de acesso:

   ```bash
   TEHIA_MUSE_URL=http://localhost:8000/muse/mcp TEHIA_MUSE_TOKEN=<token> uv run python scripts/muse_smoke.py
   ```

## Publicar

Produção: o dono executa ou aprova. O merge na `main` já publica a imagem; com a flag desligada, as rotas respondem 404.

1. Cadastrar as variáveis no Coolify, com `MUSE_ATIVO=false`.
2. Liberar no nginx só o conector (ver [checklist](deploy/checklist-coolify.md), seção 5).
3. Conferir de fora que tudo dá 404 e então ligar a flag na API e no worker.
4. Conferir de fora: `POST /muse/mcp` sem token dá 401 com `resource_metadata`; os dois metadados respondem; `/docs`, `/openapi.json` e `/webhook/evolution` seguem em 404.

## Ligar no Muse

1. No app do Muse, criar um conector customizado com o endereço `<MUSE_URL_BASE>/muse/mcp`.
2. Na primeira tentativa, o endereço de retorno pode ser recusado. O log da API mostra qual foi. Confira se é mesmo da Meta antes de colocar em `MUSE_OAUTH_REDIRECT_URIS`: quem estiver nessa lista pode receber acesso.
3. Mandar `MUSE` no WhatsApp da Tehia, digitar o código na página e aceitar.
4. Pedir ao Muse: "ver meu progresso na Tehia".

Desligar: `MUSE SAIR` (funciona até com a flag desligada). Para todos: `MUSE_ATIVO=false`.

## Se o Muse não conseguir ler os metadados (Cloudflare)

Conferido por leitura em 28/12: os dois metadados respondem 200 e `/muse/mcp` responde 401 para clientes comuns, mas a borda bloqueia alguns pelo `User-Agent`: erro 1010 (Browser Integrity Check) para bibliotecas como `Python-urllib`, e 403 "Your request was blocked" em `/muse/mcp` para robôs de IA. O `robots.txt` gerenciado pelo Cloudflare ainda proíbe `meta-externalagent`. No painel do Cloudflare:

1. Em Security → Events, filtrar pelos caminhos `/.well-known/` e `/muse/` e ver qual regra barrou o Muse (e com qual `User-Agent`).
2. Criar uma regra WAF personalizada com ação **Skip** para `starts_with(http.request.uri.path, "/.well-known/oauth-") or starts_with(http.request.uri.path, "/muse/")`, pulando Browser Integrity Check, Super Bot Fight Mode, regras gerenciadas e as demais regras.
3. Desligar "Block AI bots" (ou liberar os agentes da Meta em AI Crawl Control) e o `robots.txt` gerenciado. O Bot Fight Mode do plano grátis não aceita exceção: se estiver ligado, desligar.

## O que não está confirmado

Pesquisa de 27/12/2026. A documentação oficial trata do diretório, não do conector customizado.

- Relatos de terceiros coincidem em MCP por Streamable HTTP, registro dinâmico, cliente público e PKCE. Nada testado por nós no Muse.
- Endereço de retorno: relatos citam `https://agent.meta.ai/api/hatch/oauth/callback` e, um deles, `https://muse.ai/api/hatch/oauth/callback`.
- Se dá para criar conector customizado em conta do Brasil e usá-lo pelo WhatsApp.
- Se uma tarefa agendada do Muse consegue chamar o conector.
- Há relato de falha no fluxo OAuth em 13/12. Se acontecer conosco, a saída é o token pessoal (tarefa 7.2).

## Resultado do teste no Muse

A preencher na parte B: transporte, registro, versão do protocolo, cada ferramenta, repetição, `MUSE SAIR`, `APAGAR` e o que o Muse reescreveu ou inventou.
