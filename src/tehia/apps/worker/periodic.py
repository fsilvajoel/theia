"""Registro único das tarefas periódicas do worker."""

from collections.abc import Callable, Coroutine
from typing import cast

from procrastinate import App

PeriodicTask = Callable[[int], Coroutine[None, None, None]]


def register_periodic(app: App, cron: str, name: str, task: PeriodicTask) -> None:
    """``queueing_lock`` evita rodadas empilhadas."""
    # O decorator empilhado do procrastinate dispara um erro interno do mypy 1.15.0
    # (aparece com o cache incremental); a chamada com ``cast`` contorna sem mudar
    # o comportamento em tempo de execução.
    cast("Callable[[PeriodicTask], object]", app.periodic(cron=cron))(
        app.task(name=name, queue="default", queueing_lock=name, lock=name)(task)
    )
