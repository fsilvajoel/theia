# Auditoria de Código vs Especificações — Projeto Tehia

**Data:** 2026-12-13  
**Escopo:** Confrontação de 8 mudanças em `openspec/changes/` com o código-fonte real do Tehia  
**Resultado:** 0/83 tarefas com evidência de implementação funcional verificada

---

## Mudanças Auditadas

| Change | Total | Concluídas | Pendentes | Status |
|--------|-------|------------|-----------|--------|
| `clarificacao-conversacional-limitada` | 10 | 0 | 10 | 0/10 |
| `deploy-coolify-go-live` | 9 | 0 | 9 | 0/9 |
| `desafio-ano-novo-2027` | 42 | 0 | 42 | 0/42 |
| `flag-bateria-ativa` | 7 | 0 | 7 | 0/7 |
| `gerenciamento-configuracoes-operacionais` | 14 | 0 | 14 | 0/14 |
| `governanca-prompts-guardrails-ia` | 13 | 0 | 13 | 0/13 |
| `lembrete-tres-toques` | 10 | 0 | 10 | 0/10 |
| `revisao-lista-crise` | 8 | 0 | 8 | 0/8 |
| **Total** | **83** | **0** | **83** | **0/83** |

---

## Detalhes por Change

### 1. clarificacao-conversacional-limitada (0/10)

**Tarefas pendentes:**
- 1.1: Limite máximo, faixa configurável e efeito de encerramento — não implementado
- 1.2: Chave tipada de limite por etapa em `ConfiguracaoPort` — não implementado
- 2.1: Contador idempotente por fluxo e etapa — não implementado
- 2.2: Campos requeridos e critérios de progresso validado — não implementado
- 2.3: Encerramento seguro sem persistir candidatos — não implementado
- 3.1: Textos localizados de clarificação e encerramento — não implementado
- 3.2: Registro de contagem e encerramento por códigos — não implementado
- 3.3: Prioridade da crise e propriedade da pergunta aberta — não implementado
- 4.1: Testes focados de estado, configuração e fluxos — não executados

**Evidência no código:** O `ExecutorTransacional` existe em `src/tehia/modulos/conversa/app/executor.py` mas não implementa política de clarificação limitada por etapa. Não há contador idempotente, não há chave de limite em `ConfiguracaoPort`, não há encerramento seguro.

---

### 2. deploy-coolify-go-live (0/9)

**Tarefas pendentes:**
- 1.1: Mapeamento do Compose para `AUTHENTICATION_API_KEY` — não verificado
- 1.2: Portas e redes Evolution/Redis, deploy Coolify na `main` — não verificado
- 1.3: Exclusão de `.env` e ausência de segredos — não verificado
- 2.1: Backup Postgres 6h, criptografia, retenção — não configurado
- 2.2: Restauração em banco isolado — não executada
- 3.1: Checklist de go-live 17/12 — não montado
- 3.2: Beta 17–20/12 e congelamento 20/12 — não registrado
- 3.3: Evolution aceita `AUTHENTICATION_API_KEY` — não confirmado

**Evidência no código:** `src/tehia/settings.py` usa `EVOLUTION_API_KEY`, não `AUTHENTICATION_API_KEY`. Não há configuração de backup, não há checklist de go-live, não há teste de restauração.

---

### 3. desafio-ano-novo-2027 (0/42)

**Tarefas pendentes (todas):**
- 1.1: Registro em `CLAUDE.md` e `openspec/config.yaml` — não feito
- 1.2: Atualização de `docs/etapa8_implementacaoMVP.md` — não feito
- 2.1 a 2.5: Perguntas com opções (enquete, sendPoll, interpretador, reserva numérica) — não implementado
- 3.1 a 3.5: Captura ampliada (encaminhada, schema JSON, confirmação, privacidade, crise) — não implementado
- 4.1 a 4.8: Pontuação (migrações, peso, soma, meta sugerida, fechar_dia, resgate, job 23h55) — não implementado
- 5.1 a 5.3: Desafio e turmas — não implementado
- 6.1 a 6.3: Cutucada de convite — não implementado
- 7.1 a 7.2: Card do dia 7 — não implementado
- 8.1 a 8.8: Guildas — não implementado
- 9.1 a 9.4: Planos e oferta — não implementado
- 10.1 a 10.2: Integração e métrica viral — não executado

**Evidência no código:** As migrações `pontos_eventos`, `dias`, `sequencias` existem em `migrations/versions/0002_pontuacao.py` mas não há implementação funcional dos casos de uso. O `design.md` afirma explicitamente: "Ainda não há código no repositório." As 2 tarefas que estavam marcadas `[x]` (1.1 e 4.1) foram corrigidas para `[ ]` por falta de evidência.

---

### 4. flag-bateria-ativa (0/7)

**Tarefas pendentes:**
- 1.1: Default desligado e gate cumulativo `bateria_ativa` + consentimento — não implementado
- 1.2: Resposta só altera sugestão de meta, não aparece em logs — não implementado
- 2.1: Data operacional de encerramento como configuração tipada — não implementado
- 2.2: Apagamento idempotente de valores de bateria — não implementado
- 2.3: Export, logs e reprocessamento sem restauração — não implementado
- 3.1: Testes de TD-03 e ciclo de vida da bateria — não executados

**Evidência no código:** Não há flag `bateria_ativa`, não há consentimento de um toque, não há data de encerramento, não há apagamento idempotente.

---

### 5. gerenciamento-configuracoes-operacionais (0/14)

**Tarefas pendentes:**
- 1.1 a 1.4: Contrato e validação de chaves tipadas — não implementado
- 2.1 a 2.4: Consumidores e gates de segurança — não implementado
- 3.1 a 3.5: Painel de configurações com MFA — não implementado

**Evidência no código:** Existe `ConfiguracaoPort` em `src/tehia/shared/portas/configuracao.py` e `ConfiguracaoTabela` em `src/tehia/adaptadores/configuracao/adaptador.py` (leitura de settings/env com cache TTL de 30s). Não há validação tipada, não há rollback, não há painel com MFA, não há auditoria de alterações.

---

### 6. governanca-prompts-guardrails-ia (0/13)

**Tarefas pendentes:**
- 1.1 a 1.2: Inventário do `IclinicAgentAi` e mapeamento — não feito
- 2.1 a 2.3: Contrato e composição de prompts — não implementado
- 3.1 a 3.3: Guardrails determinísticos — não implementado
- 4.1 a 4.3: Testes sintéticos e observabilidade — não executados

**Evidência no código:** Não há inventário do `IclinicAgentAi`, não há prompt-base por capacidade, não há guardrails além do detector de crise existente.

---

### 7. lembrete-tres-toques (0/10)

**Tarefas pendentes:**
- 1.1 a 1.2: Estado, contador, chave idempotente da ocorrência — não implementado
- 2.1 a 2.2: Transições "Fiz", "Adiar 15 min", "Hoje não" — não implementado
- 3.1 a 3.3: Teto de ritmo, recuperação idempotente, espaçamento — não implementado
- 4.1 a 4.2: Segurança de crise e validação — não implementado

**Evidência no código:** Não há ocorrências idempotentes, não há três envios, não há cancelamento por "Fiz", não há redução de ritmo, não há recuperação de até 2h. O `ProcessadorEco` em `src/tehia/apps/worker/processador.py` é apenas um eco de teste.

---

### 8. revisao-lista-crise (0/8)

**Tarefas pendentes:**
- 1.1 a 1.2: Registro de aprovação e versão imutável — não implementado
- 2.1 a 2.3: Corpus sintético e critérios de aceite — não implementado
- 3.1 a 3.2: Protocolo fixo e checklist de aprovação — não executado

**Evidência no código:** Existe `DetectorCrise` em `src/tehia/modulos/crise/deteccao/dominio/detector.py` com `termos_v1.toml`, mas não há revisão por psicólogo, não há versionamento imutável, não há gate de aprovação, não há corpus sintético revisado.

---

## Arquivos do Código-Fonte Explorados

### Módulos de domínio
- `src/tehia/modulos/conversa/app/executor.py` — ExecutorTransacional (fase transacional)
- `src/tehia/modulos/conversa/textos/carregador.py` — Carregador de textos TOML
- `src/tehia/modulos/conversa/textos/pt_br.toml` — Textos localizados (geral, crise, referencia)
- `src/tehia/modulos/crise/deteccao/dominio/detector.py` — DetectorCrise determinístico
- `src/tehia/modulos/crise/deteccao/dominio/normalizar.py` — Normalização de texto
- `src/tehia/modulos/pontuacao/casos_de_uso/registrar_pontos.py` — Caso de uso de pontos
- `src/tehia/modulos/pontuacao/dominio/ponto_evento.py` — Entidade PontoEvento

### Adaptadores
- `src/tehia/adaptadores/configuracao/adaptador.py` — ConfiguracaoTabela
- `src/tehia/adaptadores/evolution/cliente.py` — EvolutionCliente (CanalPort)
- `src/tehia/adaptadores/evolution/normalizador.py` — Normalizador de payloads Evolution
- `src/tehia/adaptadores/procrastinate/app.py` — App Procrastinate
- `src/tehia/adaptadores/procrastinate/fila.py` — FilaProcrastinate
- `src/tehia/adaptadores/procrastinate/tarefas.py` — Tarefas registradas
- `src/tehia/adaptadores/banco/mensagens_recebidas.py` — Repositório de mensagens
- `src/tehia/adaptadores/banco/eventos.py` — EventosSQL
- `src/tehia/adaptadores/banco/sessao.py` — Criação de engine/sessão
- `src/tehia/adaptadores/banco/unidade_trabalho.py` — UnidadeTrabalho

### Apps
- `src/tehia/apps/api/composicao.py` — Composição da API FastAPI
- `src/tehia/apps/api/main.py` — App FastAPI
- `src/tehia/apps/api/rotas/health.py` — Endpoint /health
- `src/tehia/apps/api/rotas/webhook_evolution.py` — Webhook Evolution
- `src/tehia/apps/worker/composicao.py` — Composição do worker
- `src/tehia/apps/worker/processador.py` — ConsumidorMensagens, ProcessadorEco
- `src/tehia/apps/worker/tarefas.py` — Tarefas do worker
- `src/tehia/apps/worker/app.py` — App do worker

### Shared
- `src/tehia/shared/portas/configuracao.py` — ConfiguracaoPort
- `src/tehia/shared/portas/perguntas.py` — PerguntasPort
- `src/tehia/shared/portas/pausa.py` — PausaPort
- `src/tehia/shared/portas/crise.py` — DetectorCrisePort
- `src/tehia/shared/conversa/acoes.py` — Tipos de ação (EnviarTexto, Perguntar, etc.)
- `src/tehia/shared/conversa/estado.py` — EstadoConversa, validar_dados
- `src/tehia/shared/conversa/fluxo.py` — Protocolo Fluxo
- `src/tehia/shared/conversa/maquina.py` — FluxoPorPassos
- `src/tehia/shared/conversa/contexto.py` — Contexto, UsuarioContexto
- `src/tehia/shared/conversa/entrada.py` — Entrada, EventoProativo
- `src/tehia/settings.py` — Settings (DATABASE_URL, EVOLUTION_API_KEY, etc.)

### Migrations (Alembic)
- `0001_base.py` — mensagens_recebidas, configuracoes, agendamentos
- `0002_pontuacao.py` — tarefas, pontos_eventos, dias, sequencias
- `0003_mensagens_pendentes.py` — mensagens_pendentes
- `0004_motor_conversa.py` — estado_conversa, acoes_executadas
- `0005_eventos.py` — eventos

### Testes existentes
- `tests/unit/crise/test_detector.py` — Testes do detector de crise
- `tests/unit/conversa/test_executor_transacional.py` — Testes do executor
- `tests/unit/pontuacao/test_registrar_pontos.py` — Testes de registro de pontos
- `tests/contrato/test_configuracao.py` — Testes de configuração fake
- `tests/contrato/test_pausa.py` — Testes de pausa
- `tests/contrato/test_perguntas.py` — Testes de perguntas

---

## Principais Bloqueadores

1. **Base (W0–W1) não implementada**: O `desafio-ano-novo-2027` depende de webhook, porta do canal, onboarding, agendador de 3 toques e protocolo de crise que não existem no código. O `design.md` afirma: "Ainda não há código no repositório."

2. **Nenhuma das 83 tarefas tem evidência de implementação funcional**: Todas estão pendentes (`[ ]`).

3. **Divergência de nome de variável**: O settings usa `EVOLUTION_API_KEY` mas o `deploy-coolify-go-live` exige `AUTHENTICATION_API_KEY`.

4. **Não há painel administrativo**: ADR 0014 prevê painel para janeiro, mas não existe ainda.

5. **Não há revisão por psicólogo**: A lista de crise existe como rascunho técnico (`termos_v1.toml`) mas não foi revisada por profissional.

---

## Arquivos `tasks.md` Modificados

- `/home/debian/code/theia/openspec/changes/desafio-ano-novo-2027/tasks.md`: Corrigi 2 itens de `[x]` para `[ ]` (1.1 e 4.1) por falta de evidência de implementação funcional.

---

## Próximos Passos Recomendados

1. Atualizar `docs/project/project-status.md` com o estado verificado (0/83 tarefas concluídas).
2. Acrescentar entrada datada em `docs/project/progress.md`.
3. Atualizar `docs/project/handoff.md` para continuidade de outra sessão.
4. Definir a base (W0–W1) antes de avançar nas ondas P0–P3 do desafio.
5. Implementar `ConfiguracaoPort` com validação tipada antes de habilitar features dependentes.
6. Concluir revisão por psicólogo da lista de crise antes de ativá-la em produção.