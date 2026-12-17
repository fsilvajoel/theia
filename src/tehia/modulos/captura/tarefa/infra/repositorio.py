from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Final
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.captura.tarefa.dominio.tarefa import (
    Conclusao,
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.captura.tarefa.providers.repositorio import (
    AlteracaoPeso,
    ConclusaoTarefas,
    RepositorioTarefas,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.lembretes import (
    TETO_SEM_RESPOSTA,
    TOQUES_MAXIMOS,
    LembreteAtivo,
    LembretesTarefasPort,
    ProximoToque,
)

_INTERVALO_NORMAL_MINUTOS: Final = 30


class RepositorioTarefasSQL(
    RepositorioTarefas, AlteracaoPeso, ConclusaoTarefas, LembretesTarefasPort
):
    """Repositório de tarefas sobre uma ``AsyncSession``.

    Só faz flush: commit e rollback ficam com a unidade de trabalho de quem chamou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]:
        modelos = [
            TarefaModelo(
                id=uuid4(),
                usuario_id=usuario_id,
                texto=t.texto,
                origem=t.origem.value,
                status=StatusTarefa.PENDENTE.value,
                peso=t.peso,
                quando=t.quando,
                # +1 us por item preserva a ordem de entrada na listagem
                criada_em=agora + timedelta(microseconds=i),
            )
            for i, t in enumerate(tarefas)
        ]
        self._sessao.add_all(modelos)
        await self._sessao.flush()
        return [self._para_dominio(m) for m in modelos]

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None:
        resultado = await self._sessao.execute(
            select(TarefaModelo).where(TarefaModelo.id == tarefa_id)
        )
        modelo = resultado.scalar_one_or_none()
        return None if modelo is None else self._para_dominio(modelo)

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]:
        resultado = await self._sessao.execute(
            select(TarefaModelo)
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
            .order_by(TarefaModelo.criada_em, TarefaModelo.id)
        )
        return [self._para_dominio(m) for m in resultado.scalars()]

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool:
        if status is StatusTarefa.FEITA:
            raise ValueError("tarefa.use_concluir_tarefa")
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(TarefaModelo.id == tarefa_id, TarefaModelo.usuario_id == usuario_id)
            .values(status=status.value)
            .returning(TarefaModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def alterar_peso(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, peso: PesoTarefa
    ) -> bool:
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == tarefa_id,
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status != StatusTarefa.DESCARTADA.value,
            )
            .values(peso=int(peso))
            .returning(TarefaModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def concluir(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, agora: datetime
    ) -> Conclusao | None:
        da_pessoa = (TarefaModelo.id == tarefa_id, TarefaModelo.usuario_id == usuario_id)
        # O UPDATE condicional trava a linha: duas conclusões simultâneas não transitam duas vezes.
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(*da_pessoa, TarefaModelo.status == StatusTarefa.PENDENTE.value)
            .values(status=StatusTarefa.FEITA.value, concluida_em=agora)
            .returning(TarefaModelo.peso)
        )
        peso = resultado.scalar_one_or_none()
        if peso is not None:
            return Conclusao(PesoTarefa(peso), agora_concluida=True)
        anterior = await self._sessao.execute(
            select(TarefaModelo.peso).where(
                *da_pessoa, TarefaModelo.status == StatusTarefa.FEITA.value
            )
        )
        peso = anterior.scalar_one_or_none()
        return None if peso is None else Conclusao(PesoTarefa(peso), agora_concluida=False)

    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        if toque < 1 or toque > TOQUES_MAXIMOS:
            raise ValueError("toque fora de 1..3")
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == tarefa_id,
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
                (TarefaModelo.lembrete_toque.is_(None) | (TarefaModelo.lembrete_toque < toque)),
            )
            .values(lembrete_toque=toque, lembrete_em=agora)
            .returning(TarefaModelo.texto)
        )
        return resultado.scalar_one_or_none()

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        resultado = await self._sessao.execute(
            select(TarefaModelo.id, TarefaModelo.lembrete_toque)
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
                TarefaModelo.lembrete_em.is_not(None),
            )
            .order_by(TarefaModelo.lembrete_em.desc())
            .limit(1)
        )
        linha = resultado.first()
        if linha is None:
            return None
        return LembreteAtivo(tarefa_id=linha.id, toque=linha.lembrete_toque)

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        return await self.concluir(usuario_id, TarefaId(tarefa_id), agora) is not None

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == tarefa_id,
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
            .values(lembrete_toque=TOQUES_MAXIMOS)
        )

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        """Registra que o usuário respondeu ao último toque (zera sequência sem resposta)."""
        da_pessoa = (TarefaModelo.id == tarefa_id, TarefaModelo.usuario_id == usuario_id)
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(*da_pessoa, TarefaModelo.status == StatusTarefa.PENDENTE.value)
            .values(lembrete_respondido_em=agora)
            .returning(TarefaModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def contar_sem_resposta_consecutivas(self, usuario_id: UsuarioId) -> int:
        """Conta ocorrências consecutivas de lembrete sem resposta do usuário.

        Considera tarefas pendentes ordenadas por ``lembrete_em`` decrescente.
        Para ao encontrar a primeira com ``lembrete_respondido_em`` não nulo.
        """
        resultado = await self._sessao.execute(
            select(TarefaModelo.lembrete_respondido_em)
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
                TarefaModelo.lembrete_em.is_not(None),
            )
            .order_by(TarefaModelo.lembrete_em.desc())
        )
        contador = 0
        for (respondido_em,) in resultado:
            if respondido_em is not None:
                break
            contador += 1
        return contador

    def calcular_proximo_toque(
        self,
        toque_atual: int,
        sem_resposta_consecutivas: int,
        intervalo_reduzido_minutos: int | None,
    ) -> ProximoToque | None:
        """Calcula quando e com qual intervalo agendar o próximo toque."""
        if toque_atual >= TOQUES_MAXIMOS:
            return None
        proximo_toque = toque_atual + 1
        if (
            sem_resposta_consecutivas >= TETO_SEM_RESPOSTA
            and intervalo_reduzido_minutos is not None
        ):
            intervalo = intervalo_reduzido_minutos
        else:
            intervalo = _INTERVALO_NORMAL_MINUTOS
        # O devido_em será calculado pelo fluxo com base no momento do agendamento
        # Retornamos apenas o toque e o intervalo; o devido_em é preenchido depois
        return ProximoToque(
            toque=proximo_toque,
            intervalo_minutos=intervalo,
            devido_em=datetime.min.replace(tzinfo=UTC),
        )

    @staticmethod
    def _para_dominio(modelo: TarefaModelo) -> Tarefa:
        return Tarefa(
            id=TarefaId(modelo.id),
            usuario_id=UsuarioId(modelo.usuario_id),
            texto=modelo.texto,
            origem=Origem(modelo.origem),
            status=StatusTarefa(modelo.status),
            peso=modelo.peso,
            quando=modelo.quando,
            criada_em=modelo.criada_em,
            concluida_em=modelo.concluida_em,
        )
