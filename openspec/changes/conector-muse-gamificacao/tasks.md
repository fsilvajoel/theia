# Tasks

Parte A (grupos 1 a 5): não depende da API publicada. Parte B (grupos 6 e 7): depende. Caminhos são previstos; migração usa o próximo número livre. "Testes" = `uv run pytest <arquivo>`; integração usa o Postgres da 5433. Cada tarefa termina com `make verificar` verde.

## 1. A: Base

- [x] 1.1 Confirmar o SDK `mcp` (compatibilidade com `pydantic`, `httpx` e FastAPI fixados; API de Streamable HTTP sem estado, autorização e segurança de transporte na documentação oficial) e adicionar a dependência. Arquivos: `pyproject.toml`, `uv.lock`, `design.md` (se algo mudar). Verificar: `uv sync`, `make verificar` e um servidor vazio respondendo à listagem em teste
- [x] 1.2 Flag e configuração `MUSE_*` com validação (URL HTTPS fora da máquina local, segredo obrigatório só com a flag, lista de URIs de redirecionamento). Arquivos: `src/tehia/settings.py`, `src/tehia/adaptadores/configuracao/settings.py`, `.env.example`, `docker-compose.yml` (e o compose de produção, se já existir), `tests/unit/test_muse_settings.py`. Verificar: testes (vazio, desligado, ligado incompleto) e `docker compose config`
- [x] 1.3 Contratos das quatro ferramentas (entradas, saídas, erros, leitura ou escrita, descrições). Arquivos: `src/tehia/apps/api/muse/contracts.py`, `tests/contrato/test_muse_contracts.py`. Verificar: teste compara o esquema esperado e recusa campo de texto livre ou de identificação de pessoa

## 2. A: Vínculo de conta

- [x] 2.1 Domínio do código de vínculo, consentimento e tokens (validade, uso único, tentativas, escopos, HMAC) e porta do repositório. Arquivos: `src/tehia/modulos/muse/dominio/`, `src/tehia/modulos/muse/providers/`, `tests/fakes/muse.py`, `tests/unit/test_muse_vinculo.py`, `pyproject.toml` (contratos do import-linter). Verificar: testes e `lint-imports`
- [x] 2.2 Tabelas, migração e repositório SQL. Arquivos: `src/tehia/modulos/muse/infra/`, `migrations/versions/`, `tests/integracao/muse/test_repository.py`. Verificar: `alembic upgrade heads` e testes de integração (resumo guardado, uso único concorrente)
- [x] 2.3 Comandos `MUSE` (atrás da flag) e `MUSE SAIR` (sempre ativo), com textos acolhedores e aviso de não compartilhar. Arquivos: `src/tehia/modulos/conversa/app/etapa_comando.py`, `src/tehia/modulos/comandos/fluxos/`, `src/tehia/modulos/conversa/textos/pt_br.toml`, `src/tehia/apps/worker/composicao.py`, `tests/unit/test_muse_comandos.py`. Verificar: testes (flag ligada e desligada, `MUSE SAIR` com a flag desligada, sem consentimento, novo código, desvínculo)
- [x] 2.4 Apagador do vínculo no `APAGAR`. Arquivos: `src/tehia/modulos/muse/infra/exclusao.py`, `src/tehia/apps/worker/exclusao.py`, `tests/integracao/muse/test_exclusao.py`. Verificar: nada da pessoa sobra e o token deixa de valer

## 3. A: Casos de uso das ferramentas

- [x] 3.1 Leitura da sequência sem travar nem inserir, e caso de uso do progresso (pontos, meta, concluídas, sequências). Arquivos: `src/tehia/modulos/pontuacao/infra/repositorio.py`, `src/tehia/modulos/pontuacao/providers/`, `src/tehia/modulos/pontuacao/casos_de_uso/consultar_progresso.py`, `tests/unit/test_muse_progresso.py`. Verificar: testes, incluindo pessoa sem histórico sem gravar linha
- [x] 3.2 Regra e caso de uso da próxima ação. Arquivos: `src/tehia/modulos/captura/tarefa/dominio/`, `src/tehia/modulos/captura/tarefa/casos_de_uso/next_action.py`, `tests/unit/test_next_action.py`. Verificar: atrasada, hoje, sem data, futura, vazio, virada do dia no fuso
- [x] 3.3 Conclusão pelo conector: resposta ao lembrete, fim dos toques e pontos numa transação. Encerra a pergunta de lembrete aberta quando a tarefa é a lembrada por último e trava a linha da pessoa contra o `APAGAR`. Arquivos: `src/tehia/apps/api/muse/completion.py`, `tests/unit/test_muse_completion.py`, `tests/integracao/muse/test_completion.py`. Verificar: repetição não pontua, tarefa alheia não muda, tarefa lembrada não conta como ignorada, "1" atrasado no WhatsApp não conclui outra tarefa
- [x] 3.4 Resumo de guilda só com dados da própria pessoa, respeitando flag e abertura. Arquivos: `src/tehia/modulos/guildas/casos_de_uso/guilds.py`, `tests/unit/test_muse_guild_summary.py`. Verificar: nenhum apelido alheio, código ou link na saída

## 4. A: Servidor do conector

- [x] 4.1 Metadados OAuth e servidor de autorização (cliente pré-registrado e dinâmico, PKCE, indicador de recurso, renovação rotativa, revogação). Arquivos: `src/tehia/apps/api/muse/oauth.py`, `tests/unit/test_muse_oauth.py`. Verificar: fluxo completo com fakes; recusa de PKCE, público, código reutilizado, renovação reutilizada (revoga o vínculo) e redirecionamento fora da lista
- [x] 4.2 Página de autorização com código, aceite, texto versionado e confirmação no WhatsApp. A API não envia mensagem: a confirmação vai por job na fila, executado pelo worker, com `usuario_id` nos argumentos (o `APAGAR` o alcança). Arquivos: `src/tehia/apps/api/muse/authorization_page.py`, `src/tehia/apps/worker/muse.py`, `src/tehia/apps/worker/composicao.py`, `src/tehia/modulos/conversa/textos/pt_br.toml`, `tests/unit/test_muse_authorization_page.py`. Verificar: sem aceite não autoriza, mensagem genérica, limite de tentativas (autorização, origem e global), proteção contra envio forjado e moldura, destino exibido, confirmação enfileirada
- [x] 4.3 Ferramentas MCP montadas na API só com a flag, incluindo o ciclo de vida do SDK. Arquivos: `src/tehia/apps/api/muse/server.py`, `src/tehia/apps/api/composicao.py`, `tests/unit/test_muse_server.py`. Verificar: flag desligada dá 404; sem token dá 401 com o endereço dos metadados; as quatro ferramentas funcionam com fakes; escopo de leitura não escreve
- [x] 4.4 Limite de taxa, validação de origem e host, eventos de uso e logs sem conteúdo. Arquivos: `src/tehia/apps/api/muse/guard.py`, `tests/unit/test_muse_guard.py`. Verificar: 31ª chamada recusada, host estranho recusado, evento sem texto, telefone ou token
- [x] 4.5 Script de fumaça que lê URL e token do ambiente. Arquivos: `scripts/muse_smoke.py`, `tests/integracao/muse/test_end_to_end.py`. Verificar: contra `uvicorn` local, do código ao registro de conclusão; sem as variáveis, mensagem clara; `uv run ruff check scripts` e `uv run mypy scripts` (fora do `make verificar`)

## 5. A: Documentação

- [x] 5.1 Guia do conector: variáveis, teste local, registro no Muse, revogação e o que não está confirmado, sem endereços ou segredos reais. Arquivos: `docs/conector-muse.md`. Verificar: seguir o teste local como escrito
- [x] 5.2 Termo de uso e privacidade: o que vai para a Meta (incluir na tabela de quem recebe dados e no consentimento específico, pois o texto de tarefa pode revelar saúde), que o `APAGAR` não alcança o que já foi e como desfazer; o dono aprova o texto. Arquivos: `docs/legal/termo-de-uso.md`. Verificar: texto igual ao da página de autorização e aprovação do dono

## 6. B: Publicação (depende da API publicada)

- [ ] 6.1 Liberar no nginx só `/muse/` e as rotas `.well-known` do conector, sem log de parâmetros de consulta; cadastrar as variáveis no Coolify. Arquivos: `docs/deploy/checklist-coolify.md` (o nginx e o Coolify são produção: o dono executa ou aprova). Verificar: com a flag desligada, tudo 404
- [ ] 6.2 Ligar a flag e validar por fora. Arquivos: nenhum. Verificar: 401 sem token, metadados corretos em HTTPS, `/docs`, `/openapi.json` e `/webhook/evolution` em 404, script de fumaça verde contra a URL publicada

## 7. B: Teste no Muse

- [ ] 7.1 O dono registra o conector customizado, confere o URI de redirecionamento recusado, cadastra-o em `MUSE_OAUTH_REDIRECT_URIS` e autoriza pela própria conta; anotar transporte, registro de cliente e versão usados. Arquivos: `docs/conector-muse.md`. Anotar também se as ferramentas aparecem no app e no WhatsApp. Verificar: listagem das quatro ferramentas no Muse
- [ ] 7.2 Só se o OAuth não funcionar: token pessoal por Bearer na página de autorização. Arquivos: `src/tehia/apps/api/muse/authorization_page.py`, `tests/unit/test_muse_authorization_page.py`. Verificar: testes (mostrado uma vez, revogável, expira) e conexão pelo Muse. Se o OAuth funcionar, marcar como não necessário
- [ ] 7.3 Testar as quatro ferramentas, repetição de conclusão, `MUSE SAIR` e `APAGAR`; anotar o que o Muse reescreve ou inventa. Arquivos: `docs/conector-muse.md`. Verificar: roteiro com resultado por item
- [ ] 7.4 Desligar o que não foi usado (registro dinâmico ou cliente fixo) e registrar a decisão de seguir ou parar. Arquivos: `src/tehia/apps/api/muse/oauth.py`, `docs/project/project-status.md`. Verificar: testes verdes e decisão escrita
- [ ] 7.5 Pedir ao Muse uma tarefa agendada que chame `ver_progresso` e anotar se ela roda e onde o aviso chega. Arquivos: `docs/conector-muse.md`. Verificar: resultado anotado
- [ ] 7.6 Abrir o link de autorização num navegador sem login no Muse. Se a conexão completar, o Muse não amarra o `state` à sessão e dá para enganar alguém a ligar a conta no Muse de outra pessoa: não convidar ninguém até resolver. Arquivos: `docs/conector-muse.md`. Verificar: resultado anotado

## 8. Depois (revisão de segurança, gravidade baixa)

- [ ] 8.1 Guardar o id da tarefa na pergunta de lembrete, para um "1" que chega durante a conclusão não cair em outra tarefa
- [ ] 8.2 Não gravar evento de uso se a pessoa acabou de usar `APAGAR`
- [ ] 8.3 Conclusões simultâneas: só a primeira responde "feito", as demais "já estava marcada" (os pontos já entram uma vez só)
