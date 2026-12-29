"""Pedido e resposta da IA que interpreta a conversa. Puro: sem canal, banco ou rede.

A IA só devolve ações; quem valida, executa e escreve a resposta é o código.
Vai no pedido: a mensagem, a data e as tarefas pendentes da própria pessoa,
com apelidos (T1, T2...). Nunca nome, telefone, ids ou dados de grupo.
"""

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Final
from uuid import UUID
from zoneinfo import ZoneInfo

from tehia.shared.conversa.done_command import fold
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.pseudonimizar import pseudonimizar

PROMPT_VERSION: Final = "v2"
"""Igual ao cabeçalho de ``prompts/interpretar.md``."""
MAX_PENDING: Final = 20
MAX_ACTIONS: Final = 3
_MAX_DESCRIPTION: Final = 120
_MAX_AHEAD: Final = timedelta(days=366)
_PROMPT: Final = Path(__file__).resolve().parent.parent / "prompts" / "interpretar.md"
_ALIAS: Final = re.compile(r"T([1-9][0-9]?)")
_MIN_WORD: Final = 3


class Verb(StrEnum):
    CREATE = "criar"
    COMPLETE = "concluir"
    RESCHEDULE = "remarcar"
    REMOVE = "remover"
    LIST = "listar"
    UNDO = "desfazer"
    HELP = "ajuda"
    CLARIFY = "esclarecer"
    OUT_OF_SCOPE = "fora_do_escopo"
    NOTHING = "nada"


_NEEDS_TASKS: Final = frozenset({Verb.COMPLETE, Verb.RESCHEDULE, Verb.REMOVE, Verb.CLARIFY})

SCHEMA: Final[dict[str, object]] = {
    "type": "object",
    "properties": {
        "acoes": {
            "type": "array",
            "maxItems": MAX_ACTIONS,
            "items": {
                "type": "object",
                "properties": {
                    "tipo": {"enum": [verb.value for verb in Verb]},
                    "tarefas": {"type": "array", "items": {"type": "string"}},
                    "descricao": {"type": "string"},
                    "quando": {"type": ["string", "null"]},
                    "peso": {"enum": [1, 3, 5]},
                    "sobre": {"enum": ["concluir", "remover", "remarcar"]},
                },
                "required": ["tipo"],
            },
        }
    },
    "required": ["acoes"],
}


@dataclass(frozen=True, slots=True)
class Snapshot:
    """O contexto da pessoa, com ids reais; só apelidos saem daqui."""

    pending: tuple[TarefaPendente, ...]
    shown: tuple[UUID, ...] = ()
    reminded: UUID | None = None
    last_changed: tuple[UUID, ...] = ()


@dataclass(frozen=True, slots=True)
class Action:
    verb: Verb
    tasks: tuple[UUID, ...] = ()
    description: str = ""
    due: datetime | None = None
    weight: int = 1
    about: Verb | None = None


class Problem(StrEnum):
    INVALID = "invalida"
    """Fora do formato ou apelido inexistente: segue o caminho sem IA."""
    NOTHING = "nada"
    """A IA entendeu que não há pedido: responde sem perguntar de novo ao modelo."""
    BAD_DATE = "data"
    """Horário passado ou longe demais: vira pergunta, nunca ação."""


def build_prompt(text: str, snapshot: Snapshot, now: datetime, timezone: str) -> str:
    zone = ZoneInfo(timezone)
    aliases = {task.id: f"T{i}" for i, task in enumerate(snapshot.pending, start=1)}
    data = {
        "agora": now.astimezone(zone).isoformat(timespec="minutes"),
        "dia_da_semana": ("seg", "ter", "qua", "qui", "sex", "sáb", "dom")[
            now.astimezone(zone).weekday()
        ],
        "fuso": timezone,
        "tarefas": [
            {
                "apelido": aliases[task.id],
                "descricao": pseudonimizar(task.descricao),
                "quando": None
                if task.quando is None
                else task.quando.astimezone(zone).isoformat(timespec="minutes"),
            }
            for task in snapshot.pending
        ],
        "lista_mostrada": [aliases[i] for i in snapshot.shown if i in aliases],
        "lembrete": aliases.get(snapshot.reminded) if snapshot.reminded else None,
        "ultima_mudanca": [aliases[i] for i in snapshot.last_changed if i in aliases],
        "mensagem": pseudonimizar(text),
    }
    template = _PROMPT.read_text(encoding="utf-8")
    return template.replace("{dados}", json.dumps(data, ensure_ascii=False))


def _tasks(raw: object, pending: Sequence[TarefaPendente]) -> tuple[UUID, ...] | None:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        return None
    found: list[UUID] = []
    for alias in raw:
        match = _ALIAS.fullmatch(alias) if isinstance(alias, str) else None
        if match is None or int(match[1]) > len(pending):
            return None
        found.append(pending[int(match[1]) - 1].id)
    return tuple(dict.fromkeys(found))


def _due(raw: object, now: datetime) -> datetime | None | Problem:
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        return Problem.INVALID
    try:
        due = datetime.fromisoformat(raw)
    except ValueError:
        return Problem.INVALID
    if due.tzinfo is None:
        return Problem.INVALID
    if not now < due <= now + _MAX_AHEAD:
        return Problem.BAD_DATE
    return due


def _action(raw: object, snapshot: Snapshot, now: datetime) -> Action | Problem:
    if not isinstance(raw, dict):
        return Problem.INVALID
    try:
        verb = Verb(str(raw.get("tipo")))
    except ValueError:
        return Problem.INVALID
    tasks = _tasks(raw.get("tarefas"), snapshot.pending)
    if verb is Verb.NOTHING or tasks is None or (verb in _NEEDS_TASKS and not tasks):
        return Problem.INVALID
    if verb is Verb.CREATE:
        description = raw.get("descricao")
        if not isinstance(description, str):
            return Problem.INVALID
        description = " ".join(description.split())
        if not (0 < len(description) <= _MAX_DESCRIPTION and description.isprintable()):
            return Problem.INVALID
        due = _due(raw.get("quando"), now)
        if isinstance(due, Problem):
            return due
        weight = raw.get("peso")
        return Action(
            verb, description=description, due=due, weight=weight if weight in (1, 3, 5) else 1
        )
    if verb is Verb.RESCHEDULE:
        due = _due(raw.get("quando"), now)
        if isinstance(due, Problem):
            return due
        return Problem.INVALID if due is None else Action(verb, tasks, due=due)
    if verb is Verb.CLARIFY:
        about = raw.get("sobre")
        if about not in ("concluir", "remover", "remarcar"):
            return Problem.INVALID
        return Action(verb, tasks, about=Verb(about))
    return Action(verb, tasks)


def parse_plan(
    raw: dict[str, object], snapshot: Snapshot, now: datetime
) -> tuple[Action, ...] | Problem:
    """Tudo ou nada: uma ação inválida descarta a resposta inteira."""
    listed = raw.get("acoes")
    if not isinstance(listed, list) or not 0 < len(listed) <= MAX_ACTIONS:
        return Problem.INVALID
    if all(isinstance(item, dict) and item.get("tipo") == Verb.NOTHING for item in listed):
        return Problem.NOTHING
    actions: list[Action] = []
    for item in listed:
        action = _action(item, snapshot, now)
        if isinstance(action, Problem):
            return action
        actions.append(action)
    return tuple(actions)


def is_backed(task_id: UUID, text: str, snapshot: Snapshot) -> bool:
    """Há algo no código que sustenta a escolha da IA, antes de concluir ou remover.

    Vale a tarefa lembrada ou recém-mudada, a única pendente, ou uma palavra do
    nome dela na mensagem. Sem isso, pergunta: tarefa errada custa caro.
    """
    if task_id in (snapshot.reminded, *snapshot.last_changed) or len(snapshot.pending) == 1:
        return True
    words = fold(text).split()
    description = next((t.descricao for t in snapshot.pending if t.id == task_id), "")
    return any(
        len(word) >= _MIN_WORD and word in words
        for word in fold(description).split()
        if word not in ("para", "pro", "pra", "com", "dos", "das", "uma")
    )
