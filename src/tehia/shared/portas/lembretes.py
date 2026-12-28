"""Porta do lembrete sobre as tarefas: toques enviados e resposta ao último toque."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final, Protocol
from uuid import UUID, uuid5

from tehia.shared.dias_ativos import ActiveProgress
from tehia.shared.ids import PerguntaId, UsuarioId

TOQUES_MAXIMOS: Final = 3
TETO_SEM_RESPOSTA: Final = 2  # ocorrências consecutivas sem resposta para reduzir ritmo
# Tempo para responder antes de a ocorrência contar como ausência.
_ESPERA_APOS_ULTIMO_TOQUE: Final = timedelta(minutes=30)
_ESPERA_SEM_ULTIMO_TOQUE: Final = timedelta(hours=2)


def reminder_question_id(tarefa_id: UUID, toque: int) -> PerguntaId:
    """Id da pergunta de um toque, derivado da tarefa: permite fechá-la sem coluna própria."""
    return PerguntaId(uuid5(tarefa_id, f"lembrete.{toque}"))


@dataclass(frozen=True, slots=True)
class OcorrenciaLembrada:
    """Situação do último toque de uma ocorrência, para contar ausências."""

    toque: int
    lembrete_em: datetime
    respondido_em: datetime | None


def contar_ausencias(ocorrencias: Iterable[OcorrenciaLembrada], agora: datetime) -> int:
    """Ausências consecutivas, da ocorrência mais recente para a mais antiga.

    A ocorrência ainda aberta (3º toque há menos de 30 min ou toque anterior há menos
    de 2 h) não conta nem interrompe; a primeira respondida interrompe.
    """
    total = 0
    for ocorrencia in ocorrencias:
        if ocorrencia.respondido_em is not None:
            break
        espera = (
            _ESPERA_APOS_ULTIMO_TOQUE
            if ocorrencia.toque >= TOQUES_MAXIMOS
            else _ESPERA_SEM_ULTIMO_TOQUE
        )
        if agora - ocorrencia.lembrete_em >= espera:
            total += 1
    return total


@dataclass(frozen=True, slots=True)
class LembreteAtivo:
    """Tarefa pendente que recebeu o toque mais recente da pessoa."""

    tarefa_id: UUID
    toque: int  # último toque registrado, de 1 a ``TOQUES_MAXIMOS``


@dataclass(frozen=True, slots=True)
class PedidoConclusao:
    """Dados de um "Fiz" respondido ao lembrete."""

    usuario_id: UsuarioId
    tarefa_id: UUID
    fuso: str
    mensagem_id: str
    agora: datetime


@dataclass(frozen=True, slots=True)
class CompletionProgress:
    """Progresso do dia depois de um "Fiz" pontuado."""

    day_points: int
    day_goal: int
    streak_restored: bool = False
    active: ActiveProgress | None = None
    """Só no jogo único; com ele, pontos e meta não são mostrados."""


class ConclusaoPorLembretePort(Protocol):
    """Ponto de integração TD-01: quem conclui a tarefa no "Fiz".

    A implementação de pontos entra no lugar da padrão (não depois dela), para
    concluir e pontuar na mesma transição. Precisa ser idempotente.
    Devolve ``None`` quando não há progresso a mostrar.
    """

    async def concluir(self, pedido: PedidoConclusao) -> CompletionProgress | None: ...


class LembretesTarefasPort(Protocol):
    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        """Grava o toque e devolve a descrição da tarefa para o envio.

        Só grava (atômico) se a tarefa é da pessoa, está pendente e ``toque`` é
        maior que o último registrado. ``None``: não enviar (feita, descartada,
        apagada, encerrada no dia ou toque repetido).
        """
        ...

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        """Tarefa pendente da pessoa com o toque mais recente; ``None`` se não há."""
        ...

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        """Marca a tarefa como feita (idempotente); falso se não é da pessoa ou foi descartada."""
        ...

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        """Hoje não: nenhum toque novo desta tarefa é gravado; ela segue pendente."""
        ...

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        """Registra que o usuário respondeu ao último toque (zera sequência sem resposta).

        Idempotente: se já foi respondido, não faz nada e devolve True.
        """
        ...

    async def reservar_recuperacao(
        self,
        usuario_id: UsuarioId,
        tarefa_id: UUID,
        toque: int,
        agora: datetime,
        espacamento: timedelta,
        limite: datetime,
    ) -> datetime | None:
        """Vaga para enviar um toque atrasado, a ``espacamento`` da última vaga da pessoa.

        Atômico por pessoa. A vaga só é gravada se não passar de ``limite``; quem chama
        decide o que fazer quando passa. ``None``: o toque já não é elegível.
        """
        ...

    async def contar_sem_resposta_consecutivas(
        self, usuario_id: UsuarioId, tarefa_id_atual: UUID | None, agora: datetime
    ) -> int:
        """Aplica ``contar_ausencias`` às ocorrências da pessoa, de qualquer status.

        Exclui ``tarefa_id_atual`` (a ocorrência que está sendo enviada agora).
        """
        ...
