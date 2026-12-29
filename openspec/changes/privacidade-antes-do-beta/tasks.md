# Tarefas

Caminhos de código relativos a `src/tehia/`. Cada tarefa leva até ~2 h. Verificação geral: `make verificar`; testes de banco: `uv run pytest -m integracao` no Postgres de dev. "(P#)" = depende da pergunta em `design.md`.

## 1. Provedor de IA

- [x] 1.1 Enviar `provider` com `zdr`, `data_collection: "deny"` e `require_parameters` em toda chamada, e acionar a reserva em 404. Arquivos: `adaptadores/openrouter/ia.py`, `tests/unit/openrouter/test_ia.py`. Verificação: teste inspeciona o corpo do principal e da reserva com transporte falso.
  - A cadeia de modelos avança em 404; `tests/unit/openrouter/test_ia.py` inspeciona `provider`.
- [ ] 1.2 Pseudonimizar o texto da classificação de intenção. Arquivos: `modulos/conversa/app/etapa_ia.py` (ou composição em `apps/worker/composicao.py`, respeitando o import-linter), `tests/unit/conversa/test_etapa_ia.py`. Verificação: a IA falsa recebe marcadores.
- [ ] 1.3 Testar principal e reserva com as restrições, usando frases inventadas; registrar só se houve provedor compatível. Precisa de chave e do ok do dono para chamar o serviço. Verificação: resposta 2xx de cada modelo, ou pendência avisada (P9).

## 2. API e banco

- [x] 2.1 Criar `API_DOCS_ATIVOS` (padrão falso) e desligar `docs_url`, `redoc_url` e `openapi_url`. Arquivos: `settings.py`, `apps/api/composicao.py`, `.env.example`, `tests/unit/api/test_docs_api.py`. Verificação: 404 por padrão, 200 quando ligado.
  - Implementado com o nome `DOCS_ATIVOS`; teste em `tests/unit/api/test_docs_exposure.py`.
- [x] 2.2 Migração que liga RLS em todas as tabelas do schema `public`, incluindo fila e controle do Alembic. Arquivos: `migrations/versions/<nova>_rls.py`. Verificação: `alembic upgrade heads` em banco vazio e em banco na revisão atual; aplicação e worker funcionam.
- [x] 2.3 Teste que falha se houver tabela sem RLS e que um papel sem privilégio não lê linhas. Arquivos: `tests/integracao/test_rls.py`. Verificação: passa após 2.2 e falha com uma tabela sem RLS.

## 3. Cópia das mensagens na Evolution

- [x] 3.1 No ambiente de dev, com dados inventados, conferir tabelas, colunas, formatos de identificador, se mensagens enviadas também são gravadas e se há rota que apague só a cópia. Arquivo: atualizar `design.md`. Verificação: consulta e resultado descritos, sem número real.
- [x] 3.2 Porta e adaptador para apagar cópias por titular e por idade; configuração de acesso ao banco da Evolution e prazo. Arquivos: `shared/portas/` (nova porta), `adaptadores/evolution/` (novo), `settings.py`, `.env.example`, `docker-compose.yml`, `tests/integracao/`. Verificação: apaga só o alvo, contra um banco com o esquema conferido em 3.1.
- [x] 3.3 Tarefa periódica de limpeza pelo prazo (P5). Arquivos: `apps/worker/` (novo módulo), `apps/worker/app.py`, `tests/unit/worker/`. Verificação: relógio falso; sem prazo não apaga.
- [x] 3.4 Incluir a cópia no APAGAR, com pendência e nova tentativa se falhar. Arquivos: `apps/worker/exclusao.py`, migração nova para a pendência, `tests/integracao/usuarios/test_apagar_dados.py`. Verificação: sucesso, falha seguida de retry e outros titulares intactos.

- Seção 3 desligada por `EVOLUTION_LIMPEZA_ATIVA` até o dono ativar. O APAGAR só registra a pendência (`apagamentos_canal`); o worker apaga depois de 5 minutos, para alcançar também a resposta de confirmação.

## 4. Antes e durante o aceite

- [x] 4.1 Não baixar nem transcrever áudio sem aceite; responder com texto fixo (P6). Arquivos: `apps/worker/processador.py`, `modulos/conversa/app/processar_entrada.py`, `modulos/conversa/textos/pt_br.toml`, `tests/unit/worker/test_entrega_motor.py`, `tests/unit/conversa/test_processar_entrada.py`. Verificação: baixador e transcrição falsos não são chamados.
- [x] 4.2 Migração com a versão do termo aceito. Arquivos: `migrations/versions/<nova>_versao_termo.py`, `modulos/usuarios/usuario/infra/modelo.py`, `repositorio.py`, `modulos/usuarios/usuario/dominio/__init__.py`. Verificação: upgrade em banco vazio e na revisão atual.
- [x] 4.3 Gravar aceite e versão no passo do consentimento, antes da reserva de vaga; a conclusão não sobrescreve (P3). Arquivos: `modulos/usuarios/fluxos/onboarding.py`, `modulos/usuarios/usuario/infra/casos_de_uso.py`, `apps/worker/composicao.py`, `tests/unit/usuarios/test_onboarding.py`. Verificação: aceite com vaga, fila e "amanhã".
  - 4.1 a 4.3 feitas; desenho em `design.md`, "Aceite versionado e áudio". Migração `0042_versao_termo`.
- [ ] 4.4 Novo texto de consentimento com 18+ e link do termo, e caminho para menor (P1, P2, P3, P8). Arquivos: `modulos/conversa/textos/pt_br.toml`, `onboarding.py`, `tests/unit/usuarios/test_onboarding.py`. Verificação: aceite, recusa, menor e resposta ambígua.
- [ ] 4.5 Apagar tudo na recusa e corrigir a resposta; corrigir a docstring que diz que nada é gravado antes do aceite (P8; depois de 3.4). Arquivos: `onboarding.py`, `pt_br.toml`, `tests/integracao/usuarios/`. Verificação: nenhuma linha do titular após recusar.
- [ ] 4.6 Expirar cadastro sem aceite (P7; depois de 4.3). Arquivos: `apps/worker/` (novo módulo), `apps/worker/app.py`, `settings.py`, `tests/integracao/usuarios/`. Verificação: relógio falso; quem aceitou, inclusive na fila, permanece.
- [ ] 4.7 Se o dono pedir reaceite: perguntar de novo a quem não tem a versão vigente (P4). Arquivos: `modulos/conversa/app/etapas.py`, `onboarding.py`, testes. Verificação: usuário com versão antiga é perguntado uma vez. Se a resposta for não, marcar como não aplicável.

## 5. Documentos

- [ ] 5.1 Atualizar o termo (itens 7, 8 e 9, mensagem pronta e versão) com o que foi implementado. Arquivos: `docs/legal/termo-de-uso.md` e `docs/legal/mensagem-whatsapp.md`. Verificação: cada afirmação bate com um teste ou com o código; segue marcado como rascunho até revisão jurídica.
- [x] 5.2 Atualizar o checklist: variáveis novas, RLS, documentação da API e limpeza da Evolution. Arquivo: `docs/deploy/checklist-coolify.md`. Verificação: sem IP, host, token ou telefone.
