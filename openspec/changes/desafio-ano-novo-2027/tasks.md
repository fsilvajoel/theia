# Tasks

> **SUSPENSO: crise fora do MVP; não despachar.** Vale só para o trabalho de crise desta change (tarefas e requisitos de crise); o restante não é afetado.

Pré-requisito: base (W0–W1, `docs/etapa8_implementacaoMVP.md`) com webhook, porta do canal, onboarding, agendador de 3 toques e protocolo de crise. As ondas seguem o `design.md` (decisão 1).

## 1. Regras e documentação (P0)

- [x] 1.1 Registrar em `CLAUDE.md` e `openspec/config.yaml` a bateria do dia como dado comum, não de saúde, e a enquete como forma padrão de pergunta com opções; verificar com `openspec validate desafio-ano-novo-2027`
- [ ] 1.2 Atualizar `docs/etapa8_implementacaoMVP.md` com as ondas P0–P3 e retirar cards e página de ranking da lista "fora da base"; verificar por revisão do Joel

## 2. Perguntas com opções (P0)

- [ ] 2.1 Teste de viabilidade: enviar uma enquete pela Evolution para um número de teste e registrar se o voto chega ao webhook e com que atraso; verificar com uma nota no PR com o payload real
- [x] 2.2 Migração Alembic da tabela `perguntas` e caso de uso `perguntar` na porta do canal; verificar com um teste que cria a pergunta com expiração
- [x] 2.3 Interpretador de resposta (voto, número, texto exato, primeira resposta vale, texto livre segue o fluxo); verificar com testes de tabela cobrindo os cenários da spec
- [x] 2.4 Adaptador da Evolution: `sendPoll`, leitura do voto e reserva numérica em caso de erro; verificar com um teste usando um cliente HTTP simulado
- [x] 2.5 Migrar os 3 toques do lembrete para `perguntar`; verificar com um teste de integração do lembrete respondido por voto e por número

## 3. Captura ampliada (P0)

- [x] 3.1 Detectar mensagem encaminhada no adaptador (`isForwarded`/`forwardingScore`); verificar com testes usando payloads de exemplo
- [x] 3.2 Prompt e schema JSON de extração (descrição, quando em ISO, peso 1/3/5) com "agora" no contexto; verificar com testes de validação de schema e uma nova tentativa em caso de JSON inválido
- [x] 3.3 Confirmação Salvar / Mudar / Descartar com data absoluta e expiração em 12 h; verificar com testes de "descartar", "expirar" e "amanhã encaminhado"
- [x] 3.4 Garantir que o texto original da encaminhada nunca é persistido; verificar com um teste que inspeciona as tabelas depois da captura
- [ ] 3.5 Protocolo de crise antes da IA para texto, transcrição e encaminhada; verificar com um teste em que a IA simulada não é chamada

## 4. Pontuação (P0)

- [ ] 4.1 Migrações de `pontos_eventos`, `dias` e `sequencias`; verificar aplicando e revertendo num banco de teste
- [x] 4.2 Peso nas tarefas (proposto e editável, só 1/3/5); verificar com testes de validação
- [x] 4.3 Soma de pontos no "Fiz" com unicidade por tarefa e mensagem de progresso; verificar com teste de "Fiz" repetido
- [x] 4.4 Função pura de meta sugerida (média de 7 dias, × fator da bateria quando a flag estiver ligada, mínimo 3, 10 sem histórico); verificar com testes de tabela
- [x] 4.5 (onda P1, opcional) Bateria do dia no check-in, com consentimento de um toque e chave `bateria_ativa`; verificar com testes com e sem consentimento
- [x] 4.6 Função pura `fechar_dia` (na meta, coringa semanal, abertura do resgate); verificar com testes de tabela ao longo de 14 dias simulados
- [x] 4.7 Resgate por tarefa de peso 3 ou mais no dia seguinte, no máximo 1 a cada 7 dias; verificar com testes dos dois cenários da spec
- [x] 4.8 Job da Procrastinate às 23h55 locais que fecha o dia e envia o resumo noturno de 3 linhas; verificar com um teste do texto (sem palavras de culpa) e do agendamento

## 5. Desafio e turmas (P0)

- [x] 5.1 Migrações de `turmas` e `fila_espera`, com a turma 1 e 150 vagas; verificar com teste de lotação e fila de espera
- [x] 5.2 Limite diário de onboarding da turma; verificar com teste em que o 31º do dia fica para o dia seguinte
- [x] 5.3 Dia do desafio ("dia N de 21") disponível para o resumo e os cards; verificar com teste de cálculo nas bordas (dia 1 e dia 21)

## 6. Cutucada de convite (P0, atrás de flag; senão link `wa.me` fixo)

- [x] 6.1 Migração de `convites` e geração de código base32 sem caracteres ambíguos; verificar com teste de unicidade e alfabeto
- [x] 6.2 Montagem dos links `wa.me/?text=` e `wa.me/<numero>?text=ENTRAR <codigo>` e dos textos sem menção a saúde; verificar com testes de codificação e de texto proibido
- [x] 6.3 Entrada pelo código com atribuição a quem convidou e recusa de envio para não usuários; verificar com teste de ponta a ponta simulado

## 7. Card do dia 7 (P1)

- [x] 7.1 Gerador Pillow 1080×1920 com números agregados, apelido opcional e template da marca; verificar com teste de tamanho da imagem e ausência de dados proibidos na entrada
- [x] 7.2 Envio no fim do dia 7 com a cutucada anexa e chave `cards_ativos`; verificar com teste do agendamento e da regeração a partir dos números guardados

## 8. Guildas (P2)

- [x] 8.1 Apelido único (3–20 caracteres, letras, números e _) com sugestões; verificar com testes de validação e colisão
- [x] 8.2 Migrações de `guildas` e `membros`; criar, entrar por código, limites de 30 membros e 3 guildas por pessoa, sair; verificar com testes de cada limite
- [x] 8.3 Bloqueio antes do dia 8 e aviso "guildas liberadas" no dia 8; verificar com teste de calendário
- [x] 8.4 Visão SQL de ranking (dias na meta em 7 dias, % média com teto de 100%); verificar com teste em que pesos inflados não mudam a ordem
- [x] 8.5 Ranking em texto sob pedido e no domingo à noite (top 5 e posição própria); verificar com teste do texto sem pontos absolutos nem tarefas
- [x] 8.6 Rota `GET /g/{token}` com HTML só de leitura e 404 neutro; verificar com testes de token válido e inválido
- [x] 8.7 APAGAR remove a pessoa de todas as guildas e libera o apelido; verificar com teste
- [x] 8.8 Cutucada de convite para a guilda e de incentivo a amigo; verificar com testes dos textos e links

## 9. Planos e oferta (P3)

- [ ] 9.1 Migração de `planos` e função pura `pode(usuario, recurso, agora)`; verificar com testes de tabela (desafio, completo válido, completo vencido, grátis)
- [ ] 9.2 Aplicar `pode` em áudio, encaminhada, toques 2 e 3 e limite de 3 lembretes por dia; verificar com testes dos cenários da spec de planos
- [ ] 9.3 Ativação manual do plano (SQL até o painel existir, pós-MVP), com validade; verificar com teste de ativação e de vencimento sem perda de histórico
- [ ] 9.4 Oferta no dia 14 e card do dia 21 com preço de fundador; verificar com teste de agendamento e do texto sem cobrança automática

## 10. Integração

- [ ] 10.1 Ensaio no beta da W2 com 10 pessoas e o calendário acelerado (1 dia = 1 hora); verificar com o relatório de eventos mostrando pontos, resumo, card e ranking de ponta a ponta
- [ ] 10.2 Métrica de ciclo viral (entradas por convite / ativos) no painel (pós-MVP) ou por consulta SQL; verificar com consulta sobre os dados do ensaio

## Workflow follow-up

- Revisão da proposta pelo Joel antes de `/openspec-apply-change`.
- Arquivar com `/openspec-archive-change` após a entrega da P3.
