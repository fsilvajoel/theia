"""Apoio aos comandos que listam as pendentes e esperam um número."""

from datetime import datetime
from typing import Final

from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import ESPERA_NUMERO, DadosEstado, EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.tarefas import TarefaPendente

_CANCELAR: Final = "cancelar"
# Teto do texto de um valor de estado.
_DESCRICAO_MAXIMA: Final = 200


def reply_text(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida | RespostaOpcao):
        return entrada.texto.strip().lower()
    return ""


def is_closed(texto: str, estado: EstadoConversa, contexto: Contexto) -> bool:
    """Cancelamento pedido ou prazo vencido."""
    expira_em = estado.dados.get("expira_em")
    vencido = not isinstance(expira_em, str) or contexto.agora >= datetime.fromisoformat(expira_em)
    return texto == _CANCELAR or vencido


def task_count(dados: DadosEstado) -> int:
    total = dados.get("n")
    return total if isinstance(total, int) else 0


def chosen_index(texto: str, dados: DadosEstado) -> int | None:
    """Posição (a partir de zero) do número respondido; ``None`` se não está na lista."""
    return next((i for i in range(task_count(dados)) if texto == str(i + 1)), None)


def pack_tasks(pendentes: list[TarefaPendente], expira_em: datetime) -> DadosEstado:
    """Guarda ids, descrições e pesos na ordem listada."""
    dados: dict[str, str | int | bool | None] = {
        ESPERA_NUMERO: True,
        "expira_em": expira_em.isoformat(),
        "n": len(pendentes),
    }
    for i, tarefa in enumerate(pendentes):
        dados[f"t{i}_id"] = str(tarefa.id)
        dados[f"t{i}_d"] = tarefa.descricao[:_DESCRICAO_MAXIMA]
        dados[f"t{i}_p"] = tarefa.peso
    return dados
