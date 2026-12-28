# Plano: conectores como módulos do monólito (molde: Muse)

Aceito, ainda não executado. Nenhum código foi alterado. Itens marcados "a confirmar" não foram verificados no código.

## 1. Objetivo e o que não muda

**Objetivo:** cada canal ou recurso externo (Muse, WhatsApp e os futuros) vira uma pasta `conectores/<nome>` dentro do monólito. Ele conversa com o produto só por contratos internos. Dá para ligar ou desligar um conector por configuração sem quebrar o resto. Palavras-chave: **isolamento** e **reuso**.

**Não muda para o usuário nem para a operação:**
- URLs públicas (ex.: `/muse/...`, `/webhook`).
- Nomes das tarefas do Procrastinate já na fila (ex.: `confirmar_vinculo_muse`).
- Variáveis de ambiente (`MUSE_ATIVO`, `MUSE_SEGREDO` etc.).
- Esquema do banco: tabelas `muse_*` continuam nas migrações da cadeia única do Alembic. Remover a pasta não remove tabela.
- Sem serviço nem pacote separado.

## 2. Como está hoje o Muse

**Arquivos do próprio Muse** (conferidos com `find`/`grep`):
- `src/tehia/apps/api/muse/`: `authorization_page.py`, `challenges.py`, `contracts.py`, `gamification.py`, `guard.py`, `oauth.py`, `server.py`.
- `src/tehia/apps/worker/muse.py` (confirmação do vínculo) e `muse_commands.py` (comandos `MUSE`).
- `src/tehia/modulos/muse/`: `dominio/credentials.py`, `infra/repository.py`, `infra/exclusao.py`, `providers/repository.py`. Usa SQL direto (sem classe ORM), então não está em `migrations/env.py`.
- `src/tehia/adaptadores/configuracao/muse.py` (`MuseConfig`, `muse_config`).
- Testes: `tests/unit/muse/` (11 arquivos), `tests/integracao/muse/` (6), `tests/contrato/test_muse_contracts.py`, `tests/fakes/muse.py`.
- Script: `scripts/muse_smoke.py`. Docs: `docs/conector-muse.md`, `docs/project/prd-conector-muse.md`, `openspec/changes/conector-muse-gamificacao/`.

**Pontos onde o resto do código importa ou conhece o Muse** (conferidos lendo os arquivos):
- `apps/api/composicao.py`: imports das linhas 13, 24–25, 33–39; `MuseDependencies`, `_muse_dependencies`, `_mount_muse` (linhas 87–170); bloco `connector = muse_config(...)` em `criar_app` (linhas 245–257).
- `apps/worker/composicao.py`: linhas 30, 100–101, 156–157, 215–216 (`muse`, `muse_secret` em `Portas`), 296 (fluxos), 487–489, 535–536, 627–631 (`criar_compartilhadas`), 711 (`register_link_confirmation`).
- `apps/worker/exclusao.py` (linhas 18, 46): `ApagadorMuseSQL` fixo na lista de apagadores. Roda sempre, sem flag.
- `adaptadores/banco/account_merge.py`: import de `SqlMuseRepository` (linha 15), bloco SQL `_MUSE` (231–236) em `_STEPS` (255), e `detach_phone` chama `unlink` (343).
- `adaptadores/banco/account_merge_rules.py` (linhas 55–56, 84–86): regras das tabelas `muse_*`.
- `modulos/comandos/fluxos/muse.py`: `FluxoMuse` e `FluxoMuseSair` (dentro do núcleo de comandos).
- `modulos/conversa/app/etapa_comando.py`: vocabulário `"muse"` e `"muse sair"` (48–49) e `_CHAVE_DO_COMANDO` com `"muse": "muse_ativo"` (107).
- `modulos/conversa/textos/pt_br.toml`: `[comandos.muse]` (78–85) e `[muse.*]` (320–371).
- `adaptadores/configuracao/settings.py` (linha 75): chave `muse_ativo` exposta ao núcleo.
- `settings.py` (raiz de `src/tehia`): campos `MUSE_*` (92–98) e `_check_muse` (177–185).
- `observabilidade/logs.py` (linha 46): filtro do endereço de redirecionamento do Muse.
- `apps/api/conclusao.py`: "Fiz" comum a Muse e web; `source: Literal["muse", "web"]` (58). Importa `apps.worker.pontos` e `modulos.lembretes`.
- `apps/api/limites.py`: limitador usado pelo Muse e pela web.
- `shared/credenciais.py`: usado pelo Muse, pela conta web e pelos desafios.
- `pyproject.toml` (import-linter): contratos "Dominio nao importa frameworks" (lista `tehia.modulos.muse` e os `ignore_imports` `muse.infra.*`), "Modulos independentes", "So apps importa modulos.conversa.app" e "Muse nunca usa a IA de conversa" (`apps.api.muse`, `modulos.muse`, `apps.worker.muse`, `apps.worker.muse_commands`).
- Migrações `0024_muse.py` e `0025_contas_web.py` (tabelas `muse_*`).
- Cerca de 25 arquivos de teste citam o Muse (ex.: `tests/integracao/juncao/*`, `tests/unit/worker/test_registro_fluxos.py`). Lista exata: a confirmar com `grep -rl -i muse tests`.

**Dependências que impedem o isolamento hoje:**
- **D1. Aviso de confirmação sai pelo WhatsApp.** `apps/worker/muse.py` envia com `partes.canal` (o canal WhatsApp). A API só enfileira (`authorization_page.py`, linha 244).
- **D2. Conclusão de tarefa.** `apps/api/muse/gamification.py` chama `apps/api/conclusao.complete_task`, que também é o caminho do "Fiz" do WhatsApp. Está na camada de API e importa o worker.
- **D3. Juntar contas e desvincular.** `account_merge.py` conhece as tabelas do Muse e instancia o repositório do Muse.
- **D4. Comandos e vocabulário.** `MUSE` e `MUSE SAIR` estão no roteador de conversa (núcleo). `MUSE SAIR` funciona mesmo com o conector desligado.
- **D5. Textos.** O Muse lê `Textos` do módulo de conversa (`[muse.*]` no TOML central).
- **D6. Configuração.** Os campos `MUSE_*` moram no `Settings` central, e `muse_ativo` é chave do núcleo.
- **D7. Contratos do import-linter** citam o caminho antigo e precisam ser reescritos a cada passo.

## 3. Estrutura alvo e contrato interno

**Pasta alvo:**
```
src/tehia/conectores/
  __init__.py
  base.py                  # Protocolo Conector e registro (núcleo define)
  muse/
    __init__.py            # registrar(...) e nome "muse"
    config.py              # antigo adaptadores/configuracao/muse.py + campos MUSE_*
    api/                   # antigo apps/api/muse/ (rotas, oauth, guard, mcp)
    tarefas.py             # antigo apps/worker/muse.py e muse_commands.py
    comandos.py            # FluxoMuse/FluxoMuseSair e vocabulário "muse"
    textos/pt_br.toml      # antigo [muse.*] e [comandos.muse]
    dominio/credentials.py
    infra/repository.py, infra/exclusao.py, providers/repository.py
    testes/ (ou tests/conectores/muse/ — a confirmar)
```

**Contrato nos dois sentidos (só assinaturas):**
```python
# shared/portas/conectores.py  (novo; núcleo define, conector implementa)
class AvisoPort(Protocol):                       # produto -> conector
    async def avisar(self, usuario_id: UsuarioId, chave: str,
                     variaveis: Mapping[str, str]) -> Resultado[None, ErroCanal]: ...

class DesvinculoPort(Protocol):                  # produto -> conector
    async def desvincular(self, usuario_id: UsuarioId) -> bool: ...
    async def juntar(self, sobrevivente: UsuarioId, absorvido: UsuarioId) -> None: ...

# conectores/base.py
class Conector(Protocol):                        # cada pasta exporta um
    nome: str
    def ativo(self, settings: Settings) -> bool: ...
    def registrar_api(self, app: FastAPI, ctx: ContextoApi) -> None: ...
    def registrar_worker(self, app: App, ctx: ContextoWorker) -> None: ...
    def registrar_comandos(self, registro: RegistroComandos) -> None: ...
    def apagadores(self, sessao: AsyncSession) -> tuple[ApagadorDadosPort, ...]: ...
```
Conector -> produto: usa só as portas de `shared/portas/` e os casos de uso (ex.: conclusão), nunca outro conector. Apagador já existe em `shared/portas/exclusao.py`.

## 4. Passos do Muse (um PR cada, em ordem)

Verificação padrão de todo PR: `make verificar` (ruff, mypy, lint-imports, pytest sem integração). Onde mexer em persistência ou fluxo: testes de integração com Postgres (`pytest -m integracao`, comando exato a confirmar).

1. **Registro vazio.** Cria `conectores/base.py` e o registro, sem usar. Arquivos: novos. Risco: nenhum. Verificar: `make verificar`.
2. **Aviso por porta (D1).** `apps/worker/muse.py` passa a chamar `AvisoPort`; a implementação atual vem do canal WhatsApp. Arquivos: `apps/worker/muse.py`, `apps/worker/composicao.py`. Verificar: `tests/unit/muse/`, `tests/integracao/muse/test_end_to_end.py`. Risco: médio; WhatsApp desligado (ver decisão 2).
3. **Conclusão para o núcleo (D2).** Move `complete_task` e o status para o núcleo de tarefas e troca `gamification.py` pela porta. Arquivos: `apps/api/conclusao.py`, `apps/api/muse/gamification.py`. Verificar: `tests/integracao/muse/test_completion.py`, `tests/integracao/web_conclusao/`, teste do "Fiz" no WhatsApp. Risco: alto (mexe no caminho de pontuação); mudança só de lugar, sem alterar regra.
4. **Juntar e desvincular por registro (D3).** `account_merge.py` deixa de importar o Muse; SQL e `unlink` vão para o apagador/registro do conector. Arquivos: `adaptadores/banco/account_merge.py`, `account_merge_rules.py`, `modulos/muse/infra/repository.py`. Verificar: `tests/integracao/juncao/` (merge e detach). Risco: alto; a ordem dos passos de SQL precisa ficar igual.
5. **Exclusão por registro.** `apps/worker/exclusao.py` monta a lista a partir dos conectores registrados, sempre (inclusive com conector desligado). Verificar: `tests/integracao/muse/test_exclusao.py` com flag desligada (teste novo). Risco: médio; regra da direção do dono.
6. **Comandos e textos (D4, D5).** `FluxoMuse`/`FluxoMuseSair` e o vocabulário saem de `etapa_comando.py` e `comandos/fluxos/muse.py`; textos `[muse.*]` vão para `conectores/muse/textos/`. Arquivos: `modulos/conversa/app/etapa_comando.py`, `modulos/conversa/textos/pt_br.toml`, `modulos/comandos/fluxos/muse.py`. Verificar: `tests/unit/muse/test_muse_comandos.py`, `tests/unit/worker/test_registro_fluxos.py`. Risco: médio; o texto exibido ao usuário não pode mudar (comparar saída).
7. **Mover o código do Muse (sem mudar lógica).** `modulos/muse` -> `conectores/muse/`; `apps/api/muse` -> `conectores/muse/api/`; `apps/worker/muse*.py` -> `conectores/muse/tarefas.py`. Atualiza imports e os contratos do `pyproject.toml`. Pode virar 2–3 PRs (um por pasta). Verificar: `make verificar` + suíte de contrato `tests/contrato/test_muse_contracts.py`. Risco: baixo por ser só mudança de caminho; a URL e o nome da tarefa não mudam.
8. **Configuração (D6).** Campos `MUSE_*` e `_check_muse` vão para `conectores/muse/config.py`; `muse_ativo` vira chave registrada pelo conector. Nomes de variável iguais. Verificar: `tests/unit/muse/test_muse_settings.py`. Risco: médio (ciclo de import com `settings.py`) — a confirmar.
9. **Ligar pelo registro.** `apps/api/composicao.py` e `apps/worker/composicao.py` só chamam `registrar(...)` para cada conector ativo; some o código específico do Muse nos dois. Verificar: `tests/unit/muse/test_muse_server.py`, `tests/integracao/muse/test_single_game.py`. Risco: médio.
10. **Limpeza.** `observabilidade/logs.py` recebe a lista de endereços sensíveis do conector; `apps/api/limites.py` e `shared/credenciais.py` ficam em `shared/` (reuso). Atualiza `docs/conector-muse.md` e `docs/project/project-status.md`. Risco: baixo.
11. **Regra de isolamento no import-linter.** Novos contratos: núcleo não importa `tehia.conectores`, exceto os dois composition roots; conector não importa outro conector. Verificar: `uv run lint-imports`. Risco: baixo, mas só após os passos 6–9.

**Teste de desligar (fechamento do Muse):** com `MUSE_ATIVO=false`, rodar a exclusão de conta e o merge de contas com dados do Muse; o pedido de exclusão deve apagar os dados do conector. Teste novo, a escrever no passo 5.

## 5. Esboço da fase WhatsApp

- Pasta `conectores/whatsapp/`: rotas do webhook, canal Evolution (envio, "digitando"), tarefas de lembrete/cards/salas, comandos `LIGAR WHATSAPP` e admin.
- Implementa `AvisoPort` e as portas de envio que o produto já usa; deixa de ser chamado diretamente.
- `modulos/conversa/` continua fora do conector (reuso por outro canal de chat). O conector WhatsApp só chama a conversa pela porta de entrada.
- Depende do passo 9 do Muse (mesmo mecanismo de registro). Antes: mapear as dependências do canal (`composicao.py` linhas 600–640 e 680–790) — a confirmar.

## 6. Decisões (aceitas pelo dono)

1. `MUSE` e `MUSE SAIR` pertencem ao conector do Muse.
2. Com o WhatsApp desligado, o aviso de vínculo é descartado e registrado no log.
3. Uma chave por conector (`MUSE_ATIVO`), sem lista única.
4. Cada conector declara a própria configuração, com os mesmos nomes de variável.
5. Cada conector tem o próprio arquivo de textos.
6. A conclusão de tarefa vai para o núcleo de tarefas.
7. `MUSE SAIR` continua funcionando com o Muse desligado.
8. Os testes ficam em `tests/conectores/<nome>/`.

**Execução:** ainda não iniciada; não é a prioridade do momento.
