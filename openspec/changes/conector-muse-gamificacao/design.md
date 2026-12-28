# Design

## Context

- A API (FastAPI, `apps/api/composicao.py`) tem `health`, ranking (`/g/{token}`) e o webhook. O modelo de nginx para a produção libera só `/health` e `/g/` (`docs/deploy/checklist-coolify.md`; o deploy ainda não foi feito).
- Identidade é por `(canal, telefone)` na tabela `usuarios`. Não há vínculo de conta externa, token nem consentimento para terceiro.
- Pontos, meta, sequência, conclusão e guildas já existem como casos de uso. `ScoringReminderCompletion` (`apps/worker/pontos.py`) conclui, pontua, aplica resgate e devolve pontos e meta.

### O que se sabe do Muse

| Ponto | Situação |
|---|---|
| Conector ausente da lista pode ser criado como conector customizado, sem revisão da Meta; credenciais ficam no cofre do Muse | Visto só em trecho da ajuda oficial da Meta; página completa não lida |
| Conector submetido ao diretório: endpoint, autenticação (OAuth client credentials ou chave de API), escopos, ferramentas classificadas em Read, Write e Sensitive write | Documentação oficial em platform.muse.ai |
| Conector customizado fala MCP remoto por Streamable HTTP com OAuth | Relatos de terceiros coincidem (27/12); sem documentação oficial nem teste nosso. Há também relato de falha no fluxo OAuth hospedado em 13/12 |
| Registro do cliente | Relatos de terceiros: registro dinâmico, cliente público (`none`), PKCE S256, authorization code e refresh |
| URI de redirecionamento | Relatos de terceiros: `https://agent.meta.ai/api/hatch/oauth/callback` (vários) e `https://muse.ai/api/hatch/oauth/callback` (um) |
| Versão do protocolo, conector customizado no Brasil e dentro do WhatsApp, chave ou Bearer ponta a ponta, limites, reescrita das respostas | **Não confirmado** |

A especificação MCP vigente (2026-07-28) define stdio e Streamable HTTP. Para HTTP protegido: OAuth 2.1, metadados de recurso protegido (RFC 9728), metadados do servidor de autorização (RFC 8414 ou OIDC), PKCE, indicador de recurso (RFC 8707) e validação do público do token.

## Goals / Non-Goals

**Goals:** validar a gamificação no Muse com quatro ferramentas; nada exposto sem autenticação e vínculo; tudo testável localmente antes da API publicada.

**Non-Goals:** servir o diretório de conectores; alta disponibilidade; segunda réplica; API REST pública; tudo que o proposal lista como fora do escopo.

## Decisions

1. **Dentro da API existente.** O conector é um adaptador de entrada em `apps/api/muse/`, montado só com `MUSE_ATIVO=true`, chamando os casos de uso direto. Não é um `CanalPort` (não envia mensagens). Alternativa: serviço separado chamando uma API REST; descartada porque essa API não existe e seria mais um container.
2. **MCP Streamable HTTP sem estado**, em `<MUSE_URL_BASE>/muse/mcp`, com o SDK oficial `mcp`. Alternativa: JSON-RPC escrito à mão; só se o SDK não for compatível. Vistos no pacote 2.4.0: `streamable_http_app(stateless_http=...)`, `TransportSecuritySettings`, `AuthSettings`, `OAuthAuthorizationServerProvider`, registro dinâmico e revogação opcionais. Não foi vista publicação de Client ID Metadata Documents. Confirmado em 27/12 com o 2.4.1: convive com o FastAPI fixado no Python 3.13 (não no 3.14, por isso `requires-python` ficou `<3.14`), responde sem estado nas versões 2025-06-18 e 2025-11-25, devolve 401 com o endereço dos metadados e recusa host estranho. O SDK publica os metadados do servidor de autorização na raiz; como o emissor tem caminho (`/muse`), a rota com sufixo (`/.well-known/oauth-authorization-server/muse`) é nossa.
3. **A Tehia é o próprio servidor de autorização**, no mesmo processo. A única prova de identidade é um código pedido no WhatsApp: prova posse do telefone sem senha nem provedor externo. Código de 8 caracteres sem ambíguos, 10 minutos, uso único (consumo atômico), 5 tentativas por autorização. Como o atacante pode abrir autorizações novas, há também limite de erros por origem e global. A origem é o IP repassado pelo nginx, aceito só do proxy confiável; sem isso todos chegam com o IP do proxy. A página usa proteção contra envio forjado, proibição de moldura (`frame-ancestors 'none'`) e `Cache-Control: no-store`, e mostra o nome do cliente e o domínio para onde a autorização vai.
4. **Tokens opacos**, guardados como HMAC com `MUSE_SEGREDO`; acesso de até 1 h; renovação rotativa de 30 dias; escopos `gamification:read` e `gamification:write`; público fixo igual à URL do conector. Opaco em vez de JWT para revogar na hora.
5. **Registro do cliente.** Aceitar cliente pré-registrado (`MUSE_OAUTH_CLIENT_ID`, `MUSE_OAUTH_CLIENT_SECRET`) e registro dinâmico (RFC 7591, obsoleto na especificação, mas ainda o mais comum), com limite de taxa. Nos dois casos o URI de redirecionamento MUST estar na lista `MUSE_OAUTH_REDIRECT_URIS` (comparação exata; lista vazia recusa tudo). Sem a lista, qualquer um registraria um cliente próprio, mandaria o link da página verdadeira à vítima e receberia o token. O URI real do Muse é desconhecido: na parte B ele é anotado da primeira tentativa recusada, conferido e cadastrado. O teste real (parte B) decide o que fica; o que não for usado é desligado. Pela pesquisa de 27/12, o caminho principal é o registro dinâmico com cliente público; o segredo do pré-registrado é opcional. `/register` e `/token` são chamados pelos servidores da Meta, então o limite deles é global e folgado, não apertado por IP.
6. **Plano B de autenticação** (só se o teste real mostrar que o Muse não faz OAuth): a mesma página, depois do código e do aceite, mostra uma vez um token Bearer pessoal, que a pessoa cola no cofre do Muse. Continua sendo por pessoa, revogável e com expiração. Uma chave única compartilhada é proibida.
7. **Vínculo em módulo próprio** `modulos/muse` (tabelas de código, cliente, autorização e token), incluído nos contratos do import-linter. Toda tabela com dado da pessoa entra em `montar_apagar_dados`.
8. **Conclusão pelo mesmo caminho do "Fiz".** Numa transação: `registrar_resposta` (antes de concluir, pois só atualiza pendentes), `encerrar_toques` e `ScoringReminderCompletion.concluir`. Sem `registrar_resposta`, a tarefa lembrada contaria como ignorada no teto de lembretes. O fluxo do lembrete aplica "1"/"Fiz" à tarefa pendente lembrada por último (`lembrete_recente`), não à da pergunta: se a tarefa concluída pelo conector era essa, a pergunta de lembrete aberta MUST ser encerrada na mesma transação, senão a resposta atrasada no WhatsApp conclui outra tarefa. Atenção: `marcar_respondida` faz commit no repositório de perguntas; deve ser o último passo da transação (ou ganhar variante sem commit). A transação trava a linha de `usuarios` (`FOR SHARE`, como os cards), para não gravar durante um `APAGAR`.
9. **Consultas novas, pequenas:** leitura da sequência sem trava (hoje só há `travar`, que insere e bloqueia) e regra da próxima ação.
10. **Uso medido** pela tabela de eventos já existente (`EventosSQL`), para a métrica de voltar no 3º dia.
11. **Textos curtos e sem culpa** em `pt_br.toml`; as respostas trazem dados estruturados e uma frase pronta.
12. **Testável sem publicar:** fakes nos testes; localmente, `uvicorn` e um script de fumaça que lê `TEHIA_MUSE_URL` e `TEHIA_MUSE_TOKEN` do ambiente, o mesmo usado depois contra a URL publicada.

Variáveis (vazias não podem derrubar a subida com a flag desligada): `MUSE_ATIVO`, `MUSE_URL_BASE`, `MUSE_SEGREDO`, `MUSE_OAUTH_CLIENT_ID`, `MUSE_OAUTH_CLIENT_SECRET`, `MUSE_OAUTH_REDIRECT_URIS`. Entram em `.env.example` e nos serviços `api` e `worker` do Compose. Valores reais nunca vão para o git.

Rotas a liberar na publicação: `/muse/` e as duas rotas `/.well-known/oauth-*` do conector (o emissor é `<MUSE_URL_BASE>/muse`, para autorização, token, registro e revogação ficarem sob `/muse/`). Todo o resto segue em 404.

## Alternativas pesquisadas (27/12)

- FastMCP e Authlib: o servidor OAuth continuaria por nossa conta; sem ganho sobre o SDK oficial.
- Supabase Auth ou outro provedor de identidade: tokens e registro prontos, mas ainda exigem tela de consentimento e mapear o usuário deles ao telefone.
- Só Bearer colado no Muse: mais simples, porém o segredo passa pela pessoa. Fica como plano B (decisão 6).
- Gateway MCP, Zapier ou Composio: os dados passariam por mais um terceiro.
- API REST/OpenAPI: exigiria uma API nova e seria menos previsível.
- Mensagem proativa pelo Muse: nenhum meio oficial encontrado; lembretes seguem no bot.

## Risks / Trade-offs

- [Muse não aceitar MCP ou OAuth em conector customizado] → teste cedo na parte B; plano B da decisão 6; sem nenhum dos dois, o resultado do protótipo é "não vale" e a flag fica desligada.
- [Conector na mesma aplicação do webhook] → nginx libera só as rotas do conector; flag desliga sem deploy de código; `/docs` e `/openapi.json` seguem bloqueados.
- [Alguém pedir o código à vítima (phishing)] → aviso na mensagem e na página, validade curta, confirmação no WhatsApp a cada vínculo novo, `MUSE SAIR`.
- [Cliente OAuth malicioso levar a vítima à página verdadeira] → lista de URIs de redirecionamento permitidos (decisão 5).
- [Nome de guilda é texto livre de outra pessoa e chega ao agente do Muse, com risco de instrução injetada] → devolver só como dado, nunca dentro da frase pronta; decisão do dono se `ver_guilda` fica no protótipo.
- [Texto livre da tarefa pode conter dado de saúde e vai para a Meta] → aceite explícito e termo de uso atualizado; só uma tarefa por vez. Decisão do dono em aberto.
- [Registro dinâmico aberto] → só redirecionamento da lista permitida, limite de taxa, sem acesso a nada antes do código.
- [Limite de taxa em memória] → vale para um processo; suficiente no protótipo.
- [Muse reescrever o tom das respostas] → descrições e frases curtas; observar no teste real.

## Migration Plan

Migração só cria tabelas. Deploy com a flag desligada; liberar rotas no nginx; ligar a flag; testar 401; registrar o conector. Rollback: desligar `MUSE_ATIVO` (as tabelas podem ficar).

## Open Questions

Nenhuma muda a parte A, salvo se o dono decidir diferente dos padrões abaixo.

- "API publicada" foi entendida como a API da própria Tehia no ar com HTTPS.
- O dono aceita que o texto das tarefas vá para a Meta? Padrão: sim, com aceite explícito.
- Pessoa pausada pode usar? Padrão: sim (é ação dela, não mensagem proativa).
- Quem testa? Padrão: só o dono primeiro, depois quem for convidado do beta.
- Quem só usa o Muse não tem tarefas: criar tarefa pelo conector fica para depois do protótipo.
