"""Interpretador: validação do plano, pedido enviado à IA e travas da etapa."""

import time
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.modulos.conversa.app.etapa_interpretador import EtapaInterpretador
from tehia.modulos.conversa.app.interpreter import (
    PROMPT_VERSION,
    Action,
    Problem,
    Snapshot,
    Verb,
    build_prompt,
    is_backed,
    parse_plan,
)
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Err, Ok, Resultado

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
DENTIST = TarefaPendente(uuid4(), "Ligar pro dentista", 1)
BREAD = TarefaPendente(uuid4(), "Comprar pão", 1)
SNAPSHOT = Snapshot((DENTIST, BREAD))


def test_prompt_has_aliases_and_no_identifiers() -> None:
    prompt = build_prompt("me liga no 11 91234-5678", SNAPSHOT, NOW, "America/Sao_Paulo")
    assert "T1" in prompt
    assert "[TELEFONE]" in prompt
    assert "91234" not in prompt
    assert str(DENTIST.id) not in prompt


def test_prompt_keeps_nothing_only_for_messages_without_request_or_task() -> None:
    prompt = build_prompt("talvez o relatório", SNAPSHOT, NOW, "America/Sao_Paulo")
    assert prompt.startswith(f"[interpretar {PROMPT_VERSION}]")
    assert PROMPT_VERSION == "v2"
    assert "- nada: a mensagem não tem pedido nem tarefa" in prompt
    assert "não tem certeza" not in prompt
    assert 'Nunca use "nada" por estar na dúvida' in prompt


@pytest.mark.parametrize(
    "action",
    [
        {"tipo": "remover", "tarefas": ["T9"]},
        {"tipo": "concluir"},
        {"tipo": "criar", "descricao": ""},
        {"tipo": "criar", "descricao": "x" * 121},
        {"tipo": "remarcar", "tarefas": ["T1"]},
        {"tipo": "remarcar", "tarefas": ["T1"], "quando": "2026-12-20T09:00:00"},
        {"tipo": "apagar_tudo"},
        {"tipo": "nada"},  # "nada" misturado com ação
    ],
)
def test_invalid_action_discards_the_whole_plan(action: dict[str, object]) -> None:
    plan: dict[str, object] = {"acoes": [{"tipo": "listar"}, action]}
    assert parse_plan(plan, SNAPSHOT, NOW) is Problem.INVALID


def test_nothing_alone_is_not_an_invalid_answer() -> None:
    assert parse_plan({"acoes": [{"tipo": "nada"}]}, SNAPSHOT, NOW) is Problem.NOTHING
    assert parse_plan({"acoes": []}, SNAPSHOT, NOW) is Problem.INVALID


def test_past_date_is_reported() -> None:
    plan: dict[str, object] = {
        "acoes": [{"tipo": "remarcar", "tarefas": ["T1"], "quando": "2026-12-01T09:00:00-03:00"}]
    }
    assert parse_plan(plan, SNAPSHOT, NOW) is Problem.BAD_DATE


def test_valid_plan_maps_aliases_to_tasks() -> None:
    plan: dict[str, object] = {"acoes": [{"tipo": "concluir", "tarefas": ["T2"]}]}
    assert parse_plan(plan, SNAPSHOT, NOW) == (Action(Verb.COMPLETE, (BREAD.id,)),)


def test_conclusion_needs_evidence_in_the_message() -> None:
    assert is_backed(DENTIST.id, "resolvi o dentista", SNAPSHOT)
    assert not is_backed(DENTIST.id, "resolvi aquilo", SNAPSHOT)
    assert is_backed(DENTIST.id, "resolvi aquilo", Snapshot((DENTIST,)))


class SlowAI:
    def __init__(self, delay: float = 0.0, verb: str = "listar") -> None:
        self.delay = delay
        self.verb = verb
        self.calls = 0

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.calls += 1
        time.sleep(self.delay)
        return Ok({"acoes": [{"tipo": self.verb}]})

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo="x", mensagem="x"))


class StubPort:
    def __init__(self, admitted: bool = True) -> None:
        self.admitted = admitted
        self.outcomes: list[str] = []
        self.misses = 0

    async def nothing_found(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> list[Acao]:
        self.misses += 1
        return [EnviarTexto(ChaveTexto("captura.nao_achei"))]

    async def admit(self, contexto: Contexto) -> bool:
        return self.admitted

    async def snapshot(self, estado: EstadoConversa | None, contexto: Contexto) -> Snapshot:
        return SNAPSHOT

    async def record_call(self, contexto: Contexto, outcome: str, ms: int) -> None:
        self.outcomes.append(outcome)

    async def apply(
        self,
        actions: Sequence[Action],
        text: str,
        entrada: MensagemRecebida,
        snapshot: Snapshot,
        contexto: Contexto,
    ) -> list[Acao] | None:
        return []


async def _run(
    ai: SlowAI,
    port: StubPort,
    numbers: str = "5511900000000",
    active: str = "true",
    forwarded: bool = False,
) -> bool:
    config = FakeConfiguracao({"conversa_ia_ativa": active, "conversa_ia_numeros": numbers})
    stage = EtapaInterpretador(config, ai, port, timeout_s=0.05)
    context = Contexto(
        UsuarioContexto(
            UsuarioId(uuid4()), "ativo", "America/Sao_Paulo", "5511900000000@s.whatsapp.net"
        ),
        NOW,
        "m1",
        {},
    )
    message = MensagemRecebida("evolution", "m1", "r", "texto", "quero ver tudo", forwarded, "")
    return await stage.aplicar(message, None, context) is not None


async def test_released_number_is_interpreted() -> None:
    port = StubPort()
    assert await _run(SlowAI(), port)
    assert port.outcomes == ["ok"]


@pytest.mark.parametrize(
    ("numbers", "active", "forwarded"),
    [("", "true", False), ("5511911111111", "true", False), ("*", "false", False),
     ("*", "true", True)],
)  # fmt: skip
async def test_off_unlisted_or_forwarded_never_calls(
    numbers: str, active: str, forwarded: bool
) -> None:
    ai = SlowAI()
    assert not await _run(ai, StubPort(), numbers, active, forwarded)
    assert ai.calls == 0


async def test_daily_limit_skips_the_call() -> None:
    ai = SlowAI()
    assert not await _run(ai, StubPort(admitted=False))
    assert ai.calls == 0


async def test_slow_ai_falls_back() -> None:
    port = StubPort()
    assert not await _run(SlowAI(delay=0.3), port)
    assert port.outcomes == ["timeout"]


async def test_nothing_answers_without_falling_back() -> None:
    ai, port = SlowAI(verb="nada"), StubPort()
    assert await _run(ai, port)
    assert (ai.calls, port.misses, port.outcomes) == (1, 1, ["nada"])


async def test_invalid_answer_falls_back() -> None:
    port = StubPort()
    assert not await _run(SlowAI(verb="apagar_tudo"), port)
    assert (port.misses, port.outcomes) == (0, ["invalida"])
