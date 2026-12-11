# Cards: motor de conversação (frente 1)

_Planejamento de 11/12/2026. Status: **Proposto**. Nada de código aqui, só assinaturas. Legenda: [I] inferência, [verificar] confirmar. Base: `.router/contrato-motor.md` (provisório), `docs/arquitetura/motor_arquitetura.md` §1.2, §2.3, §3 e ADR-12, `docs/planejamento/card-esqueleto-arquitetura.md` (S1–S14), ADRs 0007, 0008, 0016, 0018, 0021, 0023, 0024._

## Resumo

- O motor é o componente 3 do `motor_arquitetura.md`: recebe uma `Entrada`, carrega o `EstadoConversa`, decide a rota em cascata e devolve `list[Acao]`; um executor transforma as ações em chamadas às portas.
- **Os tipos do contrato moram em `src/tehia/shared/conversa/`**, não em `modulos/conversa/`: os fluxos da frente 2 ficam em outros módulos (`usuarios`, `comandos`, `captura`) e o import-linter proíbe import entre módulos. O motor em si (roteador, executor, estado, textos) fica em `modulos/conversa/`.
- Ordem da cascata: 0 crise → 1 resposta de opção → 2 comando → 3 fluxo ativo → 3b cadastro → 4 regex → 5 LLM (atrás de flag) ou fluxo padrão.
- Crise: detector puro em `modulos/crise/`, injetado por porta; roda sobre texto digitado, transcrito e encaminhado, **também com `eco_ativo` ligado**.
- Uma transação por mensagem: fase 1 (estado, eventos, pausa, registro de pergunta) → commit → fase 2 (envio, agendar, cancelar, alerta), idempotente por `{id_entrada}:{indice}` (ADR 0024).
- 21 cards (MC-01 a MC-21), ~36 h de worker [I]. **Os fluxos da frente 2 podem começar a partir de MC-04**; a integração deles no worker, a partir de MC-17. Os adaptadores da frente 2 (Groq, OpenRouter, `sendPoll`) não dependem do motor, só da S4.

## Contrato final

Só assinaturas. Tudo `@dataclass(frozen=True, slots=True)`, sem `Any`, instantes em UTC (`DTZ`).

```python
# src/tehia/shared/ids.py  (acréscimo)
PerguntaId = NewType("PerguntaId", UUID)

# src/tehia/shared/conversa/estado.py
ValorEstado = str | int | bool | None
DadosEstado = Mapping[str, ValorEstado]        # chave ≤ 40 car.; str ≤ 200 car. [I]; nunca a mensagem bruta
TTL_ESTADO: Final = timedelta(hours=24)

class EstadoConversa:
    usuario_id: UsuarioId
    fluxo: str
    passo: str
    dados: DadosEstado
    atualizado_em: datetime
    expira_em: datetime                        # atualizado_em + TTL_ESTADO; renovado a cada SalvarEstado
    def expirado(self, agora: datetime) -> bool: ...

def validar_dados(dados: DadosEstado) -> Resultado[DadosEstado, list[Erro]]: ...

# src/tehia/shared/conversa/entrada.py
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao   # S4
class EventoProativo:
    id_evento: str              # = chave do agendamento; idempotência
    usuario_id: UsuarioId
    fluxo: str                  # fluxo que trata o evento (ex.: "lembrete")
    tipo: str                   # ex.: "lembrete.toque"
    dados: DadosEstado
    disparado_em: datetime
Entrada = MensagemRecebida | RespostaOpcao | EventoProativo

# src/tehia/shared/conversa/acoes.py
ChaveTexto = NewType("ChaveTexto", str)        # ex.: ChaveTexto("crise.resposta_fixa")
TipoEvento = NewType("TipoEvento", str)        # ^[a-z_]+(\.[a-z_]+)*$
Variaveis = Mapping[str, str]

class EnviarTexto:     chave: ChaveTexto; variaveis: Variaveis = {}
class Perguntar:       pergunta_id: PerguntaId; fluxo: str; chave: ChaveTexto
                       opcoes: tuple[ChaveTexto, ...]  # 2 a 4
                       expira_em: datetime; variaveis: Variaveis = {}
class SalvarEstado:    fluxo: str; passo: str; dados: DadosEstado
class LimparEstado:    ...
class Agendar:         chave: str; quando: datetime; fluxo: str; tipo: str; dados: DadosEstado
class Cancelar:        chave: str
class RegistrarEvento: tipo: TipoEvento; dados: Mapping[str, str | int | bool] = {}
class Pausar:          motivo: Literal["crise", "pedido"]
class AlertarOperador: motivo: Literal["crise"]
Acao = (EnviarTexto | Perguntar | SalvarEstado | LimparEstado | Agendar
        | Cancelar | RegistrarEvento | Pausar | AlertarOperador)

# src/tehia/shared/conversa/contexto.py
StatusUsuario = Literal["novo", "em_cadastro", "ativo", "pausado"]
class UsuarioContexto:
    id: UsuarioId; status: StatusUsuario; fuso: str; destino: str   # destino só em memória, nunca em log
class Contexto:
    usuario: UsuarioContexto
    agora: datetime
    id_entrada: str             # id_externo da mensagem ou id_evento do proativo
    flags: Mapping[str, bool]

# src/tehia/shared/conversa/fluxo.py
class Fluxo(Protocol):
    @property
    def nome(self) -> str: ...
    async def iniciar(self, entrada: Entrada, contexto: Contexto) -> Resultado[list[Acao], list[Erro]]: ...
    async def tratar(self, entrada: Entrada, estado: EstadoConversa,
                     contexto: Contexto) -> Resultado[list[Acao], list[Erro]]: ...

# src/tehia/shared/conversa/maquina.py   (framework opcional para os fluxos)
Passo = Callable[[Entrada, EstadoConversa, Contexto], Awaitable[Resultado[list[Acao], list[Erro]]]]
class FluxoPorPassos(ABC):        # implementa Fluxo; tratar() despacha por estado.passo
    nome: ClassVar[str]
    passos: ClassVar[Mapping[str, str]]   # passo -> nome do método
    def salvar(self, passo: str, dados: DadosEstado) -> SalvarEstado: ...   # carimba self.nome
    def perguntar(self, chave: ChaveTexto, opcoes: tuple[ChaveTexto, ...],
                  contexto: Contexto, validade: timedelta) -> Perguntar: ...  # carimba self.nome

# src/tehia/modulos/conversa/app/roteador.py
EtapaRota = Literal["crise", "opcao", "comando", "fluxo_ativo", "cadastro", "regra", "ia", "padrao", "proativo"]
class Roteador:
    def __init__(self, fluxos: RegistroFluxos, detector: DetectorCrisePort,
                 perguntas: PerguntasPort, ia: IAPort, config: ConfiguracaoPort) -> None: ...
    async def handle(self, entrada: Entrada, estado: EstadoConversa | None,
                     contexto: Contexto) -> list[Acao]: ...
    # nunca devolve Err: erro de fluxo vira [EnviarTexto("geral.erro_generico"), LimparEstado(),
    # RegistrarEvento("fluxo.erro")]; sempre acrescenta RegistrarEvento("rota.decidida", {"etapa": ...})

# src/tehia/modulos/conversa/app/registro.py
class RegistroFluxos:   # montado só em apps/worker/composicao.py
    def __init__(self, fluxos: Sequence[Fluxo], comandos: Mapping[str, str],
                 regras: Sequence[tuple[re.Pattern[str], str]]) -> None: ...
    def obter(self, nome: str) -> Fluxo | None: ...
```

Portas novas (em `src/tehia/shared/portas/`, porque a implementação fica em outro módulo e o import-linter proíbe import entre módulos):

```python
# identidade.py  — implementação: módulo usuarios (frente 2, onboarding)
class IdentidadePort(Protocol):
    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto: ...  # cria "novo" se não existir
    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None: ...

# perguntas.py  — implementação: tabela perguntas (frente 2, perguntar)
class PerguntaAberta:
    pergunta_id: PerguntaId; usuario_id: UsuarioId; fluxo: str
    opcoes: tuple[str, ...]          # rótulos já renderizados, para casar texto exato
    criada_em: datetime; expira_em: datetime; respondida_em: datetime | None
class PerguntasPort(Protocol):
    async def registrar(self, usuario_id: UsuarioId, pergunta: Perguntar,
                        opcoes_renderizadas: tuple[str, ...], agora: datetime) -> None: ...
    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None: ...
    async def aberta_mais_recente(self, usuario_id: UsuarioId, agora: datetime) -> PerguntaAberta | None: ...
    async def marcar_respondida(self, pergunta_id: PerguntaId, indice: int, agora: datetime) -> bool: ...  # primeira vence

# pausa.py  — implementação: comandos/usuarios (frente 2, PAUSAR/VOLTAR)
class PausaPort(Protocol):
    async def pausar(self, usuario_id: UsuarioId, motivo: Literal["crise", "pedido"], agora: datetime) -> None: ...

# eventos.py  — implementação: adaptadores/banco (MC-15)
class EventoDominio:
    tipo: TipoEvento; usuario_id: UsuarioId | None; ocorrido_em: datetime; dados: Mapping[str, str | int | bool]
class EventosPort(Protocol):
    async def registrar(self, evento: EventoDominio) -> None: ...

# crise.py  — implementação: modulos/crise (MC-10), síncrona e pura
class SinalCrise:
    termo_id: str; versao_lista: str           # nunca o texto
class DetectorCrisePort(Protocol):
    def detectar(self, texto: str) -> SinalCrise | None: ...
```

**Nomes reservados de fluxo** (a frente 2 registra com estes nomes): `onboarding`, `captura`, `apagar`, `pausar`, `voltar`, `ajuda`, `lembrete`. Fluxo padrão para texto livre: configuração `fluxo_padrao` (padrão `captura`). Fluxo de cadastro: `fluxo_cadastro` (padrão `onboarding`).

## Mudanças no contrato

| Provisório | Final | Motivo |
|---|---|---|
| tipos em `tehia/modulos/conversa/` | tipos em `tehia/shared/conversa/`; motor em `modulos/conversa/` | fluxos em outros módulos precisam implementar `Fluxo` e emitir `Acao`; import entre módulos é proibido (ADR 0018) |
| `handle(entrada, estado) -> list[Acao]` | `async Roteador.handle(entrada, estado, contexto) -> list[Acao]` | precisa do usuário, do relógio e das flags; IA e perguntas são I/O |
| `iniciar`/`tratar` síncronos | `async` | fluxos chamam os próprios casos de uso (ADR 0008) na mesma transação |
| `EstadoConversa(…, dados: dict, expira_em)` | + `atualizado_em`; `dados: DadosEstado` (Mapping) com `validar_dados` | limita tamanho para não guardar conversa bruta |
| `Acao` com 7 tipos | + `Pausar`, `AlertarOperador` | protocolo de crise (ADR-12) e comando PAUSAR |
| texto solto nas ações | `EnviarTexto`/`Perguntar` levam `ChaveTexto` + `variaveis`; o executor renderiza | textos só no pacote; teste de palavras proibidas cobre tudo |
| `Perguntar` sem dono | `Perguntar.fluxo` obrigatório | a resposta (etapa 1) volta para o fluxo que perguntou |
| `RegistrarEvento` livre | `TipoEvento` com regex; `dados` sem texto | ADR 0021 |
| — | `Contexto`, `UsuarioContexto`, `EventoProativo.id_evento` | definidos aqui |
| — | portas `IdentidadePort`, `PerguntasPort`, `PausaPort`, `EventosPort`, `DetectorCrisePort` | implementadas pela frente 2 / MC-10 / MC-15 |
| cascata 0–5 | + etapa 3b "cadastro" (status `novo`/`em_cadastro` → `onboarding`); etapa 5 atrás da flag `roteamento_ia_ativo` (desligada) com `fluxo_padrao` | sem IA extra por mensagem [I] |
| pacote de textos (YAML no motor ADR-08) | TOML lido com `tomllib` (stdlib) | sem dependência nova |

## Cards

Gate geral de todo card: `make verificar` e `! grep -rnw 'Any' src/`. Caminhos a partir da raiz do repo. Testes de integração (marcador `integracao`) precisam de `docker compose -f compose.dev.yml up -d --wait postgres`.

| # | Subtarefa | Arquivos | Aceite | Gate mecânico específico | Depende |
|---|---|---|---|---|---|
| MC-01 | Contrato do motor | `src/tehia/shared/conversa/{__init__,estado,entrada,acoes,contexto,fluxo}.py`, `src/tehia/shared/ids.py` (+`PerguntaId`), `tests/unit/shared/conversa/test_contrato.py` | tipos exatamente como no "Contrato final"; `validar_dados` reúne todos os erros (chave longa, str > 200, tipo inválido); `expirado()` correto na borda; `TipoEvento` inválido recusado | `uv run pytest tests/unit/shared/conversa -q`; `uv run mypy --strict src/tehia/shared/conversa`; `uv run lint-imports` | S2, S4 |
| MC-02 | Portas do motor, fakes e testes de contrato | `src/tehia/shared/portas/{identidade,perguntas,pausa,eventos,crise}.py`, `tests/fakes/{identidade,perguntas,pausa,eventos,detector_crise}.py`, `tests/contrato/test_{identidade,perguntas,pausa,eventos}.py` | testes de contrato parametrizados por implementação (a frente 2 só acrescenta a dela); `marcar_respondida` 2× = `True` e depois `False`; `aberta_mais_recente` ignora expirada e respondida; `identificar` 2× mesmo remetente = mesmo id | `uv run pytest tests/contrato -q` | MC-01 |
| MC-03 | Pacote de textos da Tehia | `src/tehia/modulos/conversa/textos/{__init__,carregador}.py`, `src/tehia/modulos/conversa/textos/pt_br.toml`, `tests/unit/conversa/textos/test_{carregador,palavras_proibidas,chaves_usadas}.py` | `Textos.renderizar(chave, variaveis) -> Resultado[str, Erro]` (chave ausente ou variável faltando = `Err`); chaves iniciais `geral.*`, `crise.resposta_fixa` (CVV 188, SAMU 192), `referencia.*`; teste proíbe palavras de culpa (ex.: falhou, atrasad, esqueceu, deveria, preguiça) e de saúde (diagnóstico, remédio, medicação, sintoma, tratamento, humor) [I: lista final com o Joel]; teste varre `src/` por `ChaveTexto("…")` e exige que toda chave exista; opções ≤ 20 car. | `uv run pytest tests/unit/conversa/textos -q`; Claude injeta "você falhou" num texto e o teste precisa **falhar** | MC-01 |
| MC-04 | Máquina de estados + fluxo de exemplo | `src/tehia/shared/conversa/maquina.py`, `src/tehia/modulos/_referencia/fluxo_exemplo/{__init__,fluxo}.py`, textos `referencia.*` em `pt_br.toml`, `tests/unit/shared/conversa/test_maquina.py`, `tests/unit/_referencia/test_fluxo_exemplo.py` | `FluxoPorPassos.tratar` despacha por `estado.passo`; passo desconhecido = `[LimparEstado, EnviarTexto("geral.recomecar")]`; `salvar`/`perguntar` carimbam o nome do fluxo; exemplo "nota rápida" (pergunta 1 Sim/2 Não → pede a nota → chama `criar_nota` → confirma) testado só com fakes | `uv run pytest tests/unit/shared/conversa tests/unit/_referencia -q` | MC-01, MC-03 |
| MC-05 | Migração do motor | `migrations/versions/<rev>_motor_conversa.py` | `estado_conversa(usuario_id uuid PK, fluxo text, passo text, dados jsonb, atualizado_em timestamptz, expira_em timestamptz)` + índice em `expira_em`; `acoes_executadas(chave text PK, executada_em timestamptz)`; nenhuma coluna de texto de mensagem; SQL explícito com `downgrade` real (ADR 0015) | `uv run alembic upgrade heads && uv run alembic check && uv run alembic downgrade -1 && uv run alembic upgrade heads` | S6 |
| MC-06 | Repositório do estado com TTL | `src/tehia/modulos/conversa/estado/providers/repositorio.py`, `src/tehia/modulos/conversa/estado/infra/{modelo,repositorio}.py`, `tests/fakes/estado_conversa.py`, `tests/integracao/conversa/test_estado_repositorio.py`, `pyproject.toml` (contrato de framework libera `tehia.modulos.*.*.infra`) | `obter(usuario_id, agora)` devolve `None` se expirado; `salvar` faz upsert e renova `expira_em = agora + 24 h`; `limpar` idempotente; `remover_expirados(agora) -> int`; o fake passa nos mesmos testes | `uv run pytest -m integracao tests/integracao/conversa/test_estado_repositorio.py`; `uv run lint-imports` | MC-01, MC-05 |
| MC-07 | Executor, fase transacional | `src/tehia/modulos/conversa/app/executor.py`, `tests/unit/conversa/test_executor_transacional.py` | separa as ações em fase 1 (`SalvarEstado`, `LimparEstado`, `RegistrarEvento`, `Pausar`, registro de `Perguntar`) e fase 2; fase 1 usa só repositório, `EventosPort`, `PausaPort`, `PerguntasPort`; `SalvarEstado` com fluxo diferente do estado ativo troca o estado; dados inválidos = evento `estado.recusado`, sem salvar | `uv run pytest tests/unit/conversa/test_executor_transacional.py -q` | MC-02, MC-03, MC-06 |
| MC-08 | Executor, efeitos idempotentes | `src/tehia/modulos/conversa/app/executor.py`, `src/tehia/modulos/conversa/app/providers/registro_execucao.py`, `src/tehia/modulos/conversa/app/infra/registro_execucao.py`, `tests/unit/conversa/test_executor_efeitos.py`, `tests/integracao/conversa/test_registro_execucao.py` | fase 2 só depois do commit; `EnviarTexto` renderiza e chama `CanalPort.enviar_texto`; `Perguntar` chama `CanalPort.perguntar`; `Agendar`/`Cancelar` pela `FilaPort` com a chave; `AlertarOperador` envia texto fixo sem conteúdo do usuário para `numero_operador` (config); chave `{id_entrada}:{indice}` marcada antes do envio e desmarcada se falhar (relança para retry); rodar 2× = 1 envio | `uv run pytest tests/unit/conversa/test_executor_efeitos.py -q`; `uv run pytest -m integracao tests/integracao/conversa/test_registro_execucao.py` | MC-07, MC-05 |
| MC-09 | Roteador mínimo + registro de fluxos | `src/tehia/modulos/conversa/app/{roteador,registro}.py`, `tests/unit/conversa/test_roteador_minimo.py` | etapas como lista ordenada de objetos `Etapa` (cada uma devolve decisão ou `None`); implementa 3 (fluxo ativo → `tratar`), 3b (cadastro → `onboarding.iniciar`), padrão (`fluxo_padrao` → `iniciar`; ausente = `geral.nao_entendi`); erro de fluxo vira resposta genérica + `LimparEstado`; sempre emite `rota.decidida`; fluxo não registrado = `geral.em_breve` | `uv run pytest tests/unit/conversa/test_roteador_minimo.py -q` | MC-02, MC-04 |
| MC-10 | Detector de crise | `src/tehia/modulos/crise/deteccao/dominio/{normalizar,detector}.py`, `src/tehia/modulos/crise/deteccao/dominio/termos_v1.toml`, `tests/unit/crise/test_detector.py` | normaliza (minúsculas, sem acento, letras repetidas, espaços) e casa termos e expressões com variações e erros comuns; devolve `SinalCrise(termo_id, versao_lista)`; teste de tabela com ≥ 30 positivos e ≥ 15 negativos; falso positivo aceito, falso negativo não; lista marcada "rascunho, revisão de psicólogo" [verificar] | `uv run pytest tests/unit/crise -q`; `grep -rnE 'httpx\|IAPort\|openrouter' src/tehia/modulos/crise` vazio | S2 |
| MC-11 | Guarda de crise no roteador (etapa 0) | `src/tehia/modulos/conversa/app/guarda_crise.py`, `src/tehia/modulos/conversa/app/roteador.py`, `tests/unit/conversa/test_guarda_crise.py` | roda primeiro para `MensagemRecebida` com texto (digitado, transcrito ou encaminhado); se disparar: `[LimparEstado, Pausar("crise"), EnviarTexto("crise.resposta_fixa"), AlertarOperador("crise"), RegistrarEvento("crise.detectada", {termo_id, versao})]` e para; `FakeIA` com 0 chamadas; com fluxo ativo o estado é limpo; resposta fixa não depende de flag | `uv run pytest tests/unit/conversa/test_guarda_crise.py -q`; Claude move a etapa para depois de "comando" e o teste precisa **falhar** | MC-09, MC-10 |
| MC-12 | Etapa 1, resposta de opção | `src/tehia/modulos/conversa/app/etapa_opcao.py`, `tests/unit/conversa/test_etapa_opcao.py` | `RespostaOpcao` → `por_id`; texto "1".."4" ou rótulo exato (sem acento/caixa) → `aberta_mais_recente`; `marcar_respondida` falso = ignora com evento `opcao.ignorada`; verdadeiro = `tratar` do fluxo dono (ou `iniciar` se não houver estado dele); texto livre segue a cascata e a pergunta continua aberta; cenários da spec `perguntas-com-opcoes` em teste de tabela | `uv run pytest tests/unit/conversa/test_etapa_opcao.py -q` | MC-09 |
| MC-13 | Etapas 2 e 4, comandos e regras | `src/tehia/modulos/conversa/app/{etapa_comando,etapa_regra}.py`, `tests/unit/conversa/test_etapas_comando_regra.py` | comando só com a mensagem inteira normalizada (APAGAR, PAUSAR, VOLTAR, AJUDA e sinônimos da tabela); "vou apagar a luz" **não** é comando; comando ganha de fluxo ativo; regras regex do registro em ordem, primeira vence | `uv run pytest tests/unit/conversa/test_etapas_comando_regra.py -q` | MC-09 |
| MC-14 | Etapa 5, LLM como último recurso | `src/tehia/modulos/conversa/app/etapa_ia.py`, `tests/unit/conversa/test_etapa_ia.py` | só com a flag `roteamento_ia_ativo`; chama `IAPort.classificar_intencao(texto, intencoes)` com os nomes de fluxo registrados; resposta fora da lista, erro ou timeout = `fluxo_padrao`; nunca roda antes da crise; evento `ia.roteamento` sem texto | `uv run pytest tests/unit/conversa/test_etapa_ia.py -q` | MC-13; S4 com `classificar_intencao` |
| MC-15 | Eventos e logs do motor | `migrations/versions/<rev>_eventos.py` [verificar se a migração inicial já cria `eventos`], `src/tehia/adaptadores/banco/eventos.py`, `src/tehia/observabilidade/logs.py` (campos `fluxo`, `passo`, `etapa`, `acao`, `tipo_evento`, `id_entrada`), `tests/integracao/test_eventos.py`, `tests/unit/observabilidade/test_campos_motor.py` | `eventos(id, usuario_id, tipo, dados jsonb, ocorrido_em)`; `dados` com valor str > 64 car. recusado; log de `rota.decidida` e de cada ação sem telefone nem texto | `uv run pytest -m integracao tests/integracao/test_eventos.py`; `uv run pytest tests/unit/observabilidade -q` | MC-02, S5, S6 |
| MC-16 | Caso de uso `ProcessarEntrada` | `src/tehia/modulos/conversa/app/processar_entrada.py`, `tests/unit/conversa/test_processar_entrada.py` | `executar(entrada) -> Resultado[None, list[Erro]]`: identifica o usuário, transcreve áudio pela `TranscricaoPort` (falha = `geral.audio_falhou`), monta `Contexto`, carrega estado, `handle`, fase 1, commit, fase 2; com `eco_ativo` roda só a etapa 0 e depois ecoa; áudio nunca guardado | `uv run pytest tests/unit/conversa/test_processar_entrada.py -q` | MC-08, MC-11, MC-06 |
| MC-17 | Worker chama o motor (substitui o roteador vazio da S11) | `src/tehia/apps/worker/{tarefas,composicao}.py`, `tests/unit/worker/test_processar_mensagem.py` | `processar_mensagem` desserializa e chama `ProcessarEntrada`; `composicao.py` monta `RegistroFluxos` (no início só `_referencia`) e as portas; tarefa com `lock` por usuário/remetente (mensagens do mesmo usuário em série); testes da S11 continuam verdes | `uv run pytest tests/unit/worker -q` com `InMemoryConnector` | MC-16, S11 |
| MC-18 | Entrada proativa | `src/tehia/modulos/conversa/app/etapa_proativo.py`, `src/tehia/apps/worker/tarefas.py` (`disparar_evento_proativo`), `src/tehia/adaptadores/procrastinate/fila.py` (serializa `EventoProativo`), `tests/unit/conversa/test_proativo.py` | `Agendar` → job com a chave; no disparo, `IdentidadePort.por_id`; usuário `pausado` = descarta com evento `proativo.suprimido`; vai direto ao `iniciar` do fluxo do evento (sem etapas 1–2); `SalvarEstado`/`LimparEstado` do proativo são descartados se houver outro fluxo ativo; disparo repetido do mesmo `id_evento` = 1 envio | `uv run pytest tests/unit/conversa/test_proativo.py tests/unit/worker -q` | MC-17, S7 |
| MC-19 | Limpeza do TTL | `src/tehia/apps/worker/tarefas.py` (periódica de hora em hora), `tests/unit/worker/test_limpar_estados.py` | `remover_expirados` roda de hora em hora e registra `estado.expirado` com a contagem; a leitura já ignora expirado, então a limpeza pode atrasar sem efeito no usuário | `uv run pytest tests/unit/worker/test_limpar_estados.py -q` | MC-06, MC-17 |
| MC-20 | Fronteiras e contrato dos fluxos | `pyproject.toml` (`[tool.importlinter]`), `tests/contrato/test_fluxos.py` | contratos: `tehia.shared.conversa` sem I/O nem frameworks; módulos independentes (`independence`); só `apps` importa `modulos.conversa.app`; teste parametrizado sobre todo fluxo do registro: `nome` único, toda `ChaveTexto` existe, `SalvarEstado.fluxo == nome`, `Perguntar` com 2–4 opções e `fluxo == nome`, `dados` válidos | `uv run lint-imports`; `uv run pytest tests/contrato/test_fluxos.py -q`; Claude injeta `from tehia.modulos.conversa.app import roteador` em `captura` e o lint precisa **falhar** | MC-04, MC-17 |
| MC-21 | Ponta a ponta local | `tests/integracao/conversa/test_motor_ponta_a_ponta.py` | Postgres real + `FakeCanal`: (a) exemplo da `_referencia` em 3 mensagens com estado salvo e limpo; (b) crise no meio do fluxo; (c) mesma mensagem processada 2× = 1 resposta; (d) estado com 25 h é ignorado; (e) stdout sem telefone nem texto | `uv run pytest -m integracao tests/integracao/conversa/test_motor_ponta_a_ponta.py` | MC-15, MC-18, MC-12, MC-13 |

**A frente 2 pode começar a partir de MC-04** (com MC-01 a MC-04 integrados): os fluxos herdam `FluxoPorPassos`, usam as portas e fakes da MC-02 e põem textos no `pt_br.toml`. A integração dos fluxos no worker (registrar em `composicao.py`) começa a partir de MC-17. A frente 2 também **implementa** `IdentidadePort` (usuarios), `PerguntasPort` (perguntas) e `PausaPort` (comandos), rodando os testes de contrato da MC-02.

## Paralelismo

Máximo 4 workers; testes de integração e migrações **um por vez** (um Postgres só); integração na `main` um card por vez, na ordem do grafo.

| Lote | Cards em paralelo | Observação |
|---|---|---|
| 1 | MC-01, MC-10, MC-05 | MC-10 só depende da S2; MC-05 da S6 |
| 2 | MC-02, MC-03, MC-06 | MC-06 é integração (único no banco) |
| 3 | MC-04, MC-07, MC-15 | MC-15 é integração: roda depois da MC-06 |
| 4 | MC-08, MC-09 | MC-08 tem integração |
| 5 | MC-11, MC-12, MC-13 | |
| 6 | MC-14, MC-16 | |
| 7 | MC-17 → MC-18, MC-19, MC-20 | |
| 8 | MC-21 | gate final da frente 1 |

Estimativa [I]: ~36 h de worker, 2,5 dias com 4 em paralelo (12–15/12). Se apertar para o go-live de 17/12, cortar nesta ordem: MC-14 (IA no roteador; o padrão já cobre), MC-19 (limpeza; a leitura ignora expirado), parte da MC-20. **Não cortar:** MC-10, MC-11, MC-16, MC-17 (crise e worker).

## Impacto no card do esqueleto

Sugestões, sem editar `card-esqueleto-arquitetura.md`:
- **S11:** trocar o aceite "chama um roteador vazio" por "chama um `ProcessadorEntrada` (Protocol com `executar(entrada)`) que a composição preenche; até a MC-17 a implementação é o eco". A MC-17 troca só a composição, sem mudar a assinatura da tarefa, então os testes da S11 e o Compose da S12 continuam valendo. Com `eco_ativo` ligado, **a guarda de crise roda antes do eco** (o protocolo não pode ser desligado).
- **S4:** `FilaPort.enfileirar` com `lock: str | None` (serializar por usuário) e `agendar` com payload tipado; `IAPort.classificar_intencao(texto, intencoes: tuple[str, ...]) -> Resultado[str | None, ErroIA]`; `TranscricaoPort` devolve `Resultado[str, ErroTranscricao]`; confirmar campos de `RespostaOpcao` (`pergunta_id: PerguntaId`, `indice`) [verificar].
- **S10:** enfileirar `processar_mensagem` também com `lock` pelo remetente, além do `queueing_lock=id_externo`.
- **S3/ADR 0018:** o contrato "Dominio nao importa frameworks" hoje só ignora `_referencia`, então quebra qualquer `infra/` com SQLAlchemy em outro módulo; e os contratos atuais usam `source_package`, que talvez não seja chave válida do import-linter (`source_modules`) [verificar]. MC-06 e MC-20 ajustam.
- **S12:** nada novo; as migrações MC-05 e MC-15 entram pelo serviço `migrar`.
- **Árvore:** acrescentar `src/tehia/shared/conversa/` e as portas `identidade`, `perguntas`, `pausa`, `eventos`, `crise`.

## Riscos e perguntas ao Joel

**Riscos:**
- A lista de termos de crise é rascunho técnico até a revisão de um psicólogo [verificar]; go-live com ela aceita falso positivo.
- `PausaPort` é implementada pela frente 2 (PAUSAR). Sem ela no go-live, a crise responde e alerta, mas não pausa lembretes: **dependência dura para 17/12**.
- A tabela `eventos` pode ser criada também pela migração inicial (etapa 8, 13/12) ou pela frente 2 [verificar]; quem chegar primeiro cria, a outra só usa.
- Fluxos chamam casos de uso dentro de `tratar` (mesma transação); se um fluxo enviar algo fora de `Acao`, quebra a idempotência. O teste de contrato (MC-20) e a revisão cobrem só parte disso [I].
- Duas mensagens seguidas do mesmo usuário em jobs paralelos corrompem o estado sem o `lock` por usuário (S4/S10).

**Perguntas (decisão de produto):**
1. Texto livre, sem fluxo ativo nem comando, vira **captura direto** (recomendado [I], sem custo extra de IA), ou a Tehia primeiro pergunta "Quer que eu anote como tarefa? 1 Sim · 2 Não"?
2. Alerta de crise ao operador: (a) mensagem para o seu WhatsApp pelo número da Tehia (recomendado, só "alerta de crise, usuário <id curto>", sem texto), (b) Telegram ou (c) e-mail? E depois da crise a Tehia fica **calada até a pessoa mandar VOLTAR** (ADR-12), certo?
3. Os textos da Tehia podem citar "TDAH" (ex.: "feita para quem tem TDAH")? Se não, entra na lista proibida do teste da MC-03. Quem revisa a lista de termos de crise antes de 17/12?
4. Comandos só com a palavra sozinha (APAGAR, PAUSAR, VOLTAR, AJUDA) mais poucos sinônimos (PARAR = PAUSAR), recomendado para evitar apagar por engano; ou aceitar frases como "quero apagar meus dados"?
