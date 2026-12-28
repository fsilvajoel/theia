# Conector do Muse

O Muse (agente pessoal da Meta) pode ver e registrar o progresso da pessoa na Tehia. O Muse chama a Tehia; a Tehia não manda mensagem pelo Muse. Lembretes continuam no WhatsApp da Tehia.

Desenho e motivos: `openspec/changes/conector-muse-gamificacao/`. Repositório público: nada de endereço, token ou segredo real aqui.

## O que ele oferece

| Ferramenta | O que faz | Escopo |
|---|---|---|
| `ver_progresso` | Pontos, meta, concluídas e sequência de hoje | leitura |
| `proxima_acao` | No máximo uma tarefa pendente | leitura |
| `registrar_conclusao` | Marca a tarefa como feita e soma os pontos | escrita |
| `ver_guilda` | Resumo das guildas, só com dados da própria pessoa | leitura |
| `ver_desafios` | Placar por apelido, total e meta do grupo (quando visíveis) e frases de hoje e ontem | leitura |
| `marcar_desafio` | Marca hoje ou ontem num desafio; com mais de um possível, devolve as opções | escrita |

As duas últimas só existem com `DESAFIOS_ATIVOS=true`; aí a página de autorização também cita os desafios (versão de aceite `2026-12-28`). Quem autorizou antes não é desconectado e segue com as outras quatro: as de desafio só valem para vínculo com aceite `2026-12-28` ou posterior, conferido no servidor a cada chamada. Para liberá-las, conecte a Tehia de novo no Muse, com um código novo (`MUSE` no WhatsApp), e aceite o texto atualizado. O que vai para a Meta passa a incluir apelidos e pontos de quem participa dos desafios. Concluir tarefa nunca marca desafio.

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
3. Fluxo inteiro, do código à conclusão, sem Muse nem WhatsApp:

   ```bash
   uv run pytest tests/integracao/muse/test_end_to_end.py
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

## O que não está confirmado

Pesquisa de 27/12/2026. A documentação oficial trata do diretório, não do conector customizado.

- Relatos de terceiros coincidem em MCP por Streamable HTTP, registro dinâmico, cliente público e PKCE. Nada testado por nós no Muse.
- Endereço de retorno: relatos citam `https://agent.meta.ai/api/hatch/oauth/callback` e, um deles, `https://muse.ai/api/hatch/oauth/callback`.
- Se dá para criar conector customizado em conta do Brasil e usá-lo pelo WhatsApp.
- Se uma tarefa agendada do Muse consegue chamar o conector.
- Há relato de falha no fluxo OAuth em 13/12. Se acontecer conosco, a saída é o token pessoal (tarefa 7.2).

## Resultado do teste no Muse

A preencher na parte B: transporte, registro, versão do protocolo, cada ferramenta, repetição, `MUSE SAIR`, `APAGAR` e o que o Muse reescreveu ou inventou.
