from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import ColumnElement, func, select, update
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
    EditableTasks,
    RepositorioTarefas,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.lembretes import (
    TOQUES_MAXIMOS,
    LembreteAtivo,
    LembretesTarefasPort,
    OcorrenciaLembrada,
    contar_ausencias,
)


class RepositorioTarefasSQL(
    RepositorioTarefas, AlteracaoPeso, ConclusaoTarefas, LembretesTarefasPort, EditableTasks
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

    async def done_since(self, usuario_id: UsuarioId, since: datetime) -> list[Tarefa]:
        resultado = await self._sessao.execute(
            select(TarefaModelo)
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.FEITA.value,
                TarefaModelo.concluida_em >= since,
            )
            .order_by(TarefaModelo.concluida_em, TarefaModelo.id)
        )
        return [self._para_dominio(m) for m in resultado.scalars()]

    async def pending_count(self, usuario_id: UsuarioId) -> int:
        # Trava própria até o commit: criações simultâneas (web ou Muse) não passam juntas
        # pelo teto.
        await self._sessao.execute(
            select(func.pg_advisory_xact_lock(func.hashtextextended(f"web-tasks:{usuario_id}", 0)))
        )
        count = await self._sessao.scalar(
            select(func.count())
            .select_from(TarefaModelo)
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
        )
        return count or 0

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

    async def discard_pending(self, usuario_id: UsuarioId, tarefa_id: TarefaId) -> bool:
        resultado = await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == tarefa_id,
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
            .values(status=StatusTarefa.DESCARTADA.value)
            .returning(TarefaModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def skip_creation_notice(self, user_id: UsuarioId, task_id: TarefaId) -> None:
        """Quem criou já teve a confirmação (Muse): a varredura não manda o "Anotei".

        A marca igual a ``criada_em`` diz "nunca resumida" e fica fora do teto diário.
        """
        await self._mark_without_notice(user_id, TarefaModelo.id == task_id)

    async def keep_reminded_out_of_summary(self, user_id: UsuarioId) -> None:
        """Antes de remarcar: tarefa já lembrada não volta a entrar no resumo."""
        await self._mark_without_notice(user_id, TarefaModelo.aviso_hora_em.is_not(None))

    async def _mark_without_notice(self, user_id: UsuarioId, which: ColumnElement[bool]) -> None:
        await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.aviso_criacao_em.is_(None),
                which,
            )
            .values(aviso_criacao_em=TarefaModelo.criada_em)
        )

    async def restore(self, user_id: UsuarioId, task_id: TarefaId) -> bool:
        result = await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == task_id,
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.status == StatusTarefa.DESCARTADA.value,
            )
            .values(status=StatusTarefa.PENDENTE.value)
            .returning(TarefaModelo.id)
        )
        return result.scalar_one_or_none() is not None

    async def set_due(
        self, user_id: UsuarioId, task_id: TarefaId, due: datetime | None, touch: int | None
    ) -> bool:
        values: dict[str, datetime | int | None] = {
            "quando": due,
            "lembrete_toque": touch,
            "lembrete_em": None,
            "lembrete_respondido_em": None,
            "lembrete_recuperacao_em": None,
        }
        # Toques do zero: a varredura das tarefas da web pode avisar no horário novo.
        if touch is None:
            values["aviso_hora_em"] = None
        result = await self._sessao.execute(
            update(TarefaModelo)
            .where(
                TarefaModelo.id == task_id,
                TarefaModelo.usuario_id == user_id,
                TarefaModelo.status == StatusTarefa.PENDENTE.value,
            )
            .values(values)
            .returning(TarefaModelo.id)
        )
        return result.scalar_one_or_none() is not None

    async def reminder_touch(self, user_id: UsuarioId, task_id: TarefaId) -> int | None:
        return await self._sessao.scalar(
            select(TarefaModelo.lembrete_toque).where(
                TarefaModelo.id == task_id, TarefaModelo.usuario_id == user_id
            )
        )

    async def completed_after(self, user_id: UsuarioId, instant: datetime) -> bool:
        found = await self._sessao.scalar(
            select(TarefaModelo.id)
            .where(TarefaModelo.usuario_id == user_id, TarefaModelo.concluida_em > instant)
            .limit(1)
        )
        return found is not None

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

    async def reservar_recuperacao(
        self,
        usuario_id: UsuarioId,
        tarefa_id: UUID,
        toque: int,
        agora: datetime,
        espacamento: timedelta,
        limite: datetime,
    ) -> datetime | None:
        # Trava por pessoa até o commit: jobs simultâneos não pegam a mesma vaga.
        await self._sessao.execute(
            select(func.pg_advisory_xact_lock(func.hashtextextended(str(usuario_id), 0)))
        )
        elegivel = (
            TarefaModelo.id == tarefa_id,
            TarefaModelo.usuario_id == usuario_id,
            TarefaModelo.status == StatusTarefa.PENDENTE.value,
            (TarefaModelo.lembrete_toque.is_(None) | (TarefaModelo.lembrete_toque < toque)),
        )
        if await self._sessao.scalar(select(TarefaModelo.id).where(*elegivel)) is None:
            return None
        ultima = await self._sessao.scalar(
            select(func.max(TarefaModelo.lembrete_recuperacao_em)).where(
                TarefaModelo.usuario_id == usuario_id
            )
        )
        vaga = agora if ultima is None else max(agora, ultima + espacamento)
        if vaga <= limite:
            await self._sessao.execute(
                update(TarefaModelo).where(*elegivel).values(lembrete_recuperacao_em=vaga)
            )
        return vaga

    async def contar_sem_resposta_consecutivas(
        self, usuario_id: UsuarioId, tarefa_id_atual: UUID | None, agora: datetime
    ) -> int:
        consulta = (
            select(
                TarefaModelo.lembrete_toque,
                TarefaModelo.lembrete_em,
                TarefaModelo.lembrete_respondido_em,
            )
            .where(
                TarefaModelo.usuario_id == usuario_id,
                TarefaModelo.lembrete_em.is_not(None),
            )
            .order_by(TarefaModelo.lembrete_em.desc())
        )
        if tarefa_id_atual is not None:
            consulta = consulta.where(TarefaModelo.id != tarefa_id_atual)
        linhas = await self._sessao.execute(consulta)
        return contar_ausencias(
            (
                OcorrenciaLembrada(
                    linha.lembrete_toque, linha.lembrete_em, linha.lembrete_respondido_em
                )
                for linha in linhas
            ),
            agora,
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
