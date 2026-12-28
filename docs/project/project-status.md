# Estado do projeto

Fonte única do status. Os outros documentos apontam para cá. Atualizar a cada entrega que entra na `main`.

## Resumo

- **Na `main` e em produção:** base do MVP (WhatsApp) o "Bora junto" nas três partes (PRs #43, #44 e #45) e as três ondas do "Juntos".
- **Publicado:** API, worker, Evolution, Postgres e Redis. O deploy roda sozinho a cada push na `main`.
- **Não publicado:** o portal web. A imagem é compilada, mas o contêiner só sobe com `COMPOSE_PROFILES=portal`.
- **Desligado:** as flags do "Bora junto" (web, desafios, salas, ligar WhatsApp, retrospectiva e cobrança) e `JOGO_UNICO_ATIVO`.

## Juntos

O app gira em torno de gamificação e grupo. [Desenho](../superpowers/specs/2026-12-28-juntos-design.md), em três ondas.

| Onda | O que entrega | Estado |
|---|---|---|
| 1 | WhatsApp e Muse falam de dias ativos e sequência; pontos, meta, guildas e cards antigos saem de cena | Pronta, atrás de `JOGO_UNICO_ATIVO` (desligada) |
| 2 | Tela inicial "Juntos": total e meta do grupo, pontos, quem está focando | Pronta no portal, que não está publicado |
| 3 | Aba "Meu jogo": dias ativos, sequência, marcos e histórico | Pronta no portal, que não está publicado |

## Bora junto

Desafios em grupo. A web é o centro; WhatsApp e Muse são canais. Tarefa privada não vale ponto, mas vale como dia ativo, e nunca é exposta. Assuntos públicos: estudos, leitura, idiomas, projeto pessoal e criação.

| Parte | O que entrega | Flags |
|---|---|---|
| 1 e 2 | Conta web por link de e-mail, desafios, convite, salas, ligação com o WhatsApp | `WEB_ATIVA`, `DESAFIOS_ATIVOS`, `SALAS_ATIVAS`, `LIGAR_WHATSAPP_ATIVO` |
| 3 | Retrospectiva em cartão e cobrança por Pix | `RETROSPECTIVA_ATIVA`, `COBRANCA_ATIVA` |

Guia de ativação: [bora-junto.md](../deploy/bora-junto.md).

### Telas do portal (sem endereço público ainda)

`/conheca`, `/entrar`, `/cadastro`, `/`, `/jogo`, `/espaco`, `/desafios/novo`, `/desafios/[id]`, `/desafios/[id]/sala`, `/convite/[token]`, `/conta`, `/avisos/desligar`, `/termo`.

## Última verificação (Juntos, três ondas)

- ruff, mypy e import-linter sem erros; 2.032 testes unitários e 418 de integração passando.
- Portal: typecheck, lint, testes e build sem erros.
- Navegador em 320, 360 e 1280 px, com API falsa na onda 3. Sem conferir: aparelho físico e leitor de tela.
- **Não testado:** Mercado Pago real, celular físico, Safari (Compartilhar), e-mail real, domínio com HTTPS e novidades no WhatsApp real.

## O que falta

Depende de decisão ou cadastro:

1. Confirmar o bot respondendo a um "FIZ" no WhatsApp.
2. Domínio do portal, serviço de e-mail, `WEB_CABECALHO_IP` e `COMPOSE_PROFILES=portal`.
3. Preencher os campos `[A PREENCHER]` do termo, com revisão jurídica.
4. Conta no Mercado Pago (pessoa física ou CNPJ), contador ou advogado, política de devolução, prazo de guarda e um Pix real de R$ 29,90.
5. Decidir se o preço aparece em `/conheca`.

Pendências menores de código, achadas em revisão:

- A tela "Juntos" trava também os desafios encerrados a cada atualização; pode ficar lenta com muito histórico.
- Devolução pendente não é acompanhada pelo worker.
- Texto e imagem do cartão são buscados em pedidos separados.
- Toda recusa do provedor de pagamento aparece como documento inválido (há log).
- Estornar uma cobrança divergente não reabre o desafio.

## O que existe no código

Tudo na `main`. "Flag" indica que o padrão do código é desligado. O valor em produção das flags anteriores ao "Bora junto", e quais chaves estão configuradas lá, **não foram conferidos**.

| Recurso | Flag | Falta ou ressalva |
|---|---|---|
| Webhook, fila, worker e healthcheck do worker | — | — |
| Cadastro pelo WhatsApp com consentimento, turma com vagas, fila e limite diário | — | O aceite do WhatsApp não cobre termo nem 18+ |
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

- **Monitor externo e heartbeat:** `HEARTBEAT_URL` é lida, mas nada a chama. Era requisito do go-live; produção subiu sem ele. Queda do worker pode passar sem aviso. Plano em [plano-monitoramento-logs.md](../deploy/plano-monitoramento-logs.md).
- **Backup:** não há nada no repositório (adiado pelo dono).
- **Limpeza de 30 dias das mensagens guardadas na Evolution** (decisão 6): não encontrada no código nem no Compose.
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
