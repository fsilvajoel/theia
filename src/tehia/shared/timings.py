"""Tempos e idas ao banco de um job, para o log ``mensagem.processada``.

O worker abre a coleta por mensagem; o motor marca as etapas e o fim da decisão, o
adaptador do canal soma o que gastou enviando e o worker conta as idas ao banco.
Fora de um job (rotinas, testes) nada é guardado.
Só guarda números: nunca texto, telefone ou nome.
"""

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field


@dataclass(slots=True)
class Timings:
    """Acumulador de um job, em milissegundos."""

    started: float
    clock: Callable[[], float]
    decision_ms: int | None = None
    send_ms: int = 0
    db_trips: int = 0
    db_seconds: float = 0.0
    stage_seconds: dict[str, float] = field(default_factory=dict)

    def stage_ms(self, name: str) -> int:
        """Total da etapa; zero quando ela não rodou."""
        return round(self.stage_seconds.get(name, 0.0) * 1000)


_CURRENT: ContextVar[Timings | None] = ContextVar("job_timings", default=None)


@contextmanager
def collect_timings(clock: Callable[[], float] = time.monotonic) -> Iterator[Timings]:
    """Abre a coleta do job atual; a decisão é contada a partir daqui."""
    timings = Timings(started=clock(), clock=clock)
    token = _CURRENT.set(timings)
    try:
        yield timings
    finally:
        _CURRENT.reset(token)


def elapsed_seconds() -> float | None:
    """Segundos já gastos no job atual; ``None`` fora de um job."""
    timings = _CURRENT.get()
    return None if timings is None else timings.clock() - timings.started


def mark_decided() -> None:
    """Fim da decisão: a resposta vai começar a sair. Só a primeira marca vale."""
    timings = _CURRENT.get()
    if timings is not None and timings.decision_ms is None:
        timings.decision_ms = round((timings.clock() - timings.started) * 1000)


def add_send_ms(ms: int) -> None:
    """Soma o tempo de uma chamada de envio ao canal (inclui a espera de "digitando")."""
    timings = _CURRENT.get()
    if timings is not None:
        timings.send_ms += ms


@contextmanager
def measure_stage(name: str) -> Iterator[None]:
    """Soma a duração do bloco à etapa ``name``, mesmo se ele falhar."""
    timings = _CURRENT.get()
    if timings is None:
        yield
        return
    started = timings.clock()
    try:
        yield
    finally:
        spent = timings.clock() - started
        timings.stage_seconds[name] = timings.stage_seconds.get(name, 0.0) + spent


def add_db_trip(seconds: float = 0.0) -> None:
    """Conta uma ida ao banco; commit e rollback entram sem duração."""
    timings = _CURRENT.get()
    if timings is not None:
        timings.db_trips += 1
        timings.db_seconds += seconds
