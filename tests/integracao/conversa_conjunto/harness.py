"""Arnês do conjunto de conversas: motor de produção, Postgres real, canal e IA falsos.

Cada passo é um job do worker (``MotorPorSessao``). Só canal, fila, IA,
transcrição, relógio e configuração são falsos. Todas as conversas são
inventadas. O que se compara é o estado final no banco e a resposta por chave
de texto ou trecho, nunca a frase inteira.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, time, timedelta
from string import Formatter
from uuid import uuid4

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.apps.worker.composicao import Compartilhadas, EventosEmBuffer, MotorPorSessao
from tehia.apps.worker.exclusao import montar_apagar_dados
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, MensagemRecebida, ReciboEnvio
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.mensagens import TIPO_VOTO
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.transcricao import FakeTranscricao

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)  # 9h em São Paulo


@dataclass(frozen=True, slots=True)
class Task:
    """Tarefa que a IA falsa "extrai" de uma mensagem."""

    text: str
    when: str | None = None
    weight: int = 1


@dataclass(frozen=True, slots=True)
class Say:
    text: str
    ai: tuple[Task, ...] = ()
    forwarded: bool = False
    plan: tuple[dict[str, object], ...] = ()
    """Ações que a IA falsa devolve ao interpretador; vazio é "nada" (ver ``ScriptedAI``)."""


@dataclass(frozen=True, slots=True)
class Remind:
    """Um toque de lembrete da tarefa chega antes da próxima mensagem."""

    task: str


@dataclass(frozen=True, slots=True)
class Vote:
    """Voto em enquete: o canal só entrega o rótulo escolhido."""

    label: str


@dataclass(frozen=True, slots=True)
class Media:
    """Foto ou figurinha (sem texto)."""


Step = Say | Remind | Vote | Media


@dataclass(frozen=True, slots=True)
class Case:
    name: str
    group: str
    steps: tuple[Step, ...]
    tasks: tuple[str, ...] = ()
    done: tuple[str, ...] = ()
    """Tarefas que devem terminar concluídas (nenhuma outra)."""
    created: tuple[str, ...] = ()
    """Tarefas novas que devem terminar pendentes."""
    removed: tuple[str, ...] = ()
    keys: tuple[str, ...] = ()
    """Chaves de texto que a resposta ao último passo precisa trazer."""
    contains: tuple[str, ...] = ()
    lacks: tuple[str, ...] = ()
    """Chaves de texto que a resposta ao último passo não pode trazer."""
    phase: int = 1
    """1 e 2: sem IA nova. 3: com o interpretador ligado."""
    ai_down: bool = False
    no_ai_calls: bool = False
    flags: tuple[str, ...] = ()
    """Chaves de configuração ligadas só neste caso."""


@dataclass
class ScriptedAI:
    """Devolve as tarefas do passo atual; sem roteiro, "nenhuma tarefa".

    Sem plano, o interpretador recebe "nada"; se o passo tem tarefa a anotar, recebe
    uma resposta sem ações (inválida), para a extração seguir como sem ele.
    """

    answer: tuple[Task, ...] = ()
    down: bool = False
    calls: int = 0
    plan: tuple[dict[str, object], ...] = ()

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.calls += 1
        if self.down:
            return Err(ErroIA(codigo="timeout", mensagem="demorou"))
        if "acoes" in json.dumps(schema):
            fallback: list[dict[str, object]] = [] if self.answer else [{"tipo": "nada"}]
            return Ok({"acoes": list(self.plan) or fallback})
        tasks: list[object] = [
            {"descricao": t.text, "quando": t.when, "peso": t.weight} for t in self.answer
        ]
        return Ok({"tarefas": tasks})

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="ia.erro", mensagem="roteamento desligado"))


@dataclass
class OrderedChannel(FakeCanal):
    """Canal falso que guarda a ordem de tudo o que saiu."""

    outbox: list[str] = field(default_factory=list)

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        self.outbox.append(texto)
        return await FakeCanal.enviar_texto(self, destino, texto)

    async def perguntar(
        self, destino: str, pergunta_id: str, texto: str, opcoes: tuple[str, ...]
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        self.outbox.append("\n".join((texto, *opcoes)))
        return await FakeCanal.perguntar(self, destino, pergunta_id, texto, opcoes)


@dataclass
class RoundTrips:
    """Conta idas ao banco: cada comando, commit e rollback."""

    total: int = 0
    statements: list[str] = field(default_factory=list)

    def attach(self, engine: AsyncEngine) -> None:
        def statement(*args: object) -> None:
            self.total += 1
            self.statements.append(" ".join(str(args[2]).split())[:90])

        def end(*_args: object) -> None:
            self.total += 1
            self.statements.append("COMMIT/ROLLBACK")

        event.listen(engine.sync_engine, "before_cursor_execute", statement)
        event.listen(engine.sync_engine, "commit", end)
        event.listen(engine.sync_engine, "rollback", end)


@dataclass(frozen=True, slots=True)
class Outcome:
    case: Case
    failures: tuple[str, ...]
    wrong_completion: bool
    round_trips: tuple[int, ...]


def matches(textos: Textos, key: str, reply: str) -> bool:
    """A resposta traz o texto da chave (com qualquer valor nas variáveis)."""
    template = textos.textos.get(key)
    if template is None:
        return False
    pattern = "".join(
        re.escape(literal) + ("" if name is None else ".*?")
        for literal, name, _spec, _conversion in Formatter().parse(template)
    )
    return re.search(pattern, reply, re.DOTALL) is not None


# Respostas que significam "me perdi": só valem quando o caso pede.
CONFUSED = (
    "captura.nao_entendi",
    "captura.sem_tarefa",
    "captura.nao_achei",
    "geral.nao_entendi",
    "geral.erro_generico",
    "conversa.ack_generico",
)


async def run_case(
    case: Case,
    sessions: async_sessionmaker[AsyncSession],
    trips: RoundTrips,
    *,
    smart: bool = False,
) -> Outcome:
    textos = Textos.carregar()
    clock = FakeRelogio(AGORA)
    values = {flag: "true" for flag in case.flags}
    if smart:
        values |= {"conversa_ia_ativa": "true", "conversa_ia_numeros": "*"}
    config = FakeConfiguracao(values)
    ai = ScriptedAI(down=case.ai_down)
    channel = OrderedChannel()
    worker = MotorPorSessao(
        sessions,
        Compartilhadas(
            canal=channel,
            fila=FakeFila(),
            transcricao=FakeTranscricao(),
            ia=ai,
            relogio=clock,
            config=config,
            textos=textos,
            extrator=ExtrairTarefas(ai, config, EventosEmBuffer(), clock),
        ),
    )
    user = UsuarioId(uuid4())
    phone = f"55119{uuid4().int % 10**8:08d}@s.whatsapp.net"
    message_ids: list[str] = []
    ids: dict[str, str] = {}
    async with sessions() as session:
        session.add(
            UsuarioModelo(
                id=user,
                canal="evolution",
                telefone=phone,
                nome="Ana",
                fuso="America/Sao_Paulo",
                horario_checkin=time(8, 0),
                status="ativo",
                consentiu_em=AGORA,
                criado_em=AGORA,
            )
        )
        await session.flush()
        if case.tasks:
            seeded = await RepositorioTarefasSQL(session).criar(
                user,
                [NovaTarefa(t, Origem.TEXTO, 1, None) for t in case.tasks],
                AGORA - timedelta(hours=1),
            )
            ids = {t.texto: str(t.id) for t in seeded}
        await session.commit()

    last_reply: list[str] = []
    per_turn: list[int] = []
    try:
        for step in case.steps:
            clock.definir(clock.agora() + timedelta(minutes=1))
            message_id = f"conj-{uuid4()}"
            message_ids.append(message_id)
            sent_before, trips_before = len(channel.outbox), trips.total
            ai.answer = step.ai if isinstance(step, Say) else ()
            ai.plan = step.plan if isinstance(step, Say) else ()
            entry: MensagemRecebida | EventoProativo
            if isinstance(step, Remind):
                entry = EventoProativo(
                    id_evento=message_id,
                    usuario_id=user,
                    fluxo="lembrete",
                    tipo="lembrete.toque",
                    dados={
                        "tarefa_id": ids[step.task],
                        "toque": 1,
                        "devido_em": clock.agora().isoformat(),
                    },
                    disparado_em=clock.agora(),
                )
            else:
                if isinstance(step, Say):
                    kind, body, forwarded = "texto", step.text, step.forwarded
                elif isinstance(step, Vote):
                    kind, body, forwarded = TIPO_VOTO, step.label, False
                else:
                    kind, body, forwarded = "midia", "", False
                entry = MensagemRecebida(
                    canal="evolution",
                    id_externo=message_id,
                    remetente=phone,
                    tipo=kind,
                    texto=body,
                    encaminhada=forwarded,
                    recebida_em=clock.agora().isoformat(),
                )
            result = await worker.executar(entry)
            assert isinstance(result, Ok), result
            last_reply = channel.outbox[sent_before:]
            if not isinstance(step, Remind):
                per_turn.append(trips.total - trips_before)

        async with sessions() as session:
            rows = await session.execute(
                text("SELECT texto, status FROM tarefas WHERE usuario_id = :u"), {"u": user}
            )
            final = [(str(r[0]).casefold(), str(r[1])) for r in rows]
    finally:
        async with sessions() as session:
            await montar_apagar_dados(session)(user)
            for message_id in message_ids:
                await session.execute(
                    text("DELETE FROM acoes_executadas WHERE chave LIKE :p"),
                    {"p": f"{message_id}:%"},
                )
            await session.commit()

    failures: list[str] = []
    done = sorted(t for t, s in final if s == "feita")
    pending = sorted(t for t, s in final if s == "pendente")
    wanted_done = sorted(t.casefold() for t in case.done)
    wanted_pending = sorted(
        t.casefold()
        for t in (*case.tasks, *case.created)
        if t not in case.done and t not in case.removed
    )
    if done != wanted_done:
        failures.append(f"concluídas {done}, esperado {wanted_done}")
    if pending != wanted_pending:
        failures.append(f"pendentes {pending}, esperado {wanted_pending}")
    joined = "\n".join(last_reply)
    failures.extend(f"faltou {k}" for k in case.keys if not matches(textos, k, joined))
    failures.extend(
        f"faltou o trecho {c!r}" for c in case.contains if c.casefold() not in joined.casefold()
    )
    forbidden = [*case.lacks, *(k for k in CONFUSED if k not in case.keys)]
    failures.extend(f"veio {k}" for k in forbidden if matches(textos, k, joined))
    if not last_reply:
        failures.append("sem resposta")
    if case.no_ai_calls and ai.calls:
        failures.append(f"chamou a IA {ai.calls} vez(es)")
    if failures:
        failures.append(f"resposta: {json.dumps(joined[:200], ensure_ascii=False)}")
    return Outcome(case, tuple(failures), bool(set(done) - set(wanted_done)), tuple(per_turn))
