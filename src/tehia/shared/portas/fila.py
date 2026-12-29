from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import Protocol

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado

# Mesma forma de ``procrastinate.types.JSONValue``, sem importar o framework.
type JSONValue = dict[str, JSONValue] | list[JSONValue] | str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class ErroFila(Erro):
    pass


# Tarefa que processa uma linha de ``mensagens_pendentes``.
TAREFA_MENSAGEM_RECEBIDA = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"


def chave_unica_mensagem(canal: str, id_externo: str) -> str:
    """``queueing_lock`` do job da mensagem; fica gravado mesmo depois de o job terminar."""
    return f"{canal}:{id_externo}"


def chave_lock_conversa(canal: str, remetente: str) -> str:
    """Lock da fila por remetente: mensagens da mesma pessoa rodam em série.

    Usa um resumo, para o telefone não aparecer na tabela de jobs.
    """
    resumo = sha256(f"{canal}:{remetente}".encode()).hexdigest()[:32]
    return f"conversa:{resumo}"


class FilaPort(Protocol):
    async def enfileirar(
        self,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
        queueing_lock: str | None = None,
        lock: str | None = None,
    ) -> Resultado[str, ErroFila]: ...

    async def agendar(
        self, chave: str, quando: datetime, nome_tarefa: str, kwargs: dict[str, JSONValue]
    ) -> Resultado[str, ErroFila]: ...

    async def cancelar(self, chave: str) -> Resultado[None, ErroFila]: ...
