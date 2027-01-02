# Estado do projeto

Fonte única do status. Os outros documentos apontam para cá. Atualizar a cada entrega que entra na `main`.

## Resumo

- **No ar:** WhatsApp (cadastro, captura, comandos, lembretes, conversa fases 0 a 2; a IA que interpreta está pronta e desligada), jogo (dias ativos, peso, coringa e resgate, turma com ranking), portal com desafios e salas, conector do Muse ligado, com listar, criar, remover, remarcar e desfazer tarefas (sem teste real), deploy automático e logs sem dado pessoal. Banco na migração `0043_resumo_horario`.
- **Construído:** 79% do escopo listado abaixo. **Em uso:** 41%.
- **Portal:** https://tehia.fsilvajoel.com.br
- **Entrada:** conta do dono por e-mail e senha definidos no Coolify. Contas de teste extras por `LOGIN_CONTAS_TESTE` (vazia por padrão; [roteiro com 2+ pessoas](../deploy/teste-com-varias-pessoas.md)). O SMTP está preenchido; o envio real do link ainda não foi confirmado (localmente o fluxo funciona de ponta a ponta).
- **Ligado em produção:** `JOGO_UNICO_ATIVO`, `WEB_ATIVA`, `DESAFIOS_ATIVOS`, `SALAS_ATIVAS`, `MUSE_ATIVO`.

## Escopo e andamento

Cada item pesa o mesmo. **No ar:** em produção e ligado. **Desligado:** código pronto, falta ligar ou configurar. **Parcial:** falta parte ou teste real. **Construído** = no ar + desligado + metade dos parciais. "No ar" não quer dizer testado com usuário real.

| Área | Itens | No ar | Desligado | Parcial | A fazer | Construído |
|---|---|---|---|---|---|---|
| Canal WhatsApp | 7 | 6 | 0 | 0 | 1 | 86% |
| Jogo e gamificação | 8 | 3 | 5 | 0 | 0 | 100% |
| Portal web | 8 | 2 | 5 | 1 | 0 | 94% |
| Canal Muse | 2 | 1 | 0 | 1 | 0 | 75% |
| Operação e privacidade | 9 | 2 | 1 | 2 | 4 | 44% |
| **Total** | **34** | **14** | **11** | **4** | **5** | **79%** |

| Recurso | Situação | Falta |
|---|---|---|
| **WhatsApp** | | |
| Cadastro com consentimento | No ar | — |
| Captura por texto, áudio e encaminhada | No ar | Teste real de áudio e encaminhada |
| Comandos e concluir sem lembrete | No ar | — |
| Lembrete de 3 toques | No ar | — |
| Conversa inteligente, fases 0 e 1 | No ar | — |
| Turma com vagas e promoção da fila | No ar | — |
| Conversa inteligente, fase 2 (salva direto, "desfaz", "tira o pão") | No ar | Teste real no WhatsApp |
| Conversa inteligente, fase 3 (IA que interpreta) | Pronta, desligada | Ligar para o número do dono e medir tempo e acerto com o modelo real |
| **Jogo** | | |
| Dias ativos, sequência e marcos | No ar | — |
| Peso, pontos do dia, coringa e resgate | No ar | Conferir as telas |
| Turma que continua, com ranking | No ar | Conferir as telas |
| Resumo do fim do dia, no horário de cada pessoa (padrão 20h45, de 12h00 a 23h55) | Desligado | `FECHAMENTO_ATIVO` |
| Cards dos dias 7 e 21 | Desligado | `CARDS_ATIVOS` e `FECHAMENTO_ATIVO` |
| Bateria do dia | Desligado | `BATERIA_ATIVA`; sugestão de atividades não feita |
| Guildas e cutucada de convite | Desligado | `GUILDAS_ATIVAS`, `CUTUCADA_ATIVA` |
| Meta diária | Desligado | `META_DIARIA_ATIVA` (exige `JOGO_UNICO_ATIVO`); testar no WhatsApp real |
| **Portal** | | |
| Telas e aba Juntos | No ar | Celular real e leitor de tela (passe automático em 360 e 320 px com axe feito) |
| Desafios, convites e salas | No ar | — |
| Conta web por link de e-mail | Parcial | Confirmar envio; depois apagar `LOGIN_FIXO_*` |
| Ligar WhatsApp à conta web | Desligado | `LIGAR_WHATSAPP_ATIVO` |
| Horário na tarefa e aviso no WhatsApp | Desligado | `AVISOS_WEB_ATIVOS` |
| Área administrativa com TOTP | Desligado | `ADMIN_WEB_EMAILS`, `ADMIN_TOTP_SECRET` |
| Retrospectiva em cartão | Desligado | `RETROSPECTIVA_ATIVA` |
| Cobrança por Pix | Desligado | Conta no Mercado Pago e um Pix real |
| **Muse** | | |
| Conector (OAuth e ferramentas) | Parcial | Fluxo completo testado localmente com o cliente do SDK; falta o teste real; o Cloudflare pode estar barrando (não confirmado) |
| Criar e listar tarefas pelo Muse | No ar | Teste real a partir do Muse; criar exige conectar de novo quem já autorizou |
| Remover, remarcar e desfazer tarefa pelo Muse | No ar | Teste real a partir do Muse; exige conectar de novo e aceitar o texto atualizado; ajustes 8.1 a 8.3 do conector pendentes |
| **Operação e privacidade** | | |
| Deploy automático | No ar | — |
| Logs sem dado pessoal | No ar | Inspecionar uma amostra |
| RLS e limpeza das cópias na Evolution | Parcial | RLS no ar; ligar `EVOLUTION_LIMPEZA_ATIVA` |
| Privacidade antes do beta | Parcial | Aceite com versão do termo e áudio só após o aceite: feitos. Link do termo e resposta verdadeira na recusa: feitos. Falta o texto final da pergunta, apagar na recusa, expirar cadastro abandonado e pseudonimizar a classificação de intenção |
| Monitor externo e checagens | Desligado | URLs `MONITOR_*` vazias |
| Termo e privacidade revisados | A fazer | Revisão jurídica |
| Backup | A fazer | — |
| Queda no deploy | Reduzida | De ~55 s para ~18 s, medido no #83 ([queda-no-deploy.md](../deploy/queda-no-deploy.md)); queda zero segue como opção, não feita |
| Conectores plugáveis | A fazer | [Plano](../superpowers/plans/2026-12-28-conectores-modulares.md) aceito; fora da prioridade atual |

## Conversa inteligente

[Desenho e trade-offs](../superpowers/specs/2026-12-28-conversa-inteligente-design.md). Fases 0 a 2 feitas: tarefa própria salva direto (encaminhada ainda confirma), DESFAZ por 30 minutos (criar, remover, remarcar; conclusão não se desfaz) e "tira o pão" por código. Fase 3 pronta atrás de `CONVERSA_IA_ATIVA` (desligada) com lista `CONVERSA_IA_NUMEROS`, corte de 3 s, queda para o caminho sem IA e 60 chamadas por dia por pessoa. Conjunto: 198 conversas inventadas passam com IA falsa; falta medir com o modelo real (`scripts/avaliar_modelos.py`, manual, com chave própria, ainda não rodado). O canal Muse não usa a IA de conversa.

Pedidos livres são entendidos por código, sem IA (lista, ajuda, progresso, desafio e pausa). "Apaga tudo" e reclamação só recebem orientação: nada é apagado nem desfeito por frase livre. Concluir e remover aceitam outras palavras ("risca o pão", "remove a 2", "comprei o pão" quando só uma pendente casa). Pedido de remarcar, sem a IA, recebe a orientação de tirar e anotar de novo. Progresso e desafio por frase livre dependem de `JOGO_UNICO_ATIVO` e `DESAFIOS_ATIVOS`. A IA de conversa continua desligada; os novos limites de tokens e raciocínio valem também para a extração de tarefas, ainda sem chamada real ao modelo.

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
| 1 | Peso visível e editável, pontos do dia só para a própria pessoa, sequência com coringa e resgate, resumo do fim do dia (ligado por padrão; depende de `FECHAMENTO_ATIVO`) | No ar; resumo desligado |
| 2 | Turma que continua entre desafios, com ranking em dias somados | No ar |

**Meta diária** ([desenho](../superpowers/specs/2026-12-28-meta-diaria-design.md)): meta de pontos opcional, só da própria pessoa, no WhatsApp e na aba Meu jogo. Desligada (`META_DIARIA_ATIVA`); sugestão pela bateria não feita.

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

`/conheca`, `/entrar`, `/cadastro`, `/`, `/ajuda` (tudo o que está ligado, no portal, WhatsApp e Muse), `/jogo`, `/espaco`, `/desafios/novo`, `/desafios/[id]`, `/desafios/[id]/sala`, `/convite/[token]`, `/conta`, `/avisos/desligar`, `/termo`.

## Últimas verificações

- Conversa no WhatsApp (branch `feat/conversa-whatsapp`, [relatório](relatorio-conversa-whatsapp.md)): `make verificar` (2.633) e integração completa (508) sem falhas, com IA falsa. Nada testado no WhatsApp nem com o modelo real; a demora em produção não foi medida.
- Ensaio do que não tinha teste (branch `fix/ensaio-nao-testado`): API, worker e Postgres reais, WhatsApp pelo webhook com Evolution, IA e transcrição falsas, relógio controlado, contas da web ligadas e contas só de WhatsApp. Portal não reaberto (tudo pela API que ele chama). `make verificar` (2.370) e integração completa (484) sem falhas.
  - **Avisos das tarefas do portal:** resumo após 10 min de pausa (teto de 30), 5 itens e "e mais N", até 3 por dia, silêncio 21h–8h; o lembrete no horário sai mesmo no silêncio; juntos até 5 min viram um "Para agora"; concluída, descartada, avisos desligados e bot pausado não avisam.
  - **Resumo do fim do dia:** sai às 23h55 no fuso da pessoa, uma vez, só em dia com algo feito, até 01h55; `SEM RESUMO` e `COM RESUMO` funcionam; a linha do grupo aparece com 4 pessoas.
  - **Com `JOGO_UNICO_ATIVO` (produção):** grupo e "Turma" (dias somados entre rodadas) no portal e em `DESAFIO`. Guildas, ranking e cards não existem: `/g/` responde 404, os envios não saem e `RANKING`, `MEU CARD` ou `CONVIDAR GUILDA` são anotados como tarefa.
  - **Sem `JOGO_UNICO_ATIVO`:** guildas abrem no dia 8 (aviso às 9h), `CRIAR GUILDA`, `ENTRAR`, `RANKING`, página `/g/` e ranking de domingo; cards nos dias 7 e 21 às 23h55 e por `CARD`; o resumo é o antigo (pontos e meta) e sai mesmo sem nada feito.
  - **Corrigido:** responder "1" ou "2" ao lembrete de uma tarefa já marcada no portal (ou no Muse) criava a tarefa "1"; agora diz que o lembrete já foi resolvido.
- Todos os recursos visíveis (branch `feat/tudo-visivel`): `make verificar` e integração completa (481) sem falhas; lint, tipos, testes e build do portal. Ensaio local com API, worker, portal e banco reais, todas as flags ligadas (menos cobrança), navegador sem interface a 360 px, 4 contas; WhatsApp pelo webhook com Evolution falsa, IA e transcrição falsas, e-mail por SMTP falso, Muse por OAuth e MCP. Corrigido: o log perdia a linha de fim de todo job do worker (`log.falha_de_escrita`).
- PR 66 (Muse: listar e criar tarefas): `make verificar` e integração completa passaram localmente. Não testado no Muse real.
- PR 67 (meta diária, desligada): `make verificar` e integração completa sem falhas; lint, tipos, testes e build do portal; navegador sem interface, 360 px, sem quebra nas telas conferidas.
- Integração de 63, 57 e 64: ruff format, mypy e import-linter (6 contratos) sem erros; 2.292 testes sem marca de integração e 463 de integração passando.
- Portal: lint, testes e build sem erros.
- Produção: contêineres saudáveis, sem erro nos logs logo após a subida; `/health`, `/`, `/entrar` e os metadados do Muse respondendo 200.
- **Não testado:** Mercado Pago real, celular físico, Safari (Compartilhar), e-mail real, telas de turma e peso, novidades no WhatsApp real, aceite com link do termo no WhatsApp real, Muse real (listar, criar, remover, remarcar e desfazer tarefas) e meta diária no WhatsApp real.

## O que falta

Depende do dono (decisão, cadastro ou teste):

1. Seguir o [roteiro com 2+ pessoas](../deploy/teste-com-varias-pessoas.md), confirmando o bot no WhatsApp e testando o Muse (listar, criar, remover, remarcar e desfazer; quem já conectou precisa conectar de novo).
2. Confirmar o e-mail do link de entrada; depois apagar `LOGIN_FIXO_EMAIL` e `LOGIN_FIXO_SENHA`.
3. Ligar o resumo do fim do dia (`FECHAMENTO_ATIVO`; cada pessoa escolhe o horário) e, se quiser, a área administrativa e os avisos da web. O card dos dias 7 e 21 segue às 23h55.
4. Ativar o [monitor externo](../deploy/monitor-externo.md). Sem isso ninguém é avisado de queda.
5. Preencher os campos `[A PREENCHER]` do termo, com revisão jurídica.
6. Conta no Mercado Pago, contador ou advogado, política de devolução e um Pix real.
7. Decidir se o preço aparece em `/conheca`.

## Correções recentes

- **Canais iguais:** nomes "Pontos" e "Dias seguidos" no WhatsApp, Muse e portal; o Muse devolve os pontos do dia; ajuda do portal lista o que o Muse faz. Tarefa criada no Muse não gera mais o eco "Anotei" no WhatsApp, só o lembrete no horário.
- **Resumo configurável:** horário e liga/desliga por pessoa, perguntado uma única vez (portal, WhatsApp ou Muse); comandos `RESUMO 20:00`, `SEM RESUMO` e `COM RESUMO`.
- **Velocidade e estabilidade:** mensagem nova passou de 12 para 3 idas ao banco na fila; o worker sobrevive a queda de conexão; `mensagem.processada` registra o tempo de cada etapa. Ganho em produção ainda não medido.
- **Conta:** check-in ao ligar a conta web, limite de 200 pendentes também no WhatsApp e, com a ligação ativa, o cadastro no WhatsApp avisa como mandar o código da web.
- **Conexões com o banco:** a fila abre um pool uma vez por processo; no worker ela usa o pool do próprio worker. O SQLAlchemy tem teto (`BANCO_POOL_TAMANHO` 2 e `BANCO_POOL_EXCEDENTE` 1). Teto somado: API 4 (5 com `ADMIN_API_TOKEN`) e worker 7. Falha do banco ao enfileirar vira 503.
- **"Fiz 1" e "feito 1":** mostram a lista e pedem o número; com a lista já na tela, marcam o número.
- **Muse (#77):** remover, remarcar e desfazer tarefa. Quem já conectou precisa conectar de novo e aceitar o texto atualizado. Não testado com Muse real.
- **Aceite no WhatsApp (#78):** o aceite leva o link do termo, e o texto da recusa foi corrigido. Apagar na recusa e expirar cadastro abandonado dependem de decisão. Não testado no WhatsApp real.
- **Limpeza da fila (#79):** concluídos há 7 dias e falhos há 30 saem da fila.
- **Segurança do repositório (#80):** gitleaks, pip-audit e pnpm audit no CI. Starlette e FastAPI atualizados depois, em PR próprio.
- **Testes (#81):** poda de testes andaime, com cobertura inalterada. Os dois defeitos das ferramentas de teste foram corrigidos (#84).

## Pendências técnicas e riscos

- **Monitor externo e heartbeat:** código na `main` ([guia](../deploy/monitor-externo.md)), ainda não ativado: sem as variáveis e os checks, a queda do bot passa sem aviso.
- **Checagens de fila e saldo de IA:** código pronto, também só ativa com `MONITOR_LEMBRETES_URL`, `MONITOR_IA_URL` e os checks.
- **Backup:** não há nada no repositório (adiado pelo dono).
- **Limpeza de 30 dias das mensagens guardadas na Evolution** (decisão 6): código pronto, desligado até o dono ativar (`EVOLUTION_LIMPEZA_ATIVA`, [checklist](../deploy/checklist-coolify.md), seção 4.2). RLS em todas as tabelas está no ar (migração `0036_rls`).
- **Ranking de guilda no dia em aberto:** até o fechamento das 23h55, usa meta 10 em vez da meta do dia da pessoa (só sem `JOGO_UNICO_ATIVO`).
- **Número solto depois de um aviso "Para agora":** o aviso agrupado não tem opções; quem responde "1" tem o número anotado como tarefa.
- **Contas web e WhatsApp são separadas** enquanto `LIGAR_WHATSAPP_ATIVO` estiver desligada.
- **Mensagem sem job:** o worker devolve à fila, a cada minuto, a mensagem gravada que ficou sem job (entre 1 e 30 min de idade). Acima de 30 min ela não é respondida: é apagada, fica `mensagem.sem_job_vencida` no log e a pessoa com conta ativa recebe um aviso para mandar de novo (no máximo um a cada 26 h, fora do silêncio de 21h–8h). O texto apagado não se recupera. O [termo](../legal/termo-de-uso.md) ainda diz 24 horas.
- **Limpeza da fila:** de hora em hora saem os jobs concluídos ou cancelados há mais de 7 dias e os falhos ou abortados há mais de 30 (`clean_old_jobs`); pendentes e em execução nunca.
- **Contêineres sem root:** API, worker, migração, webhook da Evolution (`evolution-webhook`) e portal. `evolution`, `evolution-db` e `redis` seguem como vêm da imagem oficial; a `evolution` roda como root e tem volume gravado como root, então trocar o usuário pede migrar o volume.
- **Dependências com aviso:** a Starlette está na 1.x (FastAPI 0.169), sem exceções no `pip-audit`; restam as de pytest (só desenvolvimento) e Pillow (sem correção publicada). O workflow `seguranca` roda gitleaks, `pip-audit` e `pnpm audit`, e as exceções justificadas estão em `scripts/auditar_dependencias.sh`. O FastAPI fica abaixo da 0.170, que passa a responder `HEAD` em toda rota `GET`.
- **Cobertura:** sem os testes de integração, `infra` fica em 61,9%, abaixo do piso de 70 (o checador só avisa).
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
