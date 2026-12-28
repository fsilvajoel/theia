from datetime import date, datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia, Situacao
from tehia.modulos.pontuacao.infra.modelo import (
    ConsentimentoBateriaModelo,
    DiaModelo,
    PontoEventoModelo,
    SequenciaModelo,
)
from tehia.modulos.pontuacao.providers.bateria import RepositorioBateria
from tehia.modulos.pontuacao.providers.fechamento import (
    ConsultaTarefasPesadas,
    RepositorioDias,
    RepositorioSequencias,
)
from tehia.modulos.pontuacao.providers.progresso import (
    ConsultaProgresso,
    ProgressoDia,
    SequenceReader,
)
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio


class PontuacaoRepositorioSqlAlchemy(
    PontuacaoRepositorio, ConsultaProgresso, ConsultaTarefasPesadas
):
    """Livro-razão sobre uma ``AsyncSession``.

    Não faz commit: fica com a unidade de trabalho de quem chamou.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def registrar(self, evento: PontoEvento) -> bool:
        resultado = await self._sessao.execute(
            insert(PontoEventoModelo)
            .values(
                id=evento.id,
                usuario_id=evento.usuario_id,
                tarefa_id=evento.tarefa_id,
                mensagem_id=evento.mensagem_id,
                pontos=int(evento.pontos),
                dia_local=evento.dia_local,
            )
            .on_conflict_do_nothing(index_elements=[PontoEventoModelo.tarefa_id])
            .returning(PontoEventoModelo.id)
        )
        return resultado.scalar_one_or_none() is not None

    async def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int:
        return (await self.progresso_do_dia(usuario_id, dia_local)).pontos

    async def progresso_do_dia(self, usuario_id: UUID, dia_local: str) -> ProgressoDia:
        resultado = await self._sessao.execute(
            select(func.coalesce(func.sum(PontoEventoModelo.pontos), 0), func.count()).where(
                PontoEventoModelo.usuario_id == usuario_id,
                PontoEventoModelo.dia_local == dia_local,
            )
        )
        pontos, concluidas = resultado.one()
        return ProgressoDia(
            dia_local=dia_local, pontos=int(pontos), tarefas_concluidas=int(concluidas)
        )

    async def concluiu_com_peso(self, usuario_id: UUID, dia: date, peso_minimo: int) -> bool:
        resultado = await self._sessao.execute(
            select(PontoEventoModelo.id)
            .where(
                PontoEventoModelo.usuario_id == usuario_id,
                PontoEventoModelo.dia_local == dia.isoformat(),
                PontoEventoModelo.pontos >= peso_minimo,
            )
            .limit(1)
        )
        return resultado.scalar_one_or_none() is not None


class RepositorioDiasSqlAlchemy(RepositorioDias):
    """Só executa na sessão recebida: o commit é da unidade de trabalho."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def por_dia(self, usuario_id: UUID, dia: date) -> Dia | None:
        resultado = await self._sessao.execute(
            select(DiaModelo)
            .where(DiaModelo.usuario_id == usuario_id, DiaModelo.dia_local == dia.isoformat())
            .execution_options(populate_existing=True)
        )
        modelo = resultado.scalar_one_or_none()
        if modelo is None:
            return None
        return Dia(
            usuario_id=modelo.usuario_id,
            dia=date.fromisoformat(modelo.dia_local),
            meta=modelo.meta,
            pontos=modelo.pontos,
            situacao=None if modelo.situacao is None else Situacao(modelo.situacao),
            fechado_em=modelo.fechado_em,
            resumo_enviado_em=modelo.resumo_enviado_em,
        )

    async def pontos_fechados(self, usuario_id: UUID, desde: date, ate: date) -> list[int]:
        resultado = await self._sessao.execute(
            select(DiaModelo.pontos)
            .where(
                DiaModelo.usuario_id == usuario_id,
                DiaModelo.dia_local.between(desde.isoformat(), ate.isoformat()),
                DiaModelo.fechado_em.is_not(None),
            )
            .order_by(DiaModelo.dia_local)
        )
        return list(resultado.scalars())

    async def definir_meta(self, usuario_id: UUID, dia: date, meta: int) -> bool:
        resultado = await self._sessao.execute(
            insert(DiaModelo)
            .values(usuario_id=usuario_id, dia_local=dia.isoformat(), meta=meta)
            .on_conflict_do_update(
                index_elements=[DiaModelo.usuario_id, DiaModelo.dia_local],
                set_={"meta": meta},
                where=DiaModelo.fechado_em.is_(None),
            )
            .returning(DiaModelo.usuario_id)
        )
        return resultado.scalar_one_or_none() is not None

    async def fechar(self, dia: Dia) -> None:
        fechamento = {
            "pontos": dia.pontos,
            "na_meta": dia.na_meta,
            "situacao": None if dia.situacao is None else dia.situacao.value,
            "fechado_em": dia.fechado_em,
        }
        await self._sessao.execute(
            insert(DiaModelo)
            .values(
                usuario_id=dia.usuario_id,
                dia_local=dia.dia.isoformat(),
                meta=dia.meta,
                **fechamento,
            )
            .on_conflict_do_update(
                index_elements=[DiaModelo.usuario_id, DiaModelo.dia_local],
                set_=fechamento,
                where=DiaModelo.fechado_em.is_(None),
            )
        )

    async def reservar_resumo(self, usuario_id: UUID, dia: date, agora: datetime) -> bool:
        resultado = await self._sessao.execute(
            update(DiaModelo)
            .where(
                DiaModelo.usuario_id == usuario_id,
                DiaModelo.dia_local == dia.isoformat(),
                DiaModelo.resumo_enviado_em.is_(None),
            )
            .values(resumo_enviado_em=agora)
            .returning(DiaModelo.usuario_id)
        )
        return resultado.scalar_one_or_none() is not None

    async def liberar_resumo(self, usuario_id: UUID, dia: date) -> None:
        await self._sessao.execute(
            update(DiaModelo)
            .where(DiaModelo.usuario_id == usuario_id, DiaModelo.dia_local == dia.isoformat())
            .values(resumo_enviado_em=None)
        )


class RepositorioBateriaSqlAlchemy(RepositorioBateria):
    """Só executa na sessão recebida: o commit é da unidade de trabalho."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def consentimento(self, usuario_id: UUID) -> ConsentimentoBateria:
        resultado = await self._sessao.execute(
            select(ConsentimentoBateriaModelo.estado).where(
                ConsentimentoBateriaModelo.usuario_id == usuario_id
            )
        )
        estado = resultado.scalar_one_or_none()
        return ConsentimentoBateria.AUSENTE if estado is None else ConsentimentoBateria(estado)

    async def marcar_consentimento_pedido(self, usuario_id: UUID, agora: datetime) -> bool:
        resultado = await self._sessao.execute(
            insert(ConsentimentoBateriaModelo)
            .values(
                usuario_id=usuario_id,
                estado=ConsentimentoBateria.AUSENTE.value,
                atualizado_em=agora,
            )
            .on_conflict_do_nothing(index_elements=[ConsentimentoBateriaModelo.usuario_id])
            .returning(ConsentimentoBateriaModelo.usuario_id)
        )
        return resultado.scalar_one_or_none() is not None

    async def salvar_consentimento(
        self, usuario_id: UUID, consentimento: ConsentimentoBateria, agora: datetime
    ) -> None:
        valores = {"estado": consentimento.value, "atualizado_em": agora}
        await self._sessao.execute(
            insert(ConsentimentoBateriaModelo)
            .values(usuario_id=usuario_id, **valores)
            .on_conflict_do_update(
                index_elements=[ConsentimentoBateriaModelo.usuario_id], set_=valores
            )
        )

    async def registrar_bateria(
        self, usuario_id: UUID, dia: date, bateria: Bateria, meta_sugerida: int
    ) -> int | None:
        resultado = await self._sessao.execute(
            insert(DiaModelo)
            .values(
                usuario_id=usuario_id,
                dia_local=dia.isoformat(),
                meta=meta_sugerida,
                bateria=bateria.value,
            )
            .on_conflict_do_update(
                index_elements=[DiaModelo.usuario_id, DiaModelo.dia_local],
                set_={"bateria": bateria.value},
                where=DiaModelo.fechado_em.is_(None),
            )
            .returning(DiaModelo.meta)
        )
        return resultado.scalar_one_or_none()

    async def apagar_do_usuario(self, usuario_id: UUID) -> None:
        await self._sessao.execute(
            update(DiaModelo)
            .where(DiaModelo.usuario_id == usuario_id, DiaModelo.bateria.is_not(None))
            .values(bateria=None)
        )

    async def apagar_todos(self) -> int:
        resultado = await self._sessao.execute(
            update(DiaModelo)
            .where(DiaModelo.bateria.is_not(None))
            .values(bateria=None)
            .returning(DiaModelo.usuario_id)
        )
        return len(resultado.all())


def _data(valor: str | None) -> date | None:
    return None if valor is None else date.fromisoformat(valor)


def _texto(valor: date | None) -> str | None:
    return None if valor is None else valor.isoformat()


def _streak(modelo: SequenciaModelo) -> EstadoSequencia:
    return EstadoSequencia(
        atual=modelo.atual,
        maior=modelo.maior,
        coringa_usado_semana=modelo.coringa_usado_semana,
        resgate_usado_em=_data(modelo.resgate_usado_em),
        quebrada_em=_data(modelo.quebrada_em),
        antes_da_quebra=modelo.antes_da_quebra,
        ultimo_dia=_data(modelo.ultimo_dia),
    )


class RepositorioSequenciasSqlAlchemy(RepositorioSequencias, SequenceReader):
    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def travar(self, usuario_id: UUID) -> EstadoSequencia:
        await self._sessao.execute(
            insert(SequenciaModelo)
            .values(usuario_id=usuario_id)
            .on_conflict_do_nothing(index_elements=[SequenciaModelo.usuario_id])
        )
        resultado = await self._sessao.execute(
            select(SequenciaModelo)
            .where(SequenciaModelo.usuario_id == usuario_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return _streak(resultado.scalar_one())

    async def read(self, user_id: UUID) -> EstadoSequencia:
        resultado = await self._sessao.execute(
            select(SequenciaModelo)
            .where(SequenciaModelo.usuario_id == user_id)
            .execution_options(populate_existing=True)
        )
        modelo = resultado.scalar_one_or_none()
        return EstadoSequencia() if modelo is None else _streak(modelo)

    async def salvar(self, usuario_id: UUID, estado: EstadoSequencia) -> None:
        await self._sessao.execute(
            update(SequenciaModelo)
            .where(SequenciaModelo.usuario_id == usuario_id)
            .values(
                atual=estado.atual,
                maior=estado.maior,
                coringa_usado_semana=estado.coringa_usado_semana,
                resgate_usado_em=_texto(estado.resgate_usado_em),
                quebrada_em=_texto(estado.quebrada_em),
                antes_da_quebra=estado.antes_da_quebra,
                ultimo_dia=_texto(estado.ultimo_dia),
            )
        )
