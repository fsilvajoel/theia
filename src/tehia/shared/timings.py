"""Tempos de decisão e de envio de um job, para o log ``mensagem.processada``.

O worker abre a coleta por mensagem; o motor marca o fim da decisão e o adaptador do
canal soma o que gastou enviando. Fora de um job (rotinas, testes) nada é guardado.
Só guarda números: nunca texto, telefone ou nome.
"""

import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass(slots=True)
class Timings:
    """Acumulador de um job, em milissegundos."""

    started: float
    clock: Callable[[], float]
    decision_ms: int | None = None
    send_ms: int = 0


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
