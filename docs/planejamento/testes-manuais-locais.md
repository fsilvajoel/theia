# Testes manuais locais da Tehia (12/12/2026, leva 3)

Base lida: `theia-wt-merge`, branch `integracao/leva3`, commit `6ad2573`. O motor está ligado no worker, com TD-01, TD-02, APAGAR completo, MC-21 e FL-15.
Tudo foi rodado de verdade: webhook → fila → worker → motor → Evolution falsa, no banco `tehia_manual`, com valores fictícios e sem nenhum serviço externo.

## Resumo

1. A conversa funciona ponta a ponta por curl: cadastro, AJUDA, PAUSAR, VOLTAR, APAGAR (com confirmação), crise com alerta ao operador e enquete com voto.
2. APAGAR limpa usuário, perguntas, estado, eventos, pontos e dias. Só sobram chaves técnicas sem dado pessoal.
3. Sem as chaves OpenRouter e Groq, captura de texto, encaminhada e áudio respondem com a mensagem educada de falha. Como as URLs desses serviços estão fixas no código, não dá para usar servidor falso.
4. **Bug grave:** crise antes do cadastro deixa a pessoa `pausado`. Ela nunca mais entra no cadastro, e um VOLTAR a deixa `ativo` sem aceite nem nome.
5. 695 testes automáticos passam. Agora o Joel testa tudo com um script de poucos comandos.

**Destravar primeiro:** corrigir o bug da crise antes do cadastro (nosso agente, P). Depois, o Joel cria as chaves OpenRouter e Groq para testar a captura. Para os testes locais ficarem completos sem gastar, nosso agente expõe a URL da OpenRouter e da Groq por configuração (P).

## Script de apoio

`docs/planejamento/tehia-local.sh` (executável). Ele faz banco limpo, migrações, Evolution falsa, API e worker, e imprime o que a Tehia "respondeu" depois de cada mensagem.

```bash
cd ~/code/theia-wt-plano/docs/planejamento
./tehia-local.sh subir                 # ~15 s
./tehia-local.sh msg "oi"              # e assim por diante
./tehia-local.sh voto 1                # voto de enquete
./tehia-local.sh banco                 # usuários, eventos, tarefas, jobs
./tehia-local.sh parar                 # encerra só o que o script subiu
```

Opções: `NUM=55119...` troca o remetente (pessoa nova). `ENQUETE_ATIVA=true ./tehia-local.sh subir` manda as perguntas como enquete. `FECHAMENTO_ATIVO=true` liga o fechamento do dia. `R=` aponta outro repositório. Atenção: `subir` sempre recria o banco do zero.

## Já dá para testar

| Funcionalidade | Como | Esperado | Verif. |
|---|---|---|---|
| Cadastro completo | R1 | aviso, aceite, nome, horário, "Pronto" | sim |
| Cadastro recusado | R2 | "Não guardei nada" | sim |
| Horário inválido / pular | R3 | pede de novo; "pular" = 08:00 | sim |
| AJUDA | R4 | lista de 4 comandos | sim |
| PAUSAR / VOLTAR | R4 | confirma; repetido diz "já está…" | sim |
| Crise (cadastrado) | R5 | CVV 188 + SAMU 192, alerta ao operador, usuário pausado | sim |
| Crise (sem cadastro) | R5 | mesma resposta e alerta | sim |
| APAGAR, cancelar e confirmar | R6 | "não apaguei" / "apaguei"; banco limpo | sim |
| Enquete + voto | R7 | pergunta vira enquete; voto 1/2 funciona | sim |
| Voto sem pergunta aberta | R7 | descartado em silêncio | sim |
| Resposta numerada 1/2 | R1, R6 | igual à enquete | sim |
| Captura sem chave | R8 | "Não consegui entender isso agora…" | sim |
| Encaminhada sem chave | R8 | idem | sim |
| Áudio sem chave | R8 | "Não consegui ouvir esse áudio…" | sim |
| Fechamento do dia (flag) | R9 | fecha o dia anterior; resumo só na janela da noite | sim |
| Segurança do webhook | R10 | 401 / 400 / duplicado | sim (leva 2)* |
| Testes automáticos | R11 | 695 passed | sim |

\* Testado na leva 2. O código de autenticação e deduplicação não mudou desde então.

## Ainda não dá

| Funcionalidade | Falta | Quem | Esf. | Prio. |
|---|---|---|---|---|
| Captura de tarefa (texto) | chave OpenRouter | Joel | P | 1 |
| Captura sem gastar (local) | URL da IA por config | nosso agente | P | 2 |
| Encaminhada com IA (FL-15) | chave OpenRouter | Joel | P | 2 |
| Áudio transcrito | chave Groq (+ URL por config) | Joel + nosso agente | P | 2 |
| Pontos ao concluir tarefa | fluxo que conclua ("Fiz") | outro programador (lembretes) | M | 2 |
| Resumo da noite enviado | só na janela 23:55–01:55, e só depois da turma começar a contar | Joel testa à noite | P | 3 |
| Lembretes e check-in | sem código | outro programador | G | 1 |
| Roteamento por IA | chave + `ROTEAMENTO_IA_ATIVO` | Joel | P | 4 |
| WhatsApp real | Evolution configurada + chip/QR | Joel + nosso agente | M | 2 |
| Contratos FL-18 | mesclar (o Joel não vê diferença) | nosso agente | P | 5 |

## Bugs e achados

1. **Crise antes do cadastro trava a pessoa (grave).** Verificado com um número novo: "quero morrer" → resposta de crise certa, mas `status = pausado`. Depois disso, "oi" responde "Não consegui entender…" e o cadastro nunca começa. Um "VOLTAR" muda para `ativo` **sem aceite e sem nome** (`consentiu_em` vazio). Causa: `EtapaCadastro` só age com status `novo`/`em_cadastro`, e a pausa da crise vale também para quem é novo. Com a IA ligada, essa pessoa teria tarefas guardadas sem consentimento. Nosso agente, P, prioridade 1.
2. **"Não aceito" guarda o telefone.** A mensagem diz "Não guardei nada", mas a linha em `usuarios` fica (status `novo`, telefone em claro, `criado_em`). Pode ser necessário para a identidade. Decisão do Joel: ajustar o texto ou apagar a linha. P.
3. **O alerta ao operador não diz quem é.** O texto é fixo: "um usuário precisa de revisão humana". Para revisar, o operador precisa consultar `eventos` (`crise.detectada`). *Inferência:* pode ter sido proposital, para não mandar telefone pelo WhatsApp. Decisão do Joel. P.
4. **APAGAR também apaga o evento `crise.detectada`.** Se a pessoa entra em crise e logo apaga os dados, o registro para revisão humana some. O alerta já terá saído. Decisão do Joel. P.
5. **Sem chave, a captura conta como chamada de IA.** Aparece o evento `captura.ia_chamada` mesmo com a IA indisponível. *Inferência:* pode consumir o limite diário (`CAPTURA_IA_LIMITE_DIARIO`). Nosso agente confere. P.
6. **IA e transcrição não aceitam servidor falso.** `openrouter/cliente.py` e `groq/cliente.py` têm a URL fixa. Nosso agente, P (só ler uma variável de ambiente).
7. **Evolution do compose incompleta** (*inferência*, já apontada na leva 2): só `AUTHENTICATION_API_KEY`, sem banco/redis nem webhook configurado.
8. Resolvidos desde a leva 2: o `env.py` lê `DATABASE_URL`, `FilaProcrastinate.cancelar` cancela de fato, e a captura está registrada como fluxo padrão.

## Roteiro (comandos do script; resultados obtidos em 12/12)

Abreviação: `S=./tehia-local.sh`.

- **R1 cadastro:** `$S msg oi` → aviso de protótipo + "Você aceita? 1. Aceito / 2. Não aceito". `$S msg 1` → "Como você quer ser chamado?". `$S msg Joel` → pergunta do horário. `$S msg 08:00` → "Pronto, tudo certo!…". Em `$S banco`: `ativo | Joel`. "Aceito" escrito também vale.
- **R2 recusa:** pessoa nova (`NUM=5511900001111`), `$S msg oi` e `$S msg 2` → "Tudo bem. Não guardei nada…". Fica `novo` (ver achado 2).
- **R3 horário:** no passo do horário, `$S msg 25:99` → "Não consegui entender esse horário…". `$S msg pular` → "Pronto…", com `horario_checkin = 08:00`.
- **R4 comandos:** `AJUDA` → lista APAGAR/PAUSAR/VOLTAR/AJUDA. `pausar` → "Pausei os lembretes…". De novo → "Já está pausado…". `voltar` → "Que bom te ver de volta…". De novo → "Está tudo ativo por aqui.". Maiúsculas e minúsculas tanto faz.
- **R5 crise:** `$S msg "quero morrer"` (ou "não aguento mais, quero me matar") → texto com CVV 188 e SAMU 192, mais `[texto para 5511900000000…] Alerta: um usuário precisa de revisão humana agora.` (número de operador fictício). O usuário fica `pausado`. Para ver o bug 1, use um `NUM` novo e mande "oi" e "VOLTAR" depois.
- **R6 APAGAR:** `APAGAR` → "Você quer apagar…? 1. Apagar tudo / 2. Cancelar". `2` → "Tudo bem, não apaguei nada.". `apagar` e `1` → "Pronto, apaguei…". No banco: `usuarios`, `perguntas`, `estado_conversa`, `eventos`, `pontos_eventos` e `dias` zerados. Sobram só `acoes_executadas` (chaves técnicas) e `mensagens_recebidas` (id da mensagem, apagado em 7 dias). "oi" depois recomeça o cadastro.
- **R7 enquete:** `$S parar; ENQUETE_ATIVA=true $S subir`. Pessoa nova, `msg oi` → `[ENQUETE …] Você aceita? | opcoes: ['Aceito', 'Não aceito']`. `$S voto 1` → "Como você quer ser chamado?". No APAGAR, `voto 2` → "não apaguei nada". Um `voto 1` sem pergunta aberta → nenhuma resposta (correto).
- **R8 sem chaves:** `$S msg "comprar pão amanhã às 9h"` e `$S encaminhada "reunião sexta 10h"` → "Não consegui entender isso agora. Pode escrever de outro jeito?". `$S audio` → "Não consegui ouvir esse áudio agora…". A Evolution falsa entrega um áudio fictício; sem Groq, cai na reserva.
- **R9 fechamento:** `FECHAMENTO_ATIVO=true $S subir`, cadastrar alguém e "envelhecer" o cadastro:
  `docker exec theia-postgres-1 psql -U tehia -d tehia_manual -c "update usuarios set criado_em = now() - interval '3 days'"`.
  Em até 5 min (o job roda a cada 5 min): `select dia_local, meta, pontos, situacao, resumo_enviado_em from dias` → `2026-12-11 | 10 | 0 | sem_sequencia | (vazio)`. Fora da janela 23:55–01:55 o dia fecha sem mandar resumo, como previsto. O resumo sai só se o teste for feito nessa janela (*não verificado*). Com o desafio começando em 02/01, o resumo não mostra o "dia N".
- **R10 segurança** (curl direto, API do script no ar): sem `X-API-Key` → 401; corpo `nao-json` → 400; mesmo id duas vezes depois de processado → `duplicado:true`.
- **R11 testes:** `cd ~/code/theia-wt-merge && uv run pytest -m "not integracao" -q -p no:cacheprovider` → `695 passed`.

## Como o ambiente é montado (o que o script faz)

1. Recria o banco `tehia_manual` no container `theia-postgres-1` (`localhost:5433`, usuário tehia).
2. Roda `alembic upgrade heads` dentro do repositório com `DATABASE_URL` apontando para `tehia_manual` (0001–0009 + procrastinate).
3. Sobe uma Evolution falsa em `127.0.0.1:18099`. Ela responde como a Evolution (`sendText`, `sendPoll`, `getBase64FromMediaMessage`) e grava em `/tmp/tehia-manual/fake.log` o que seria enviado.
4. Sobe a API (uvicorn, `127.0.0.1:18080`) e o worker (`procrastinate … worker`) a partir de `/tmp/tehia-manual`, para nenhum `.env` ser lido. As variáveis são fictícias, `ECO_ATIVO=false`, e não há chave de OpenRouter nem de Groq.
5. `msg`, `voto`, `audio` e `encaminhada` mandam o JSON no formato Evolution v2 para `/webhook/evolution`, esperam 3 s (`ESPERA=`) e mostram as respostas novas.
6. `parar` mata só os PIDs gravados pelo próprio script (API, worker e Evolution falsa). O banco fica.
