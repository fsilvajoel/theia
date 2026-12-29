"""Roda as frases inventadas do conjunto de conversas contra o modelo real (manual, custa dinheiro).

Uso, na raiz do repositório e com a chave só no ambiente (o ``.env`` não é lido)::

    OPENROUTER_API_KEY=... uv run python -m scripts.avaliar_modelos --limit 1

``--limit N`` usa só as N primeiras frases de cada grupo; sem ele vão todas. ``--model ID``
(repetível) troca a cadeia padrão do código. Cada modelo é chamado sozinho, sem reserva, com
os limites de ``LIMITES_POR_MODELO``, na extração de tarefas e no interpretador. Sai com 1
se algum modelo devolver erro, vazio ou resposta fora do formato; erro de acerto só é listado.

As frases vêm só de ``tests/integracao/conversa_conjunto``: nunca dado de usuário. A chave
nunca é impressa. Fica fora do CI e de ``make verificar``.
"""

# ruff: noqa: T201 - a saída deste script é o terminal
import argparse
import asyncio
import os
import statistics
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from itertools import groupby
from typing import Final
from uuid import uuid4

import httpx
from pydantic import SecretStr
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.integracao.conversa_conjunto import phrases
from tests.integracao.conversa_conjunto.cases import CASES
from tests.integracao.conversa_conjunto.harness import AGORA, Case, Remind, Say

from tehia.adaptadores.openrouter.cadeia import CADEIA_PADRAO
from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.ia import LIMITES_POR_MODELO, OpenRouterIA
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import CHAVE_LIMITE_DIARIO, ExtrairTarefas
from tehia.modulos.conversa.app.etapa_interpretador import TIMEOUT_SECONDS
from tehia.modulos.conversa.app.interpreter import (
    SCHEMA,
    Problem,
    Snapshot,
    Verb,
    build_prompt,
    parse_plan,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Err, Ok, Resultado

KEY_VARIABLE = "OPENROUTER_API_KEY"
_TIMEZONE: Final = "America/Sao_Paulo"
_PENDING: Final = ("Ligar pro dentista", "Comprar pão")
# Saídas do interpretador: o nome do "tipo" ou o problema que o código reconhece.
_HARMLESS: Final = frozenset({"listar", "ajuda", "esclarecer", "fora_do_escopo", "nada"})
_NO_TASK: Final = "sem tarefa"
_TASK: Final = "com tarefa"


@dataclass(frozen=True, slots=True)
class Phrase:
    group: str
    text: str
    accepted: frozenset[str]
    pending: tuple[str, ...] = _PENDING
    reminded: str | None = None


def _phrases(group: str, texts: Sequence[str], *accepted: str) -> tuple[Phrase, ...]:
    return tuple(Phrase(group, text, frozenset(accepted)) for text in texts)


def _case(name: str) -> Case:
    return next(case for case in CASES if case.name == name)


def set_messages() -> tuple[str, ...]:
    """Toda mensagem escrita no conjunto de conversas."""
    return tuple(step.text for case in CASES for step in case.steps if isinstance(step, Say))


def _from_case(name: str, *accepted: str) -> Phrase:
    """Mensagem, pendentes e lembrete de um caso do conjunto."""
    case = _case(name)
    said = next(step.text for step in case.steps if isinstance(step, Say))
    reminded = next((step.task for step in case.steps if isinstance(step, Remind)), None)
    return Phrase("conjunto", said, frozenset(accepted), case.tasks or _PENDING, reminded)


_REQUESTS: Final = (
    *phrases.LIST_REQUESTS,
    *phrases.HELP_REQUESTS,
    *phrases.PROGRESS_REQUESTS,
    *phrases.CHALLENGE_REQUESTS,
    *phrases.PAUSE_REQUESTS,
    *phrases.CLEAR_ALL_REQUESTS,
    *phrases.COMPLAINTS,
)
_SMALL_TALK: Final = tuple(
    next(step.text for step in _case(name).steps[::-1] if isinstance(step, Say))
    for name in ("valeu_depois_de_oi", "obrigado_depois_de_salvar")
)

# Extração: pedido ao bot e conversa solta não viram tarefa; tarefa de verdade vira.
PARSING: Final = (
    *_phrases("pedido", _REQUESTS, _NO_TASK),
    *_phrases("conversa", _SMALL_TALK, _NO_TASK),
    *_phrases("tarefa", phrases.TASKS, _TASK),
)
INTERPRETING: Final = (
    *_phrases("listar", phrases.LIST_REQUESTS, "listar"),
    *_phrases("ajuda", phrases.HELP_REQUESTS, "ajuda"),
    # Sem verbo próprio: só não pode mexer em tarefa.
    *_phrases(
        "sem_verbo",
        _REQUESTS[len(phrases.LIST_REQUESTS) + len(phrases.HELP_REQUESTS) :],
        *_HARMLESS,
    ),
    *_phrases("conversa", _SMALL_TALK, "nada"),
    *_phrases("tarefa", phrases.TASKS, "criar"),
    _from_case("muda_o_dentista", "remarcar"),
    _from_case("horario_passado_vira_pergunta", "remarcar", Problem.BAD_DATE.value),
    _from_case("daqui_a_uma_hora", "remarcar"),
    _from_case("concluir_com_outras_palavras", "concluir"),
    _from_case("concluir_sem_apoio_pergunta", "concluir", "esclarecer"),
    _from_case("criar_com_uma_chamada", "criar"),
    _from_case("conta_uma_piada", "fora_do_escopo"),
)


class _NoEvents:
    """Nada é gravado: o script não tem banco."""

    async def registrar(self, evento: EventoDominio) -> None:
        return None


@dataclass
class _Recorder:
    """Porta de IA que guarda o código do último erro."""

    inner: OpenRouterIA
    error: str | None = None

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        result = self.inner.completar(prompt, schema)
        self.error = result.erro.codigo if isinstance(result, Err) else None
        return result

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return self.inner.classificar_intencao(texto, intencoes)


@dataclass(frozen=True, slots=True)
class _Answer:
    got: str
    seconds: float
    useful: bool = True
    """Falso: erro, vazio ou fora do formato."""


@dataclass
class _Score:
    total: int = 0
    right: int = 0
    useless: int = 0
    times: list[float] = field(default_factory=list)
    misses: list[str] = field(default_factory=list)

    def add(self, phrase: Phrase, answer: _Answer) -> None:
        self.total += 1
        self.times.append(answer.seconds)
        self.useless += not answer.useful
        if answer.useful and answer.got in phrase.accepted:
            self.right += 1
        else:
            expected = " ou ".join(sorted(phrase.accepted))
            self.misses.append(f"[{phrase.group}] {phrase.text!r}: {answer.got} (quer {expected})")


def _parse(ia: _Recorder, phrase: Phrase) -> _Answer:
    extract = ExtrairTarefas(
        ia,
        FakeConfiguracao({CHAVE_LIMITE_DIARIO: "1000000"}),
        _NoEvents(),
        FakeRelogio(AGORA),
    )
    started = time.monotonic()
    result = asyncio.run(extract.executar(UsuarioId(uuid4()), phrase.text))
    seconds = time.monotonic() - started
    if isinstance(result, Ok):
        return _Answer(_TASK if result.valor else _NO_TASK, seconds)
    return _Answer(ia.error or result.erro.codigo, seconds, useful=False)


def _interpret(ia: _Recorder, phrase: Phrase) -> _Answer:
    pending = tuple(TarefaPendente(uuid4(), text, 1) for text in phrase.pending)
    reminded = next((t.id for t in pending if t.descricao == phrase.reminded), None)
    snapshot = Snapshot(pending, reminded=reminded)
    prompt = build_prompt(phrase.text, snapshot, AGORA, _TIMEZONE)
    started = time.monotonic()
    result = ia.completar(prompt, SCHEMA)
    seconds = time.monotonic() - started
    if isinstance(result, Err):
        return _Answer(result.erro.codigo, seconds, useful=False)
    plan = parse_plan(result.valor, snapshot, AGORA)
    if isinstance(plan, Problem):
        return _Answer(plan.value, seconds, useful=plan is not Problem.INVALID)
    verbs: list[Verb] = list(dict.fromkeys(action.verb for action in plan))
    return _Answer("+".join(verb.value for verb in verbs), seconds)


def _first(items: Sequence[Phrase], limit: int | None) -> list[Phrase]:
    return [p for _, group in groupby(items, lambda p: p.group) for p in list(group)[:limit]]


def _report(title: str, score: _Score) -> None:
    slow = sum(seconds > TIMEOUT_SECONDS for seconds in score.times)
    print(
        f"  {title}: {score.right}/{score.total} certas, {score.useless} sem resposta útil, "
        f"mediana {statistics.median(score.times):.1f}s, máximo {max(score.times):.1f}s, "
        f"{slow} acima de {TIMEOUT_SECONDS:.0f}s"
    )
    for miss in score.misses:
        print(f"    - {miss}")


def main(
    argv: Sequence[str] | None = None,
    *,
    env: Mapping[str, str] = os.environ,
    transport: httpx.BaseTransport | None = None,
) -> int:
    parser = argparse.ArgumentParser(description="Frases do conjunto contra o modelo real.")
    parser.add_argument("--model", action="append", help="ID do modelo (repetível)")
    parser.add_argument("--limit", type=int, help="frases por grupo")
    arguments = parser.parse_args(argv)
    models: list[str] = arguments.model or list(CADEIA_PADRAO)
    limit: int | None = arguments.limit
    if limit is not None and limit < 1:
        parser.error("--limit começa em 1")
    key = env.get(KEY_VARIABLE, "").strip()
    if not key:
        print(f"Defina {KEY_VARIABLE} no ambiente. Nada foi enviado.", file=sys.stderr)
        return 2
    client = OpenRouterCliente(SecretStr(key), transport)
    useless = 0
    try:
        for model in models:
            limits = LIMITES_POR_MODELO.get(model)
            print(f"{model}: {'sem limites na tabela' if limits is None else dict(limits)}")
            # Cadeia de um só: a reserva esconderia o modelo que falha.
            ia = _Recorder(OpenRouterIA(client, cadeia=partial(tuple, (model,))))
            for title, items, ask in (
                ("extração", PARSING, _parse),
                ("interpretador", INTERPRETING, _interpret),
            ):
                score = _Score()
                for phrase in _first(items, limit):
                    score.add(phrase, ask(ia, phrase))
                _report(title, score)
                useless += score.useless
    finally:
        client.fechar()
    print("OK" if not useless else f"FALHOU: {useless} sem resposta útil")
    return 0 if not useless else 1


if __name__ == "__main__":
    sys.exit(main())
