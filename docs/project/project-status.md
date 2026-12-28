# Estado do projeto

Fonte única do status. Os outros documentos apontam para cá. Atualizar a cada entrega que entra na `main`.

## Resumo

- **Na `main` e em produção:** base do MVP (WhatsApp), o "Bora junto", as três ondas do "Juntos", o código do monitor externo e a entrada provisória por e-mail e senha.
- **Portal publicado** em https://tehia.fsilvajoel.com.br, com web, desafios e salas ligados.
- **Entrada:** só a conta do dono, por e-mail e senha definidos no Coolify. Os demais cadastros abrem quando houver serviço de e-mail.
- **API no mesmo domínio:** `/health`, `/muse`, `/.well-known`, `/pagamentos` e `/g`. O webhook do WhatsApp não é público.
- **Ligado em produção:** `JOGO_UNICO_ATIVO`.
- **Desligado:** ligar WhatsApp, retrospectiva, cobrança, Muse e guildas.

## Conversa inteligente

[Desenho e trade-offs](../superpowers/specs/2026-12-28-conversa-inteligente-design.md). Fases 0 e 1 feitas, sem IA nova: "fiz 1 e 3", "já fiz o relatório", LISTA, "deixa pra lá", "e leite", pergunta na dúvida entre lembretes e conjunto de 69 conversas inventadas (64 passam; as demais dependem das fases 2 e 3). Fases 2 (núcleo de ações, "desfaz") e 3 (IA que interpreta) a fazer. O canal Muse não usa a IA de conversa.

## Juntos

O app gira em torno de gamificação e grupo. [Desenho](../superpowers/specs/2026-12-28-juntos-design.md), em três ondas.

| Onda | O que entrega | Estado |
|---|---|---|
| 1 | WhatsApp e Muse falam de dias ativos e sequência; pontos, meta, guildas e cards antigos saem de cena | Ligada em produção (`JOGO_UNICO_ATIVO`) |
| 2 | Tela inicial "Juntos": total e meta do grupo, pontos, quem está focando | Publicada no portal |
| 3 | Aba "Meu jogo": dias ativos, sequência, marcos e histórico | Publicada no portal |

## Recursos complementares

Camadas sobre o jogo único ([desenho](../superpowers/specs/2026-12-28-recursos-complementares-design.md)). Valem com `JOGO_UNICO_ATIVO`.

| Etapa | O que entrega | Estado |
|---|---|---|
| 1 | Peso visível e editável, pontos do dia só para a própria pessoa, sequência com coringa e resgate, resumo do fim do dia (ligado por padrão; depende de `FECHAMENTO_ATIVO`) | Em PR |
| 2 | Turma que continua entre desafios, com ranking em dias somados | Em PR |

Próximo passo registrado, ainda não feito: **meta diária**.

## Bora junto

Desafios em grupo. A web é o centro; WhatsApp e Muse são canais. Tarefa privada não vale ponto, mas vale como dia ativo, e nunca é exposta. Assuntos públicos: estudos, leitura, idiomas, projeto pessoal e criação.

| Parte | O que entrega | Flags |
|---|---|---|
| 1 e 2 | Conta web por link de e-mail, desafios, convite, salas, ligação com o WhatsApp | `WEB_ATIVA`, `DESAFIOS_ATIVOS`, `SALAS_ATIVAS`, `LIGAR_WHATSAPP_ATIVO` |
| 3 | Retrospectiva em cartão e cobrança por Pix | `RETROSPECTIVA_ATIVA`, `COBRANCA_ATIVA` |

Guia de ativação: [bora-junto.md](../deploy/bora-junto.md).

**Avisos da web** ([desenho](../superpowers/specs/2026-12-28-avisos-da-web-design.md)): horário opcional na tarefa do portal, resumo e lembrete no WhatsApp. Atrás de `AVISOS_WEB_ATIVOS` (desligada), que exige `LIGAR_WHATSAPP_ATIVO`; sem teste no WhatsApp real.

**Logs** (change `logs-json-seguros`): API, worker e migração em JSON com lista de campos permitidos, access log desligado, rotação nos Composes e evento de cada transcrição. A Evolution imprime cada mensagem com `console.log`; um preload em `NODE_OPTIONS` descarta isso. Falta conferir uma amostra depois do deploy (tarefas 1.8, 2.1 e 2.2).

### Telas do portal

`/conheca`, `/entrar`, `/cadastro`, `/`, `/jogo`, `/espaco`, `/desafios/novo`, `/desafios/[id]`, `/desafios/[id]/sala`, `/convite/[token]`, `/conta`, `/avisos/desligar`, `/termo`.

## Última verificação (Juntos, três ondas)

- ruff, mypy e import-linter sem erros; 2.032 testes unitários e 418 de integração passando.
- Portal: typecheck, lint, testes e build sem erros.
- Navegador em 320, 360 e 1280 px, com API falsa na onda 3. Sem conferir: aparelho físico e leitor de tela.
- **Não testado:** Mercado Pago real, celular físico, Safari (Compartilhar), e-mail real, domínio com HTTPS e novidades no WhatsApp real.

## O que falta

Depende de decisão ou cadastro:

1. Confirmar o bot respondendo a um "FIZ" no WhatsApp.
2. Serviço de e-mail (SMTP) para os demais entrarem; depois apagar `LOGIN_FIXO_EMAIL` e `LOGIN_FIXO_SENHA`.
3. Ativar o [monitor externo](../deploy/monitor-externo.md): bot no Telegram, checks e variáveis. Sem isso ninguém é avisado.
4. Preencher os campos `[A PREENCHER]` do termo, com revisão jurídica.
5. Conta no Mercado Pago (pessoa física ou CNPJ), contador ou advogado, política de devolução, prazo de guarda e um Pix real de R$ 29,90.
6. Decidir se o preço aparece em `/conheca`.

Pendências menores de código, achadas em revisão:

- Devolução pendente não é acompanhada pelo worker.
- Texto e imagem do cartão são buscados em pedidos separados.
- Toda recusa do provedor de pagamento aparece como documento inválido (há log).
- Estornar uma cobrança divergente não reabre o desafio.

## Correções recentes

- **Conexões com o banco:** a fila abre um pool uma vez por processo; no worker ela usa o pool do próprio worker. O SQLAlchemy tem teto (`BANCO_POOL_TAMANHO` 2 e `BANCO_POOL_EXCEDENTE` 1). Teto somado: API 4 (5 com `ADMIN_API_TOKEN`) e worker 7. Falha do banco ao enfileirar vira 503.
- **"Fiz 1" e "feito 1":** mostram a lista e pedem o número; com a lista já na tela, marcam o número.

## O que existe no código

Tudo na `main`. "Flag" indica que o padrão do código é desligado. O valor em produção das flags anteriores ao "Bora junto", e quais chaves estão configuradas lá, **não foram conferidos**.

| Recurso | Flag | Falta ou ressalva |
|---|---|---|
| Webhook, fila, worker e healthcheck do worker | — | — |
| Cadastro pelo WhatsApp com consentimento, turma com vagas, fila e limite diário | — | — |
| Promoção da fila quando abre vaga | — | **Não ligada**: nada chama `PromoverNaTurmaCasoDeUso`; sem aviso |
| Captura por texto, áudio e encaminhada | — | Precisa das chaves de IA e transcrição; teste real de áudio e encaminhada sem registro |
| Comandos (AJUDA, PAUSAR, VOLTAR, APAGAR, peso) e concluir sem lembrete | — | — |
| Lembrete de 3 toques, teto e recuperação de atrasados | — | Teto e recuperação dependem de duas variáveis |
| Check-in da manhã, pontos e meta | — | Meta no fim do onboarding não feita |
| Fechamento do dia e resumo | `FECHAMENTO_ATIVO` | — |
| Bateria do dia | `BATERIA_ATIVA` + `BATERIA_ENCERRAMENTO` | Sugestão de atividades não feita |
| Cards dos dias 7 e 21 | `CARDS_ATIVOS` + `FECHAMENTO_ATIVO` | — |
| Cutucada de convite | `CUTUCADA_ATIVA` | — |
| Guildas, ranking e página `/g/{token}` | `GUILDAS_ATIVAS` | Página não testada no celular |
| Enquete do WhatsApp | `ENQUETE_ATIVA` | Voto real não confirmado |
| Roteamento por IA | `ROTEAMENTO_IA_ATIVO` | — |
| API administrativa da cadeia de IA | `ADMIN_API_TOKEN` | O token não é repassado explicitamente no Compose de produção |
| Conector do Muse ([guia](../conector-muse.md)) | `MUSE_ATIVO` | Change com tarefas abertas |
| Bora junto (web) | ver tabela acima | — |
| Demonstração ([roteiro](roteiro-demo.md)) | `DEMO_ATIVA` | Sem ensaio cronometrado |
| Guarda de crise por palavras | — | Existe e fica como está; crise fora do MVP |

## Pendências técnicas e riscos

- **Monitor externo e heartbeat:** código na `main` ([guia](../deploy/monitor-externo.md)), ainda não ativado: sem as variáveis e os checks, a queda do bot passa sem aviso.
- **Checagens de fila e saldo de IA:** código pronto, também só ativa com `MONITOR_LEMBRETES_URL`, `MONITOR_IA_URL` e os checks.
- **Backup:** não há nada no repositório (adiado pelo dono).
- **Limpeza de 30 dias das mensagens guardadas na Evolution** (decisão 6): código pronto, desligado até o dono ativar (`EVOLUTION_LIMPEZA_ATIVA`, [checklist](../deploy/checklist-coolify.md), seção 4.2). RLS em todas as tabelas entra pela migração `0036_rls`.
- **Tarefa criada na web não gera lembrete:** decisão de produto em aberto.
- **Contas web e WhatsApp são separadas** enquanto `LIGAR_WHATSAPP_ATIVO` estiver desligada.
- **Mensagem sem job:** se o enfileiramento falha, ela fica em `mensagens_pendentes` e só volta à fila se a Evolution reenviar o webhook; depois de 24 h é apagada.
- **Contêiner da aplicação** roda como root (`Dockerfile` sem `USER`).
- **Termo e privacidade:** [rascunho](../legal/termo-de-uso.md) sem revisão jurídica.
- **WhatsApp não oficial** (banimento derruba o canal) e **servidor em casa** (queda de luz ou internet; lembretes são recuperados até 2 h).

## Deploy

`verificar` verde na `main` dispara `deploy.yml`: publica `theia-api` e `theia-portal` no GHCR e aciona o Coolify, que sobe `docker-compose.prod.yml` (migração `alembic upgrade heads` na subida). O banco do app é externo (`DATABASE_URL`). Passos, variáveis e rollback: [checklist](../deploy/checklist-coolify.md). Os cards `openspec/changes/deploy-*` continuam com as caixas quase todas desmarcadas, embora parte já esteja feita.

## Escopo e decisões

- MVP gratuito, sem oferta nem planos. A cobrança por Pix do Bora junto existe no código, desligada. Métrica: voltar no 3º dia.
- Crise fora do MVP. A branch `router/a-crise-lembrete-integracao` não deve ser mesclada.
- Decisões de produto: [desafio-21-dias.md](desafio-21-dias.md) (D1 a D9) e [decisoes-onda-6.md](decisoes-onda-6.md). Técnicas: [docs/adrs/](../adrs/). Especificações e tarefas: `openspec/`.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status; os outros apontam para cá.
- Sem datas em cronograma: usar ondas e ordem.
