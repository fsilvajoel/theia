# Bora junto: 25 minutos com alguém (entrega 3)

Autoridade: `../specs/2026-12-27-bora-junto-design.md`, seções 2, 4, 5, 6, 7 e 11.
Os contratos já estão no código (commit seguinte a este). **Assinaturas, tipos, tabelas e
`tipos.ts` não mudam**; se uma precisar mudar, pare e avise.

## Regras de produto

1. Uma só sessão aberta por desafio. Quem toca em "Bora junto" entra nela; dois toques
   simultâneos dão uma sessão só.
2. 25 minutos contados pelo servidor. Aberta enquanto `inicio <= agora < fim`; todos terminam juntos.
3. Modo por pessoa: neutro ("Ana está focando", o padrão) ou do assunto, com frase pronta
   (estudos "está estudando", leitura "está lendo", idiomas "está praticando um idioma",
   projeto "está trabalhando no projeto", criacao "está criando algo"). Entrar de novo troca o modo.
4. Só participantes de desafio liberado e em andamento veem e entram. Quem já está numa sessão
   que passa do último dia continua a vê-la até o fim.
5. Resposta final Fiz, Avancei ou Travei: particular, nunca chega ao grupo (nem contagem).
   Vale de `fim` até acabar o dia seguinte dela. Responde uma vez; repetir igual não muda nada.
6. "Fiz" grava o dia em `dias_guardados` (fonte de dia ativo; no total do grupo só no dia seguinte).
   O dia é o do **início** da sessão, no fuso da pessoa.
7. Nenhuma sessão marca ponto. Após sessão do assunto, a web oferece "Marcar o dia".
8. Sair do desafio (ou ser removida, ou apagar a conta) encerra a presença. O "Fiz" já dado continua
   sendo dia ativo dela.
   Também dá para "Sair" durante a sessão: some da lista, sem pergunta final, e pode voltar.
   Sessão vazia deixa de existir. Fechar a aba ou travar o celular não é sair: quem foca
   costuma largar o aparelho.
9. Sozinha: "Você começou. Quem chegar entra com você." Nunca mostrar quem não está lá.
10. Aviso "me avise quando alguém começar": e-mail; desligado por padrão; no máximo 1 por dia;
    das 9h às 21h (21:00 não) no fuso da pessoa; só com 5 minutos ou mais pela frente; desliga pelo
    link do próprio aviso, sem login. O texto não traz apelido:
    assunto "Alguém começou um Bora junto"; corpo "Alguém começou um Bora junto no seu desafio de
    leitura.", o link do desafio e o link para desligar.
11. Nada de texto livre nas tabelas. Flag `SALAS_ATIVAS` (exige `DESAFIOS_ATIVOS`), desligada.

## Comum a todas as tarefas

Regras em `.superpowers/sdd/parte2/regras-comuns.md`. Teste que falha, código, teste verde;
quebre o código em 2 ou 3 pontos e veja o teste cair. Integração só pelo `integracao.sh`, banco
próprio (`bj2_a` ... `bj2_e`). Cada tarefa mexe **só** nos seus arquivos.

Notação dos exemplos: fuso `America/Sao_Paulo` (UTC-3); desafio de leitura, 7 dias, de 27/12/2026
a 02/01/2027, liberado; Ana, Léo e Rui participam; "10:00" é hora local de 28/12.

---

## (a) Regras e casos de uso

**Arquivos:** `src/tehia/modulos/salas/dominio/room.py`, `src/tehia/modulos/salas/casos_de_uso/rooms.py`,
`tests/fakes/rooms.py` (só se o fake estiver errado), `tests/unit/salas/` (novo).

Notas: `enter` faz `lock_user`, `membership(lock=True)`, `current_room`, `create_room` se preciso e
`enter`. `view` usa `unanswered(..., since=now - PENDING_WINDOW)` e filtra por `answer_deadline`.
`room` na vista: sessão atual, se `running` ou se a pessoa está nela. `mark_day`: modo assunto,
`session_day` é hoje ou ontem, dentro do desafio, não antes da entrada e sem marcação.

**Casos:**
- `is_running`: 26/12 falso; 27/12 00:00 verdadeiro; 02/01 23:59 verdadeiro; 03/01 00:00 falso;
  não liberado falso.
- `is_open`: sessão 10:00: 10:00 e 10:24:59 sim; 09:59:59 e 10:25 não.
- Ana abre às 10:00: `entrou`, fim 10:25, ela sozinha. Léo toca às 10:10: mesma sessão, fim 10:25,
  ordem Ana, Léo. Ana toca de novo: `ja_esta`, sem duplicar; com modo `assunto`, passa a `assunto`.
- Rui toca às 10:25: sessão nova, fim 10:50.
- Alheia ou desafio inexistente: `view` `None`, `enter` `nao_encontrado`.
- Desafio encerrado: `enter` `desafio_fora_de_andamento`; `view.running` falso, `room` nulo.
- Sessão aberta 23:50 de 02/01: às 00:05 Ana (dentro) vê; Léo (fora) não vê.
- Resposta: 10:24 `sessao_em_andamento`; 10:25 `ok`; 29/12 23:59 `ok`; 30/12 00:00 `prazo_encerrado`.
- Fiz duas vezes: `ok`, depois `igual`. Fiz e depois Travei: `ja_respondida`.
- Fiz: 28/12 em `kept_days`; Avancei e Travei: nada guardado. Nenhum dos três cria marcação.
- Sessão 23:50 de 28/12, resposta 00:20 de 29/12: guarda 28/12; prazo até 30/12 23:59.
- `mark_day`: assunto sem marcação → 28/12; neutro → nulo; assunto já marcado → nulo.
- Quem não esteve: `nao_encontrado`. Ana sai do desafio: some de `people`, resposta `nao_encontrado`;
  volta a entrar no desafio: continua fora daquela sessão.
- `leave`: Ana e Léo dentro, Ana sai às 10:10: `True`, só Léo na lista, sem `pending` às 10:25.
  Repetir, quem nunca entrou e sair às 10:25: `False`. Léo sai também: sem sessão; Rui toca às
  10:12 e abre outra até 10:37. Trava como `enter` (pessoa, depois desafio).
- `pending`: aparece às 10:25 para quem esteve, some ao responder e após o prazo; Léo nunca vê a de Ana.
- Total do grupo (com `FakeDays` e `group_total`, 4 pessoas): depois do Fiz em 28/12 o total não muda
  em 28/12 e sobe 1 em 29/12.

**Pronto:** casos verdes, `make verificar` verde, nenhum `NotImplementedError` nos dois arquivos.

## (b) SQL, exclusão e concorrência

**Arquivos:** `src/tehia/modulos/salas/infra/repository.py`, `.../infra/exclusao.py`,
`src/tehia/apps/worker/exclusao.py`, `tests/integracao/salas/` (novo, menos `test_migration.py`,
já pronto).

Notas: `lock_user` usa a mesma chave dos desafios (`desafios:{user_id}`, `pg_advisory_xact_lock`).
`membership(lock=True)` trava a linha de `desafios` (`FOR UPDATE`). `create_room`: desliga `vigente`
das vencidas (`fim <= now`) do desafio e insere com `ON CONFLICT DO NOTHING RETURNING`. `keep_day`
grava em `dias_guardados` com `ON CONFLICT DO NOTHING`. Registre `ApagadorSalasSQL` logo após o de
desafios. A referência de semântica é `tests/fakes/rooms.py`.

**Casos (Postgres):**
- Cada método da porta, com os valores de (a); `enter` repetido: uma linha, modo trocado.
- `create_room` com outra aberta: `False`; com a anterior vencida: `True`, uma só `vigente`.
- **Concorrência:** 10 vezes, duas transações (Ana e Léo) fazem a sequência de `enter` ao mesmo
  tempo: 1 linha em `salas_sessoes`, 2 presenças. Sem a trava, o índice parcial ainda recusa a segunda.
- `leave`: apaga a presença; a última a sair apaga a sessão; já respondida: `False`. Uma saindo
  e outra entrando ao mesmo tempo (10 vezes): nunca erro nem presença sem sessão.
- Mesma pessoa, dois toques simultâneos: 1 presença. Duas respostas simultâneas: uma `True`.
- `remove_member` (desafios) apaga presença e resposta; `dias_guardados` continua.
- Apagar o desafio leva sessões e presenças.
- APAGAR completo de Ana: zero linhas dela em presenças, `salas_avisos_ligados`,
  `salas_avisos_enviados` e `dias_guardados`; presenças de Léo intactas.

**Pronto:** integração das salas e a suíte `tests/integracao` inteira verdes.

## (c) Rotas da API web e privacidade

**Arquivos:** `src/tehia/apps/api/web/rotas_salas.py`, `tests/unit/salas_api/` (novo),
`tests/integracao/salas_web/` (novo).

Notas: copiar o padrão de `rotas_desafios.py` (`lock_account`, 404 único, `ApiError`). Modo ou
resposta desconhecidos: 422 `dados_invalidos`. Na resposta, `lock_account` + `lock_user`, contar dias
ativos antes e depois (`celebration`, `current_streak`) como em `_change_mark`. Eventos:
`sala.entrou` (dados `{}`) só em `entrou`; a resposta **não** vira evento nem log. Nos testes de
unidade, substitua os métodos de `RoomService`/`RoomNotices` por monkeypatch: não dependa de (a) e
(e). A integração roda depois de juntar (a), (b) e (e).

**Casos:**
- Flag desligada: as 7 rotas dão 404; com `DESAFIOS_ATIVOS`, o resto não muda.
- Sem sessão: 401 (menos `/api/avisos/desligar`). Sem `Origin`: 403.
- Desafio alheio, inexistente e `abc` como id: 404 idênticos. O mesmo para sala.
- `sair`: 204 dentro; 404 repetida, alheia ou encerrada. Não vira evento.
- `{"mode": "video"}` e `{"answer": "talvez"}`: 422. Campo extra: 422.
- Cada `EnterStatus` e `AnswerStatus` vira o status HTTP e o código certos (`igual` é 200).
- `desligar` com token inválido: 404; válido: 204, duas vezes.
- **Privacidade (integração):** Ana cria a tarefa `MARCADOR-SECRETO-7731` para hoje 14:07, conclui
  e responde "travei" numa sessão. Nas respostas de Léo (`/sala`, `/sala/entrar`, `/desafios/{id}`)
  não aparecem o marcador, `14:07`, `travei`, `avancei`, `fiz`, e-mail nem id de usuário.
- Léo não vê `pending` de Ana. Rui, que não entrou, não aparece em `people`.

**Pronto:** unidade verde já; integração verde depois de juntada; `make verificar` verde.

## (d) Telas do portal

**Arquivos:** tudo em `portal/src/` menos `lib/api/tipos.ts`. Esperados: `components/sala/` (novo),
`lib/sala/` (novo, com testes), `app/(app)/desafios/[id]/sala/page.tsx`,
`app/avisos/desligar/page.tsx`, `components/desafio/tela-desafio.tsx`, `app/(app)/conta/page.tsx`,
`lib/sessao.ts` (e teste).

Notas: botão "Bora junto" na tela do desafio; consulta a cada 15 s (`useConsulta`); relógio a partir
de `ends_at` e `server_now` (não do relógio do aparelho); neutro já escolhido; `GET .../sala` 404
esconde o botão; `GET /api/avisos` 404 esconde a opção na Conta. A página de desligar é pública
(incluir em `destinationFor`), lê o token de `#token` e só desliga no clique de um botão. Sem teste
de componente; teste a lógica.

**Casos (lógica):**
- Restante: `ends_at` 13:25:00Z, `server_now` 13:10:30Z → "14:30"; passado o fim → "00:00", nunca
  negativo; aparelho adiantado 1 h dá o mesmo resultado.
- Frases: neutro "Ana está focando"; assunto em leitura "Ana está lendo"; as 5 da regra 3.
- Só eu (`am_in` e 1 pessoa): "Você começou. Quem chegar entra com você."
- `am_in`: botão "Sair", que volta à tela do desafio; 404 ao sair só atualiza a tela.
- `pending` preenchido: três botões Fiz, Avancei, Travei; `mark_day` preenchido: "Marcar o dia".
- `destinationFor(null, "/avisos/desligar")` → `null`.

**Pronto:** `pnpm typecheck && pnpm lint && pnpm test && pnpm build` verdes; textos sem gênero
presumido; nenhum número de ausentes na tela.

## (e) Aviso "me avise quando alguém começar"

**Arquivos:** `src/tehia/modulos/salas/dominio/notice.py`, `.../casos_de_uso/notify.py`,
`.../infra/notices.py`, `src/tehia/apps/worker/salas_avisos.py` (novo),
`src/tehia/apps/worker/composicao.py`, `tests/unit/salas_avisos/`, `tests/integracao/salas_avisos/`.

Notas: tarefa periódica a cada minuto, registrada só com `SALAS_ATIVAS`. Ela chama `claim_due`,
**confirma a transação** e então envia pelo `SmtpEmail`; falha em um envio não para os outros nem é
repetida, e o log não leva e-mail nem token. `claim_due` também chama `purge(hoje - 7 dias)`.
Link: `{WEB_URL_BASE}/avisos/desligar#{token}`; segredo `WEB_SEGREDO`. O e-mail vem de `acessos`
(`tipo = 'email'`; com mais de um, o menor).

**Casos:**
- `may_notify`: 08:59 não; 09:00 sim; 20:59 sim; 21:00 não; fim em 5 min sim, em 4:59 não; desafio
  encerrado não. Pessoa em `Europe/Lisbon` às 21:30 de lá (18:30 em São Paulo): não.
- Token: ida e volta; um caractere trocado, outro segredo, vazio e sem ponto → `None`.
- `claim_due`: desligado (padrão) → 0; ligado → 1; segunda chamada no mesmo dia → 0; segunda sessão
  no mesmo dia, em outro desafio → 0; no dia seguinte → 1. Duas sessões juntas → 1 e-mail.
- Quem abriu ou já está na sessão não recebe; sessão sem ninguém presente não avisa.
- `unsubscribe`: desliga; repetir devolve `True`; depois não recebe.
- Corpo sem apelido, sem e-mail de terceiro.
- SQL: `candidates` com os filtros da porta; `claim` simultâneo dá um `True`; `purge`.

**Pronto:** casos verdes, `make verificar` e integração verdes, flag desligada não registra tarefa.

## Ordem

As cinco correm em paralelo. Juntar: (a), (b), (e), (c), (d). Depois: suíte inteira, integração e o
caminho abrir, entrar, responder, marcar no navegador, com duas contas.
