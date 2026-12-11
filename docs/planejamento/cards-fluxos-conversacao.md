# Cards dos fluxos de conversação (onboarding, comandos, perguntar, captura)

_Planejamento de 11/12/2026. Nada de código aqui. Legenda: [I] inferência, [verificar] confirmar. Rascunho do Nemotron, reconciliado pelo Claude com o "Contrato final" de `docs/planejamento/cards-motor-conversacao.md` (frente 1, cards MC-xx)._

**Status: Proposto**, aguarda aceite do Joel.

## 1. Resumo

Frente 2: os **fluxos** e **adaptadores** que rodam sobre o motor de conversação. O motor (roteador, estado, executor, guarda de crise, pacote de textos, interpretação de resposta de opção) é a frente 1 e **não** está aqui.

**O que o motor já faz e esta frente não repete:** a etapa de resposta de opção (MC-12) interpreta voto, número 1 a 4 e texto exato, com "primeira resposta vale"; a etapa de comandos (MC-13) reconhece APAGAR, PAUSAR, VOLTAR e AJUDA e inicia o fluxo de mesmo nome; o `ProcessarEntrada` (MC-16) transcreve o áudio pela `TranscricaoPort` antes de rotear, então **não existe fluxo próprio de áudio**.

**O que esta frente entrega:**
1. As 3 portas que o motor deixou para ela: `PerguntasPort`, `IdentidadePort`, `PausaPort`.
2. Fluxos com nomes reservados pelo motor: `onboarding`, `captura`, `apagar`, `pausar`, `voltar`, `ajuda` (`lembrete` é da frente 3).
3. Adaptadores: Evolution (`sendPoll`, voto, encaminhada), Groq, OpenRouter (inclui `classificar_intencao`, pedido pela MC-14).

**Convenções vindas do motor (valem para todos os cards):**
- Tipos em `tehia.shared.conversa` (`Entrada`, `Acao`, `EstadoConversa`, `Contexto`, `Fluxo`); fluxos herdam `FluxoPorPassos` (MC-04). `iniciar` e `tratar` são `async`.
- Fluxos só devolvem `Acao`; nunca chamam canal, fila ou banco direto. Texto ao usuário é `ChaveTexto`; todos os textos ficam em `src/tehia/modulos/conversa/textos/pt_br.toml` (MC-03), com chaves `onboarding.*`, `captura.*`, `comandos.*`.
- Módulos não importam outros módulos (import-linter). A comunicação é pelas portas em `shared/portas/`.
- Regras de produto: nenhum dado de saúde (a bateria do dia é P1 atrás de flag e **não** entra aqui); nunca alegar tratar TDAH; tom acolhedor, sem culpa, frases curtas; respostas numeradas 1/2/3; resposta interpretada por código, sem IA.

## 2. Cards

Gate geral (todo card): `make verificar` e `! grep -rnw 'Any' src/`. Marcador `integracao` roda um worker por vez.

| # | Subtarefa | Arquivos | Aceite | Gate específico | Depende |
|---|---|---|---|---|---|
| FL-01 | ADRs 0025–0027 [I]: pergunta como enquete com reserva numérica; dado enviado ao LLM e pseudonimização; captura de encaminhada sem persistir o original (rascunho Nemotron, auditoria Claude) | `docs/adrs/0025…0027` | seguem a ADR 0001; status `proposed` até o Joel aceitar | `grep -L '^status:' docs/adrs/002[5-7]*.md` vazio | Joel aceita |
| FL-02 | `PerguntasPort`: tabela `perguntas`, repositório e implementação | `migrations/versions/<rev>_perguntas.py`, `src/tehia/modulos/perguntas/pergunta/{dominio,providers,infra}/…`, `tests/contrato/test_perguntas.py` (acrescenta a implementação real ao teste da MC-02) | `perguntas(id, usuario_id, fluxo, id_mensagem_canal, opcoes, criada_em, expira_em, respondida_em)`; `registrar`, `por_id`, `aberta_mais_recente` (ignora expirada e respondida), `marcar_respondida` (1ª `True`, 2ª `False`); 2 a 4 opções; migração sobe e desce | `uv run pytest -m integracao tests/integracao/perguntas -q` e `uv run pytest tests/contrato/test_perguntas.py -q` | MC-02, MC-05, S6; novo módulo `perguntas` entra no import-linter (MC-20) |
| FL-03 | `IdentidadePort` e módulo `usuarios` | `migrations/versions/<rev>_usuarios.py`, `src/tehia/modulos/usuarios/usuario/{dominio,providers,infra}/…`, `tests/contrato/test_identidade.py` | tabela `usuarios` (telefone, nome, fuso, horario_checkin, status, consentiu_em); `identificar` cria usuário `novo` se não existir (2× = mesmo id); `por_id`; telefone nunca em log | `uv run pytest -m integracao tests/integracao/usuarios -q` e `uv run pytest tests/contrato/test_identidade.py -q` | MC-02, MC-05, S6 |
| FL-04 | Fluxo `onboarding` | `src/tehia/modulos/usuarios/fluxos/onboarding.py`, textos `onboarding.*` em `pt_br.toml`, `tests/unit/usuarios/test_onboarding.py` | `FluxoPorPassos` com aviso de protótipo, consentimento (1 Aceito · 2 Não aceito), nome, horário do check-in (padrão 08:00 se não responder, ver pergunta 3); sem consentimento nada é gravado e o fluxo encerra; ao fim `Acao` de atualizar status (via caso de uso do módulo) e `RegistrarEvento("onboarding.concluido")`; nenhuma palavra de saúde | `uv run pytest tests/unit/usuarios/test_onboarding.py -q` | MC-04, FL-03 |
| FL-05 | `PausaPort` e fluxos `pausar` e `voltar` | `src/tehia/modulos/usuarios/…/pausa.py`, `src/tehia/modulos/comandos/fluxos/{pausar,voltar}.py`, textos `comandos.pausar.*`, `comandos.voltar.*`, `tests/contrato/test_pausa.py`, `tests/unit/comandos/test_pausar_voltar.py` | PAUSAR: `Pausar(motivo="pedido")` + `Cancelar` dos lembretes pendentes (chaves vindas da consulta `lembretes_do_usuario`, ver nota) + confirmação; VOLTAR: status `ativo` + confirmação; PAUSAR 2× é idempotente; a implementação de `PausaPort` serve também à crise (MC-11) | `uv run pytest tests/contrato/test_pausa.py tests/unit/comandos -q` | MC-02, MC-04, FL-03 |
| FL-06 | Fluxos `apagar` e `ajuda` | `src/tehia/modulos/comandos/fluxos/{apagar,ajuda}.py`, textos `comandos.apagar.*`, `comandos.ajuda.*`, `tests/unit/comandos/test_apagar_ajuda.py` | APAGAR pede confirmação por `Perguntar` (1 Apagar tudo · 2 Cancelar); só "1" apaga; exclusão dos dados do usuário por caso de uso do módulo `usuarios` e do estado (`LimparEstado`), mensagem final sem prometer além do apagado; AJUDA lista os comandos em frases curtas | `uv run pytest tests/unit/comandos/test_apagar_ajuda.py -q` | MC-04, FL-03; decisão da pergunta 1 |
| FL-07 | Evolution: `sendPoll` com reserva numérica | `src/tehia/adaptadores/evolution/{enquetes,cliente}.py`, `tests/unit/evolution/test_enquetes.py` | `perguntar` envia enquete de escolha única (2 a 4 opções); se a Evolution recusar ou a flag de enquete estiver desligada, envia texto numerado "1 Fiz · 2 Adiar…"; devolve `ReciboEnvio` com o id da mensagem | `uv run pytest tests/unit/evolution/test_enquetes.py tests/contrato -q` com `httpx.MockTransport` | S8 |
| FL-08 | Evolution: leitura do voto | `src/tehia/adaptadores/evolution/normalizador.py`, `tests/unit/evolution/fixtures/voto_*.json`, `tests/unit/evolution/test_normalizador_voto.py` | `normalizar` devolve `RespostaOpcao` com o índice da opção votada, sem texto livre; voto trocado ou retirado = `Ignorada`; payload real da W0 (task 2.1) substitui a fixture quando existir | `uv run pytest tests/unit/evolution/test_normalizador_voto.py -q` | FL-07; payload real do Joel [verificar] |
| FL-09 | Schema de extração de tarefas | `src/tehia/modulos/captura/dominio/schema_extracao.py`, `tests/unit/captura/test_schema_extracao.py` | modelo Pydantic só na borda: `TarefaExtraida(descricao ≤ 120, quando: datetime \| None, peso: 1\|3\|5)` e lista de até 10; descarta item inválido e acusa o motivo; "quando" sem fuso é recusado | `uv run pytest tests/unit/captura/test_schema_extracao.py -q` e `uv run mypy --strict src/tehia/modulos/captura` | S4 (`IAPort`) |
| FL-10 | Prompt de extração e pseudonimização | `src/tehia/modulos/captura/prompts/extrair_tarefas.md`, `src/tehia/modulos/captura/dominio/pseudonimizar.py`, `tests/unit/captura/test_prompt_extracao.py` | prompt versionado com `{texto}`, `{agora_iso}`, `{fuso}`; telefone e e-mail do texto viram marcadores antes do envio; teste de snapshot do prompt renderizado e de "ISO com fuso" para "amanhã 9h" | `uv run pytest tests/unit/captura/test_prompt_extracao.py -q` | FL-09 |
| FL-11 | Caso de uso `ExtrairTarefas` (IA, custo e limite diário) | `src/tehia/modulos/captura/casos_de_uso/extrair_tarefas.py`, `tests/unit/captura/test_extrair_tarefas.py` | usa `IAPort`, valida com o schema, 1 nova tentativa se o JSON for inválido; respeita o limite diário (`ConfiguracaoPort`, ver pergunta 2) e registra custo via `EventosPort`; erro ou limite = `Err` para o fluxo responder "não consegui entender" | `uv run pytest tests/unit/captura/test_extrair_tarefas.py -q` com `FakeIA` | FL-09, FL-10, MC-02 |
| FL-12 | Fluxo `captura` (texto e áudio transcrito) | `src/tehia/modulos/captura/fluxos/captura.py`, textos `captura.*`, `tests/unit/captura/test_captura.py` | texto livre sem fluxo ativo (padrão do roteador, MC-09) entra em `captura`; extrai → `Perguntar` (1 Salvar · 2 Mudar · 3 Descartar) com validade de 12 h e data absoluta; Salvar persiste tarefas e `Agendar` o 1º toque; Mudar volta a pedir o texto; Descartar `LimparEstado`; expirada = nada salvo; crise já foi tratada antes (MC-11) | `uv run pytest tests/unit/captura/test_captura.py -q` | MC-04, FL-11, FL-13, MC-09 |
| FL-13 | Persistência de tarefa (`tarefas`) | `migrations/versions/<rev>_tarefas.py`, `src/tehia/modulos/captura/tarefa/{dominio,providers,infra}/…`, `tests/integracao/captura/test_tarefas.py` | `tarefas(id, usuario_id, texto, origem texto\|audio\|encaminhada, status, peso, quando)`; nenhum texto original de encaminhada nem áudio é gravado; migração sobe e desce | `uv run pytest -m integracao tests/integracao/captura -q` | MC-05, S6 |
| FL-14 | Evolution: detectar mensagem encaminhada | `src/tehia/adaptadores/evolution/normalizador.py`, `tests/unit/evolution/fixtures/encaminhada_*.json`, `tests/unit/evolution/test_normalizador_encaminhada.py` | `MensagemRecebida.encaminhada=True` com `isForwarded` ou `forwardingScore > 0`; nome e número do remetente original nunca são lidos; sem a marca, `False` | `uv run pytest tests/unit/evolution/test_normalizador_encaminhada.py -q` | S8 |
| FL-15 | Captura de encaminhada (variante do fluxo `captura`) | `src/tehia/modulos/captura/fluxos/captura.py`, textos `captura.encaminhada.*`, `tests/unit/captura/test_captura_encaminhada.py` | encaminhada **sempre** pede confirmação, mesmo com uma só tarefa; "agora" do prompt é `recebida_em`; "amanhã" vira data absoluta na confirmação; teste inspeciona as tabelas depois e não acha o texto original | `uv run pytest tests/unit/captura/test_captura_encaminhada.py -q` | FL-12, FL-13, FL-14 |
| FL-16 | Adaptador Groq (`TranscricaoPort`) | `src/tehia/adaptadores/groq/{cliente,transcricao}.py`, `tests/unit/groq/test_transcricao.py` | `whisper-large-v3-turbo`; bytes em memória, nunca em disco nem em log; erro ou cota = `Err` tipado (o motor responde `geral.audio_falhou`); reserva Cloudflare Workers AI só como porta nomeada, sem implementar [I] | `uv run pytest tests/unit/groq tests/contrato -q` com `httpx.MockTransport`; `grep -rn "open(" src/tehia/adaptadores/groq` vazio | S4, ADR 0012 |
| FL-17 | Adaptador OpenRouter (`IAPort`), com `classificar_intencao` | `src/tehia/adaptadores/openrouter/{cliente,ia}.py`, `tests/unit/openrouter/test_ia.py` | `completar(prompt, schema)` com GPT Luna e Gemma de reserva (ADR 0011); saída JSON validada com Pydantic; timeout; `classificar_intencao(texto, intencoes) -> str \| None` (pedido pela MC-14) devolve só nome da lista; chave em `SecretStr` | `uv run pytest tests/unit/openrouter tests/contrato -q` com `httpx.MockTransport` | S4, ADR 0011 |
| FL-18 | Contratos de adaptadores (`CanalPort.perguntar`, `TranscricaoPort`, `IAPort`) | `tests/contrato/test_canal_perguntar.py`, `test_transcricao.py`, `test_ia.py` | o mesmo teste roda contra o fake e o adaptador de cada porta | `uv run pytest tests/contrato -q` | FL-07, FL-08, FL-16, FL-17 |
| FL-19 | Registro dos fluxos no worker | `src/tehia/apps/worker/composicao.py`, `tests/unit/worker/test_registro_fluxos.py` | `RegistroFluxos` com `onboarding`, `captura`, `apagar`, `pausar`, `voltar`, `ajuda` e o mapa de comandos e regras; nomes batem com os reservados; falta de fluxo = teste vermelho | `uv run pytest tests/unit/worker/test_registro_fluxos.py -q` | MC-17, FL-04, FL-05, FL-06, FL-12 |
| FL-20 | Ponta a ponta dos fluxos | `tests/integracao/conversa/test_fluxos_ponta_a_ponta.py` | Postgres real + fakes: número novo → onboarding completo → texto "comprar pão amanhã" → confirmação → tarefa salva; PAUSAR e VOLTAR; APAGAR confirmado; mesma mensagem 2× = 1 resposta | `uv run pytest -m integracao tests/integracao/conversa/test_fluxos_ponta_a_ponta.py -q` | FL-19, MC-21 |

Nota ao FL-05: o cancelamento dos lembretes pendentes precisa listar as chaves de agendamento do usuário. Os lembretes são da frente 3; até lá o fluxo `pausar` só muda o status, e a fila (frente 3) consulta o status antes de enviar [I].

## 3. Paralelismo

Máximo de 4 workers; integração e migração um por vez. Com a MC-04 pronta:

| Onda | Cards | Observação |
|---|---|---|
| A (sem motor) | FL-07, FL-09, FL-14, FL-16, FL-17 | só dependem das portas (S4) e do Evolution (S8) |
| B (precisa MC-02, MC-05) | FL-02, FL-03, FL-13 | migrações e portas de persistência, uma por vez |
| C (precisa MC-04 e a onda B) | FL-04, FL-05, FL-06, FL-10, FL-11, FL-08 | fluxos de usuário e extração |
| D | FL-12, FL-15, FL-18 | captura completa e contratos |
| E (precisa MC-17, MC-21) | FL-19, FL-20 | integração; o ponto de congelamento do W1 |

Estimativa [I]: ~35 h de worker nos 20 cards; com 4 workers, cerca de 2 dias corridos depois da MC-04. O caminho crítico é MC-01…MC-04 → FL-03 → FL-04 → FL-12 → FL-19 → FL-20.

## 4. Fora desta frente (backlog da frente 3, agendador e pontuação)

Tirados do rascunho original por serem de outra frente ou por conflito de regra:
- check-in da manhã (disparo proativo no horário do usuário). **Sem** opções de humor; a bateria do dia é P1 atrás de flag e decisão já tomada (11/12);
- recuperação de atrasos até 2 h sem rajada;
- teto inteligente (2 lembretes sem resposta seguidos reduzem o ritmo);
- eventos de domínio e tabela `eventos`: já são a MC-15, com nomes em pt-BR (`opcao.ignorada`, `rota.decidida`…); os fluxos só usam `RegistrarEvento`.

## 5. Perguntas ao Joel

1. **APAGAR:** apagar as linhas do usuário no banco basta (sem dado de saúde nesta fase) ou quer destruir uma chave de criptografia por usuário (crypto-shredding do motor)? Recomendo apagar as linhas e `LimparEstado`, pois a base não guarda dado sensível. (FL-06)
2. **Limite diário de chamadas de IA por pessoa:** 20 está bom? (FL-11)
3. **Horário padrão do check-in** quando a pessoa não responde no onboarding: 08:00 de Brasília? (FL-04)
4. **Termo de consentimento:** o texto das 2 finalidades (serviço e pesquisa) vem do termo de uso que você está preparando, e o onboarding só pode ser fechado depois dele. (FL-04)
