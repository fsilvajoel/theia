"""LISTA: mostra as pendentes, sem perguntar nada."""

from datetime import datetime, timedelta
from typing import ClassVar, Final
from zoneinfo import ZoneInfo

from tehia.modulos.comandos.fluxos.lista import pack_tasks
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado, SalvarEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import LISTED
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.tarefas import ListarPendentes, TarefaPendente
from tehia.shared.resultado import Ok, Resultado

_EMPTY = ChaveTexto("comandos.listar.vazia")
_LIST = ChaveTexto("comandos.listar.resumo")
_VALIDITY: Final = timedelta(hours=1)
_MAX_SHOWN: Final = 20


def _order(task: TarefaPendente, now: datetime) -> tuple[int, datetime]:
    """Atrasadas, depois as de hoje, as sem data e as próximas."""
    if task.quando is None:
        return 2, now
    local = task.quando.astimezone(now.tzinfo)
    if local < now:
        return 0, local
    return (1 if local.date() == now.date() else 3), local


def _line(task: TarefaPendente, now: datetime) -> str:
    if task.quando is None:
        return task.descricao
    local = task.quando.astimezone(now.tzinfo)
    when = "hoje" if local.date() == now.date() else local.strftime("%d/%m")
    late = ", atrasada" if local < now else ""
    return f"{task.descricao} ({when} às {local.strftime('%H:%M')}{late})"


class ListFlow(FluxoPorPassos):
    """A lista mostrada vale para "fiz 2": quem responde é o fluxo ``concluir``."""

    nome: ClassVar[str] = "listar"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(self, list_pending: ListarPendentes) -> None:
        self._list_pending = list_pending

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        now = contexto.agora.astimezone(ZoneInfo(contexto.usuario.fuso))
        pending = await self._list_pending(contexto.usuario.id)
        if not pending:
            return Ok([EnviarTexto(_EMPTY), LimparEstado()])
        ordered = sorted(pending, key=lambda t: _order(t, now))
        shown = ordered[:_MAX_SHOWN]
        lines = [f"{i}. {_line(t, now)}" for i, t in enumerate(shown, start=1)]
        if len(ordered) > len(shown):
            lines.append(f"E mais {len(ordered) - len(shown)}.")
        data = {**pack_tasks(shown, contexto.agora + _VALIDITY), LISTED: True}
        return Ok(
            [
                EnviarTexto(_LIST, {"resumo": "\n".join(lines)}),
                SalvarEstado(fluxo="concluir", passo="tarefa", dados=data),
            ]
        )
