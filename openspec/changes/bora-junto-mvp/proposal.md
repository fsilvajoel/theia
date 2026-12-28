# Proposal

## Why

A Tehia passa a vender companhia para fazer as coisas, não organização. Lembrete, agenda e meta individual já existem em outros produtos, inclusive no Muse. O diferencial é um grupo pequeno, com começo e fim, que percebe quando a pessoa aparece, sem ver o que é só dela. Base: `docs/superpowers/specs/2026-12-27-bora-junto-design.md` (desenho aprovado pelo Joel) e os planos `docs/superpowers/plans/2026-12-27-bora-junto-1-conta-web.md` e `docs/superpowers/plans/2026-12-27-bora-junto-2-desafio.md` (já executados; ver o histórico do git).

Hoje a Tehia não tem login nem API para o portal, e as guildas medem a meta sobre todas as tarefas da pessoa, o que contraria a regra de que tarefa privada nunca sai para outra pessoa. Por isso o desafio entra como módulo próprio, com a web no centro.

## What Changes

- Conta da web: entrada só com e-mail, por link de uso único (15 minutos), sem senha. Primeiro acesso pede 18 anos ou mais, aceite do termo e apelido.
- Sessão web em cookie `HttpOnly`, `Secure` e `SameSite=Lax`, com validade de 30 dias e revogação em Conta.
- Meu espaço: tarefas privadas com selo "Só você vê". Concluir ou descartar uma tarefa é sempre privado.
- Dia ativo: quem concluiu tarefa privada tem o dia contado como ativo, sem ponto no desafio.
- Desafio: criar com assunto fechado (estudos, leitura, idiomas, projeto pessoal ou criação), duração de 7 ou 21 dias e data de início; convidar por link; entrar até o 3º dia; marcar o dia; reagir; ver placar, feed e total do grupo; sair, ser removido (o total do grupo não cai e a pessoa não perde os dias ativos), trocar o link, encerrar e entrar na próxima rodada sem link (404 se o link dela foi trocado).
- Desafio grátis uma vez por conta. Os seguintes são liberados pelo Joel, com comando de operação; até lá, entrar responde 409 `aguardando_liberacao`.
- Apagar conta: remove tudo, inclusive marcações, reações e sessões.
- Tudo atrás das flags `WEB_ATIVA` e `DESAFIOS_ATIVOS`, ambas `false` por padrão. Com a flag desligada, a API responde como antes.
- Textos do produto em `CLAUDE.md` e `openspec/config.yaml` atualizados para o novo posicionamento.

Entregas 0 e 1 do desenho, e entrega 2 (desafio) dos planos.

## Capabilities

### New Capabilities

- `conta-web`: entrada por e-mail, sessão, cadastro, Meu espaço com tarefas privadas, apagar conta.
- `desafios`: regras de ponto e dia ativo, desafio, convite, participação, marcações, placar, total do grupo, remoção, liberação e operação do teste.

### Modified Capabilities

Nenhuma. `openspec/specs/` ainda não tem capacidades consolidadas.

## Impact

- Módulos novos: `modulos/contas` e `modulos/desafios`, com `desafios` sem leitura de tarefa. O import-linter impõe essa fronteira.
- API: `apps/api/web`, montada só com `WEB_ATIVA`.
- Portal: telas de entrada, Início, Meu espaço, Conta e desafio em `portal/`.
- Banco: migrações `0025_contas_web` e `0026_desafios`. Tarefas podem nascer com origem `web`; conta da web não tem telefone.
- Configuração: variáveis `WEB_*`, `SMTP_*`, `EMAIL_REMETENTE` e `DESAFIOS_ATIVOS`, em `.env.example` e nos Compose.
- Privacidade: termo de uso e política revisados (e-mail, grupos, o que outros veem). Texto precisa de revisão jurídica antes de publicar.
- Textos: `CLAUDE.md` e `openspec/config.yaml`.
- Decisão de arquitetura: ADR 0029, em `docs/adrs/0029-entrar-na-web-por-link-de-email.md`.

## Fora do escopo

- "Bora junto" de 25 minutos, com sessão, relógio e pergunta final (entrega 3, plano próprio).
- Canais WhatsApp (comando DESAFIO, ligar WhatsApp por código, avisos) e ferramentas `ver_desafios` e `marcar_desafio` do Muse (entrega 4).
- Retrospectiva em imagem e cobrança automática, com desenho próprio depois do teste.
- Foto, texto livre, chat, vídeo ou voz em desafio.
- Desafio aberto a desconhecidos, lista pública de desafios e nome livre de desafio.
- Desafios de empresas e criadores, app nas lojas e assinatura.
- Melhorar captura, lembretes, agenda ou sorteio de tarefa.
- Qualquer coisa de crise. A guarda existente fica como está, sem ampliação.
- Ligar `GUILDAS_ATIVAS`. As guildas continuam desligadas, sem apagar código.
