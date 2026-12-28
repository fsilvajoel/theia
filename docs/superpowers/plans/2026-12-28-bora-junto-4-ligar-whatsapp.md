# Bora junto 4: ligar o WhatsApp à conta da web e juntar contas

Fonte: `docs/superpowers/specs/2026-12-27-bora-junto-design.md`, seções 6, 7 e 11. Tudo atrás de `LIGAR_WHATSAPP_ATIVO` (exige `WEB_ATIVA`), desligada. Itens **[proposta]** esperam o aval do Joel.

## 1. Fluxo

1. Em Conta, a pessoa (cadastro completo, sem telefone ligado) pede um código. A tela mostra `LIGAR ABCD2345` e um botão `wa.me` com o texto pronto.
2. Ela envia à Tehia. A resposta pergunta: "Este número vai ficar ligado a uma conta da web, e quem a usa verá suas tarefas. Só responda 1 se foi você que pediu o código na sua tela. 1. Ligar 2. Não". **[proposta]**
3. Depois do "1", a web mostra "Número terminado em 1234" e, se aquele número já tem cadastro, o aviso de que as duas contas viram uma. A pessoa logada confirma.
4. Sem cadastro naquele telefone (`consentiu_em` nulo, mesmo que já exista linha em `usuarios`): a conta da web fica com o telefone, e a linha provisória é absorvida. Com cadastro: **fica a conta do WhatsApp**, e a da web é absorvida.

"Ficar" = id, `nome`, `fuso`, `horario_checkin`, `consentiu_em` e `criado_em` da sobrevivente. Se qualquer uma das duas estiver `pausado`, a resultante fica `pausado`: juntar nunca desfaz pausa. A guarda existente não muda.

## 2. Proteção contra sequestro

| Ameaça | Defesa |
|---|---|
| Adivinhar o código | 8 caracteres do alfabeto sem 0/O/1/I/L, com ao menos uma letra e um dígito; vale 10 min; 5 erros por remetente em 15 min |
| Banco vazado | Só o HMAC com `WEB_SEGREDO` (`ligar:<código>`); o código em claro aparece uma vez na resposta e nunca em log, evento ou estado |
| Reuso | Só é aceito em `waiting_code`; a primeira mensagem o gasta; código novo substitui o anterior; confirmar apaga a linha |
| Golpe "mande este código à Tehia" (entregaria a conta do WhatsApp a quem gerou o código) | Pergunta no WhatsApp com aviso claro antes de a web poder confirmar |
| Alguém vê o código na tela e o envia antes (juntaria o telefone dele à conta da vítima) | A web mostra o final do número antes do "Confirmar" |
| Quem manda o código bisbilhotar a conta web | Nenhuma resposta no WhatsApp traz dado dela (nem e-mail, nem apelido) |
| Confirmar sem estar logado | A confirmação final é só `POST` na web, com sessão e origem conferidas |
| Tomar conta já ligada | Número cuja conta já tem e-mail é recusado; conta web com telefone não gera código |
| Muitos códigos | Teto de 5 por hora por conta, na rota |

O comando é reconhecido só com a mensagem inteira e o formato do código, para "ligar dentista" continuar sendo tarefa. Vale para `novo` e `em_cadastro`. A etapa de crise continua antes de tudo.

## 3. Inventário e regra de junção

S = sobrevivente, A = absorvida. A lista vive em `adaptadores/banco/account_merge_rules.py`, e um teste a compara com `information_schema`: coluna `uuid` ou de pessoa sem regra quebra o teste.

| Tabela.coluna | Chave única que conflita | Regra | Motivo |
|---|---|---|---|
| `usuarios.id` / `telefone` | `(canal, telefone)` | Apagar A por último; se S não tem telefone, depois recebe canal e telefone de A | A linha de A precisa sair antes de S usar o número |
| `acessos.usuario_id` | `(tipo, identificador)`, sem conflito | Mover | O e-mail passa a entrar em S |
| `sessoes_web.usuario_id` | nenhum | Mover | Quem está logado continua logado |
| `links_entrada` (por e-mail) | — | Não mexer | O link pendente acha S por `acessos` |
| `tarefas.usuario_id` | nenhum | Mover todas | Sem perda de tarefa |
| `pontos_eventos.usuario_id` | `tarefa_id` (não muda) | Mover | Um lançamento por tarefa; nada duplica |
| `dias.usuario_id` | `(usuario_id, dia_local)` | Unir: só em A, mover; nas duas, ficam meta, bateria e fechamento de S, `pontos` somados, `na_meta` = qualquer uma ou soma >= meta | Um dia por pessoa sem perder ponto pessoal |
| `sequencias.usuario_id` | PK | Unir: maior `atual` e `maior`, `ultimo_dia` mais recente (com a quebra dessa linha), coringa e resgate mais recentes | Não perder sequência nem devolver coringa **[proposta]** |
| `apelidos.usuario_id` | PK e `lower(apelido)` | S com apelido: descartar o de A; sem: mover | Mantém o cadastro do WhatsApp |
| `participacoes.usuario_id` | `(desafio_id, usuario_id)` | Só A: inserir S e apagar A depois de mover as marcações. As duas: uma participação, menor `entrou_em` | Uma participação; o `entrou_em` antigo mantém os pontos já marcados |
| `marcacoes.usuario_id` | `(desafio_id, usuario_id, dia)` | Mover; no mesmo dia fica a de S, que herda as reações da outra | Um ponto por dia |
| `reacoes.usuario_id` | `(marcacao_id, usuario_id)` | Antes, apagar as cruzadas (A em marcação de S e S em marcação de A); mover o resto, ignorando repetida | Ninguém reage em si por efeito da junção; autorreação que já existia fica |
| `desafios.dono_id` | nenhum | Mover | A condução não se perde |
| `desafios.criador_id` | nenhum | Mover | Idem |
| `desafios.meta` (quando houve participação dupla) | — | Se já fixada, recalcular com um participante a menos **[proposta]** | A pessoa foi contada duas vezes |
| `dias_guardados.usuario_id` | `(usuario_id, dia)`; FK em cascata | Unir **antes** de apagar A | Dia ativo não se perde |
| `desafios_gratis.usuario_id` | PK | Unir, com o `usado_em` mais antigo | O grátis não volta |
| `membros.usuario_id` | `(guilda_id, usuario_id)` | Unir, menor `entrou_em` | Uma vaga por pessoa |
| `inscricoes_turma.usuario_id` | `(turma_id, usuario_id)` | Unir | Idem |
| `fila_espera.usuario_id` | `(turma_id, usuario_id)` | Mover se S não está na fila nem inscrita; senão descartar | Não ocupar fila já resolvida |
| `convites.usuario_id` | UNIQUE | S tem: descartar o de A; senão mover | Um código por pessoa |
| `entradas_convite.convidado_id` / `convidante_id` | PK `convidado_id`; CHECK sem autoconvite | Apagar a entrada entre A e S; convidada: fica a de S, senão mover; convidante: mover | Evitar violar o CHECK |
| `consentimentos_bateria.usuario_id` | PK | Fica o de S; sem, mover | Vale o aceite dado no WhatsApp |
| `cards.user_id` | `(user_id, challenge_day)` | Mover os dias que S não tem | Um card por dia |
| `muse_links.user_id` (tokens vão por `link_id`) | UNIQUE | S tem: descartar o de A; senão mover | Um vínculo por pessoa |
| `muse_link_codes.user_id` | PK | Descartar o de A | Vale minutos |
| `estado_conversa.usuario_id` | PK | Descartar o de A | Conversa de S é a que vale |
| `perguntas.usuario_id` | nenhum | Descartar as de A | Pertencem à conversa de A |
| `eventos.usuario_id` | nenhum | Mover | Manter as métricas |
| `acoes_executadas.chave` (texto) | PK | Descartar as que contêm o id de A | Marcas de envio de A |
| `agendamentos.chave` (texto) | PK | Descartar as que contêm o id de A | Idem |
| `procrastinate_jobs.args` | — | Apagar os `todo` com `usuario_id` = A; **não** apagar por telefone nem `lock` (agora são de S) | Lembretes de S seguem; tarefas da web não têm lembrete |
| `mensagens_pendentes.remetente` | — | Não mexer | É por telefone e já sai em seguida |
| `whatsapp_link_codes.user_id` / `phone_user_id` | PK / UNIQUE | Apagar ao confirmar | Uso único |
| `whatsapp_link_attempts.user_id` | PK | Descartar o de A | Contador temporário |

`guildas_dias` é visão de `pontos_eventos`. `guildas`, `turmas`, `desafios.id`, `muse_clients` e os pedidos OAuth não apontam para pessoa. As tabelas das salas (0027) vão quebrar o teste de inventário até ganharem regra: é o esperado. As duas tabelas novas saem no APAGAR por `ON DELETE CASCADE`.

## 4. Ordem de travas (uma transação)

conta -> linha do código -> pessoa -> desafio.

1. Ler o código pendente sem trava, para saber as duas contas.
2. `usuarios` das duas, `FOR UPDATE`, na ordem do id (espera o APAGAR, as escritas da web, o card e o aceite do Muse).
3. Linha de `whatsapp_link_codes` `FOR UPDATE`; reler e revalidar (estado, validade, mesmas contas).
4. Travas consultivas `desafios:{id}` das duas (ordem do id), depois `guildas:{id}`.
5. `desafios` envolvidos (participação, dono ou criador de qualquer uma) `FOR UPDATE ORDER BY id`; depois guildas e turmas por id; `sequencias` `FOR UPDATE`.

No recebimento pelo WhatsApp, travar primeiro a linha de `usuarios` de quem enviou (`FOR KEY SHARE`), depois o código.

## 5. O que acontece com o resto

- **Fuso:** vale o de S. Os dias gravados são datas locais e não são convertidos.
- **Fila de lembretes:** jobs de S intactos; de A, apagados.
- **Muse:** ver tabela.
- **Web:** o cookie segue válido e aponta para S. Um pedido em voo com o id de A recebe 401 e funciona ao repetir.
- **Linha provisória:** uma mensagem dela processada no mesmo instante pode deixar estado órfão, que expira; risco aceito.

## 6. Desligar o WhatsApp

Em Conta, com confirmação. A conta continua com o e-mail e os dados: `canal = 'web'`, `telefone` e `horario_checkin` nulos; apagar `estado_conversa`, `perguntas`, jobs pendentes da pessoa, `mensagens_pendentes` do número e códigos de ligação. O vínculo do Muse também sai, porque `MUSE SAIR` só existe no WhatsApp **[proposta]**. Turma e guilda ficam; os envios já ignoram conta sem telefone. A próxima mensagem daquele número começa um cadastro novo. Lembretes antigos não são reagendados ao religar.

## 7. API

| Rota | Resposta |
|---|---|
| `GET /api/whatsapp` | `linked`, `phone_suffix`, `pending {state, expires_at, phone_suffix, merges_accounts}` |
| `POST /api/whatsapp/codigo` | `code`, `message`, `whatsapp_url`, `expires_at`; 409 `whatsapp_ja_ligado`; 429 |
| `POST /api/whatsapp/confirmar` | 204; 409 `nada_para_confirmar` ou `whatsapp_ja_ligado` |
| `POST /api/whatsapp/cancelar` | 204 |
| `POST /api/whatsapp/desligar` | 204 |

Todas exigem cadastro completo. Com a flag desligada não existem.

## 8. Tarefas independentes (arquivos exclusivos)

Contratos, já criados e congelados: `shared/portas/{account_merge,whatsapp_link}.py`, `modulos/contas/providers/whatsapp_link.py`, `apps/worker/whatsapp_link.py`, `apps/api/web/{contratos,composicao}.py`, `settings.py`, `adaptadores/configuracao/settings.py`, `portal/src/lib/api/tipos.ts`, `tests/fakes/whatsapp_link.py`, migração 0028, `pyproject.toml`, `.env.example`, compose.

**(a) Código e casos de uso**
`modulos/contas/{dominio,casos_de_uso,infra}/whatsapp_link.py`, `tests/unit/contas/test_whatsapp_link.py`, `tests/integracao/contas/test_whatsapp_link_sql.py`.
Testes: validade, uso único, limite de erros, só HMAC no banco, recusas, ordem de travas no confirmar.

**(b) Junção em SQL**
`adaptadores/banco/{account_merge,account_merge_rules}.py`, `tests/integracao/juncao/`.
Testes: cada linha da tabela da seção 3; mesmo desafio e mesmo dia (uma participação, um ponto); contagem de tarefas antes e depois; reação cruzada; dono; desfazer tudo em erro no meio; APAGAR concorrente; desligar; inventário.

**(c) Recebimento no WhatsApp**
`shared/conversa/whatsapp_link.py`, `modulos/comandos/fluxos/ligar_whatsapp.py`, `modulos/conversa/app/etapa_comando.py`, `modulos/conversa/textos/*.yaml` (só chaves novas), `apps/worker/composicao.py`, `tests/unit/comandos/test_ligar_whatsapp.py`, `tests/unit/conversa/test_comando_ligar.py`.
Testes: "ligar dentista" segue como tarefa; flag desligada não muda nada; funciona para `novo`; crise vem antes; respostas sem dado da web.

**(d) Rotas e tela**
`apps/api/web/rotas_whatsapp.py`, `portal/src/app/(app)/conta/page.tsx`, `portal/src/components/whatsapp/`, `portal/src/lib/whatsapp.ts` e teste, `tests/unit/api/test_web_whatsapp.py`.

Depois de juntar as quatro: um teste de integração de ponta a ponta (código, mensagem, "1", confirmar) com tarefa marcadora de privacidade, e conferência no navegador.

## 9. Pendência: juntar com as salas (0027)

A `0027_salas` já existe em `bj2/salas-contratos`, mas não nesta branch; por isso a 0028 aponta para `0026_desafios`. Ao integrar: trocar o `down_revision` para `0027_salas` e acrescentar, na tarefa (b), as regras abaixo (sem elas o teste de inventário falha).

| Tabela.coluna | Regra |
|---|---|
| `salas_presencas.usuario_id` | Unir, **antes** de apagar a participação de A (a FK para `participacoes` apaga presenças em cascata); na mesma sessão fica a de S, que herda `resposta` e `respondida_em` de A se não tiver |
| `salas_avisos_ligados.usuario_id` | Unir: ligado se uma das duas ligou |
| `salas_avisos_enviados.usuario_id` | Unir por `(usuario_id, dia)`, para não avisar duas vezes |
| `salas_sessoes.id`, `salas_sessoes.desafio_id`, `salas_presencas.sessao_id`, `salas_presencas.desafio_id` | Não apontam para pessoa (`NOT_A_PERSON`) |

Se o "Fiz" de sessão virar fonte de dia ativo, conferir que sair de um desafio e juntar contas preservam o dia.
