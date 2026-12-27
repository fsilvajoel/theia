# Estado do projeto

Ondas 1 a 7 na `main` (PRs #8 a #31). A `integracao/mvp-features` foi consolidada na `main` (só documentação: crise cancelada, regra de pausa, mapeamento de prontidão, rascunho do [termo de uso](../legal/termo-de-uso.md), [checklist do Coolify](../deploy/checklist-coolify.md) e 8 cards de deploy). Não há lote de código em andamento. Próxima onda: **deploy no Coolify** (`openspec/changes/deploy-coolify-go-live`), em configuração pelo Joel.

## Em uma frase

O código do MVP gratuito está pronto e verde, mas **nada está no ar**: falta ambiente de produção (Coolify, banco e WhatsApp pareado no servidor). Dá para abrir hoje um **beta fechado com até 10 convidados** e operação manual (ver abaixo). A promoção da fila de espera **não está ligada**: o caso de uso existe, mas nada o chama.

## Verificação (feita na `integracao/mvp-features`, auditoria de prontidão)

- `make verificar`: ruff, mypy, import-linter e **1133 unitários verdes** (exit 0). ✅
- Integração no Postgres da 5433: **126 passam, 1 pulado** (exit 0), com `tests/integracao/test_api.py` fora (usa a 5432, que é de outro projeto). ✅ As "3 falhas herdadas" dos status anteriores não se repetiram.
- CI (`.github/workflows/verificar.yml`) roda unitários e integração com Postgres próprio; últimas execuções na `main` verdes.
- Testado com WhatsApp real (só local, pelo Joel na onda 4): cadastro, anotação por texto, card do dia 7, lembrete com "Fiz" e resumo. O resto foi testado com fakes ou no banco, sem WhatsApp, IA ou transcrição reais.

## Recursos: prontos, parciais e faltando

Legenda do teste: **real** = WhatsApp de verdade; **fake** = canal/IA simulados; **banco** = integração no Postgres. Tudo na `main` salvo indicação.

| Recurso | Estado | Evidência | Teste | Falta |
|---|---|---|---|---|
| Webhook, fila e worker | Pronto | `apps/api`, `apps/worker/composicao.py` | real, banco | — |
| Cadastro com consentimento e vaga na turma (150 vagas, limite diário) | Pronto | `modulos/usuarios/fluxos/onboarding.py`, `modulos/turmas` | real, banco | Termo de uso, privacidade e 18+: [rascunho](../legal/termo-de-uso.md) sem revisão jurídica e fora do fluxo do cadastro |
| Captura por texto | Pronto | `modulos/captura`; extração por OpenRouter | real | Chave OpenRouter no servidor |
| Captura por áudio | Pronto | `adaptadores/groq` | fake | Teste real; chave Groq |
| Captura de encaminhada (sem guardar original) | Pronto | `adaptadores/evolution/normalizador.py` | fake | Teste real |
| APAGAR, PAUSAR, VOLTAR, AJUDA, peso | Pronto | `modulos/comandos` | fake, banco | — |
| Lembrete de 3 toques (resposta numerada) | Pronto | `modulos/lembretes`, change `lembrete-tres-toques` 8/8 | real ("Fiz"), banco | — |
| Teto de ritmo e recuperação de atrasados | Pronto, depende de config | `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS`, `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` | fake, banco | Definir as duas variáveis |
| Enquete do WhatsApp | Parcial, desligada | `adaptadores/evolution/enquetes.py`, `ENQUETE_ATIVA=false` | fake | Voto real (desafio 2.1, Joel) |
| Check-in da manhã com pergunta da meta | Pronto | `apps/worker/checkin.py` (a cada 5 min) | fake | Teste real |
| Pontos no "Fiz", meta (META), fechamento 23h55, resumo de 3 linhas, coringa, resgate | Pronto, atrás de `FECHAMENTO_ATIVO` | `modulos/pontuacao`, `apps/worker/fechamento.py` | real (resumo), fake | — |
| Meta diária no fim do onboarding (D3) | Faltando | change `onboarding-meta-diaria` 0/7 | — | Textos do Joel e código |
| Bateria do dia (consentimento, revogar, apagar no fim) | Pronto, atrás de `BATERIA_ATIVA` | `modulos/pontuacao`, `apps/worker/bateria.py` | fake | `BATERIA_ENCERRAMENTO` |
| Sugestão de atividades pela bateria | Faltando | change `bateria-sugestao-atividades` 0/6 | — | Decisão do Joel sobre o texto |
| Fila de espera (entrar quando lota) | Pronto | `modulos/turmas/casos_de_uso/inscrever.py` | banco | — |
| Promoção da fila ao abrir vaga | **Parcial: não ligada** | `PromoverNaTurmaCasoDeUso` existe; nenhum job ou fluxo o chama | fake | Gatilho e aviso: change `turmas-aviso-promocao-fila` 0/7 |
| Convite e cutucada | Pronto, atrás de `CUTUCADA_ATIVA` | `modulos/cutucada` | fake | — |
| Cards dos dias 7 e 21 | Pronto, atrás de `CARDS_ATIVOS` + `FECHAMENTO_ATIVO` | `modulos/cards`, `apps/worker/cards.py` | real (imagem) | — |
| Guildas, ranking em texto e página `/g/{token}` | Pronto, atrás de `GUILDAS_ATIVAS`, abre no dia 8 | `modulos/guildas`, `apps/api/rotas/ranking.py` | fake | Página no celular não testada; `URL_PUBLICA` sem exposição decidida |
| Espaçamento dos envios em massa | Pronto | `ESPACAMENTO_ENVIOS_SEGUNDOS` (padrão 2 s) | fake | Refatoração opcional: `espacamento-envios-centralizado` |
| Demonstração para investidores | Pronto, atrás de `DEMO_ATIVA` | `python -m tehia.apps.worker.demo` | real (parcial) | Ensaio cronometrado |
| Compose (API, worker, migração, Evolution, Redis) | Pronto, não implantado | `docker-compose.yml`; app usa Postgres externo (`DATABASE_URL`) | `docker compose config` | Subir no Coolify (deploy 1.2, 2.1–2.3) |
| Heartbeat do worker e monitor externo | Faltando (requisito do go-live, decidido em 21/12/2026) | `HEARTBEAT_URL` lida, nenhuma tarefa a chama | — | Alerta por Telegram; plano em `docs/deploy/plano-monitoramento-logs.md`; cards `openspec/changes/deploy-heartbeat-worker` e `deploy-monitor-externo` |
| Logs da aplicação | Faltando | `observabilidade/logs.py` nunca chamado; o app não registra logs próprios | — | Pós-go-live |
| Backup | Fora (adiado pelo Joel) | — | — | — |
| Planos, oferta, painel, config por tabela, clarificação, governança de prompts | Fora do MVP | changes sem tarefas feitas; `tehia config set` é esboço vazio | — | — |
| Guarda de crise por palavras | Existe, fica como está | `EtapaCrise` é a 1ª etapa do roteador | fake | Fora do MVP (nada a fazer) |
| Conector para o Muse (gamificação) | Só planejado, nada implementado | [pesquisa](etapa0-muse.md), [PRD](prd-conector-muse.md), change `conector-muse-gamificacao` | — | Parte A (sem a API publicada), depois parte B (publicar e testar no Muse) |

## O que dá para lançar hoje

**Beta fechado, até 10 convidados conhecidos do Joel, gratuito, por convite direto (sem landing).**

- **Onde:** como na demonstração, numa máquina do Joel com a Evolution já pareada localmente, ou no Coolify se ele subir. **Banco limpo e só do beta** (nunca o de desenvolvimento: os testes de integração deixam usuários ativos com números aleatórios, e o worker escreveria para eles).
- **Ligado:** cadastro com consentimento, captura por texto (e áudio, se houver chave Groq), lembrete de 3 toques com resposta 1/2/3, comandos, check-in da manhã, pontos, meta, fechamento e resumo (`FECHAMENTO_ATIVO=true`), com as duas variáveis de lembrete definidas.
- **Opcional:** `CARDS_ATIVOS` (o card só sai no dia 7) e `BATERIA_ATIVA` com `BATERIA_ENCERRAMENTO`.
- **Desligado:** `ENQUETE_ATIVA`, `ECO_ATIVO`, `ROTEAMENTO_IA_ATIVO`, `DEMO_ATIVA`; guildas e cutucada podem esperar.
- **Operação manual:** o Joel envia antes o termo de uso e o aviso de privacidade (com "não é serviço de saúde nem de emergência" e 18+) e confere a idade; acompanha pelo celular se lembretes e check-ins chegam (o monitor é requisito do go-live e ainda não está implementado; não há logs do app); reinicia API e worker à mão se algo cair; promove da fila à mão se algum dia lotar (com 10 pessoas, não lota).
- **Limitações aceitas:** sem backup, WhatsApp não oficial, servidor em casa, sem enquete, sem meta no onboarding e sem sugestão pela bateria.

## Impedimentos para esse lançamento

**Bloqueios reais** (em ordem de gravidade):

| # | Bloqueio | Por quê | Quem | Menor passo |
|---|---|---|---|---|
| 1 | Sem ambiente de produção | Coolify não subiu; banco do app (Supabase) não confirmado | Joel (infra) | Subir o Compose no Coolify com as variáveis, ou rodar o beta na máquina da demo com banco novo |
| 2 | WhatsApp não pareado no servidor do beta | Sem número pareado não há canal | Joel | Parear o número dedicado na Evolution do ambiente escolhido |
| 3 | Chaves de IA e transcrição no ambiente | Sem OpenRouter a captura não extrai tarefas; sem Groq o áudio responde "não consegui ouvir" | Joel | Cadastrar as chaves no ambiente (nunca no git) |
| 4 | Termo de uso, privacidade e 18+ só em [rascunho](../legal/termo-de-uso.md), com campos a preencher | O consentimento do cadastro não cobre termos; nada barra menores | Joel (texto) | Revisar e preencher o rascunho, enviar à mão aos 10 convidados; no código, depois |
| 5 | Banco limpo para o beta | O de desenvolvimento tem usuários de teste ativos | Joel/infra | Criar banco novo e rodar `alembic upgrade heads` |
| 6 | Monitor e heartbeat não implementados (requisito do go-live, decidido em 21/12/2026) | Queda do worker passaria sem aviso | Dev (código) e Joel (Telegram) | Implementar o plano de `docs/deploy/plano-monitoramento-logs.md` (vigia externo + alerta por Telegram) |

**Melhorias (não bloqueiam o beta de 10):** promoção da fila ligada e com aviso; enquete após voto real; meta no fim do onboarding; sugestão pela bateria; logs da aplicação; validação do Compose no CI; runbook; smoke pós-deploy; trocar o telefone de teste dos testes (repo público); decisão da landing e do túnel.

**Riscos (registrados, sem tarefa):**
- Sem backup: falha do servidor ou do Supabase perde os dados do piloto (aceito pelo Joel).
- Sem monitor (ainda não implementado; requisito do go-live): queda do worker passa sem aviso e os lembretes somem em silêncio.
- WhatsApp não oficial: banimento derruba o piloto.
- Servidor em casa: queda de luz ou internet para os lembretes (recupera até 2 h).
- Crise: só a guarda por palavras existente (CVV 188 e SAMU 192), sem revisão profissional; crise fora do MVP.

## Worktrees e branches

Consolidação feita: `integracao/mvp-features` e `docs/cards-deploy-coolify` (8 cards OpenSpec de deploy) entraram na `main`. Fora, de propósito: `router/a-crise-lembrete-integracao` e seu teste não commitado (crise fora do MVP). As demais branches remotas não têm conteúdo fora da `main`. Nenhuma worktree ou branch foi apagada.

Deploy: o [checklist](../deploy/checklist-coolify.md) propõe imagens no GHCR e nginx; parte dos cards assume o desenho antigo (Coolify compila, túnel). Decidir na seção 7 do checklist antes de executar os cards.

## Configurar antes de ligar

- `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` (1 a 120): sem ela, lembrete com mais de 5 minutos de atraso não é enviado.
- `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` (31 ou mais): liga a redução de ritmo.
- `BATERIA_ENCERRAMENTO`: data de encerramento da fase; o apagamento da bateria roda a partir dela.
- `ESPACAMENTO_ENVIOS_SEGUNDOS` (padrão 2; 0 desliga): intervalo entre envios em massa.
- `CARDS_ATIVOS` (padrão `false`): liga os cards dos dias 7 e 21; exige também `FECHAMENTO_ATIVO`.
- `ENQUETE_ATIVA` e `ECO_ATIVO`: `false` até a validação do voto real (2.1).

### Chaves ligadas no dia 1 do Desafio (D7)

Só estas (todas `false` por padrão no `.env.example`): `FECHAMENTO_ATIVO`, `CARDS_ATIVOS`, `CUTUCADA_ATIVA`, `GUILDAS_ATIVAS` e `BATERIA_ATIVA`, mais `NUMERO_TEHIA`, `URL_PUBLICA` e `BATERIA_ENCERRAMENTO`. Manter `GUILDAS_BLOQUEIO_DIA8=true`.

Ficam desligadas: `ENQUETE_ATIVA`, `ECO_ATIVO`, `ROTEAMENTO_IA_ATIVO` (decisão 7) e `DEMO_ATIVA` (só para apresentação).

Roteiros para validar antes: [roteiro-validacao-d8.md](roteiro-validacao-d8.md).

## Escopo desta entrega (decisões do Joel)

- O MVP é **gratuito**: sem pagamento nem oferta paga. Métrica de sucesso: voltar no 3º dia (decisão 5).
- **Fora desta entrega:** protocolo de crise (o código existente não é removido nem ampliado), oferta por Pix, "quebra isso" com IA, check-in de remédio e humor, relatório ao psicólogo, aliado familiar, resumo semanal, planos, métrica viral, fase 2 das guildas, painel de configurações, clarificação conversacional.
- Lote `a-onda1-4` (teste de integração crise x lembrete) **cancelado** em 21/12/2026: crise fora do MVP. A branch `router/a-crise-lembrete-integracao` não deve ser mesclada.
- Backup: adiado pelo Joel (riscos acima).
- Monitor e heartbeat: requisito do go-live desde 21/12/2026, ainda não implementado. Alerta por Telegram; fase 2 com o Grafana/Loki já existente. Plano em `docs/deploy/plano-monitoramento-logs.md`; cards de heartbeat e monitor em `openspec/changes/`.
- Bateria apagada no fim da fase, após o Desafio (D6). Mensagem encaminhada: original guardado na Evolution por 30 dias, com limpeza diária (decisão 6).

## Decisões

Decisões de produto das ondas 5 a 7 (D1 a D9) em [desafio-21-dias.md](desafio-21-dias.md); decisões 1 a 9 da onda 6 em [decisoes-onda-6.md](decisoes-onda-6.md). Decisões técnicas em `docs/adrs/`.

## Regras deste diretório

- Antes de auditar: `git fetch` e conferir que o branch não está atrás de `origin/main`.
- Este é o único arquivo de status.
- Decisões em `docs/adrs/`; especificações e tarefas em `openspec/`.
- Sem datas no projeto (decisão do Joel): usar ondas e ordem, não calendário.
