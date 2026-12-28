"""Check-in da manhã no horário escolhido de cada pessoa ativa.

Módulo próprio: a composição do worker registra com ``registrar_checkin``.

O job roda a cada 5 minutos e, para cada pessoa ativa com horário de
check-in e consentimento, envia o check-in uma vez por dia na janela de 2h
depois do horário agendado no fuso local dela. A chave de idempotência é
pessoa + dia local, marcada antes do envio; se o canal recusar, a marca é
desfeita para a próxima rodada tentar de novo.
"""

from collections.abc import AsyncIterator, Callable, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Final, Protocol, cast
from zoneinfo import ZoneInfo

import structlog
from procrastinate import App
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.unidade_trabalho import UnidadeTrabalho
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.pontuacao.dominio.meta import DIAS_DE_HISTORICO, META_PADRAO
from tehia.modulos.pontuacao.fluxos.meta import suggestion_data
from tehia.modulos.pontuacao.infra.repositorio import RepositorioDiasSqlAlchemy
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, TipoEvento
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.dias_ativos import load_streak
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .bateria import PerguntaBateriaSQL
from .espacamento import aguardar_espacamento
from .fechamento import PendenciasPort, _curta, _texto
from .fechamento_sql import PendenciasSQL
from .link_turn import conversation_stores

NOME_TAREFA_CHECKIN: Final = "enviar_checkins"
CRON_CHECKIN: Final = "*/5 * * * *"
JANELA_CHECKIN: Final = timedelta(hours=2)

_FLUXO_META: Final = "meta"
_META_SUGGESTION_STEP: Final = "minimo"
VALIDADE_META: Final = timedelta(hours=2)

_MAX_TAREFAS: Final = 3


@dataclass(frozen=True, slots=True)
class Convidado:
    id: UsuarioId
    fuso: str
    destino: str
    """Só em memória: nunca vai para log, evento nem ``repr``."""
    horario: time
    consentiu_em: datetime

    def __repr__(self) -> str:
        return f"Convidado(id={self.id}, fuso={self.fuso!r}, horario={self.horario!r})"


class ConvidadosPort(Protocol):
    async def listar_ativos(self) -> list[Convidado]:
        """Pessoas com status ativo, horário de check-in e consentimento."""
        ...

    async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
        """Se ainda está ativa (sem pausa nem crise) no meio da rodada."""
        ...


@dataclass(frozen=True, slots=True)
class EscopoCheckin:
    """O que é preciso por pessoa, sobre uma mesma transação."""

    registro: RegistroExecucao
    pendencias: PendenciasPort
    eventos: EventosPort
    unidade_trabalho: UnidadeTrabalhoPort
    bateria: "PerguntaBateriaPort | None" = None
    meta: "PerguntaMetaPort | None" = None
    streak_note: "StreakNotePort | None" = None


class StreakNotePort(Protocol):
    async def note(self, user_id: UsuarioId, day: date) -> str | None:
        """Aviso de coringa usado ontem ou de resgate disponível."""
        ...


class SqlStreakNote(StreakNotePort):
    def __init__(self, session: AsyncSession, texts: Textos) -> None:
        self._days = SqlActiveDays(session)
        self._texts = texts

    async def note(self, user_id: UsuarioId, day: date) -> str | None:
        active = (await self._days.days_by_user([user_id], date.min, day))[user_id]
        streak = await load_streak(self._days, user_id, active, day)
        if streak.rescuable:
            return _texto(self._texts, "jogo_unico.resgate_disponivel", dias=str(streak.rescuable))
        if streak.joker_held and day not in active:
            return _texto(self._texts, "jogo_unico.coringa")
        return None


class PerguntaBateriaPort(Protocol):
    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None: ...


class PerguntaMetaPort(Protocol):
    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None: ...


class AbrirEscopoCheckin(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[EscopoCheckin]: ...


@dataclass(frozen=True, slots=True)
class RelatorioCheckin:
    enviados: int = 0
    falhas: int = 0


def dia_do_checkin(agora: datetime, fuso: str, horario: time) -> date | None:
    """Dia cujo horário agendado está na janela de envio, ou ``None``.

    Compara instantes (com fuso) olhando hoje e ontem: horário 23:30 com
    agora 00:10 no dia seguinte devolve ontem.
    """
    zona = ZoneInfo(fuso)
    agora_local = agora.astimezone(zona)
    for dia in (agora_local.date(), agora_local.date() - timedelta(days=1)):
        agendado = datetime.combine(dia, horario, tzinfo=zona)
        diferenca = agora - agendado
        if timedelta(0) <= diferenca <= JANELA_CHECKIN:
            return dia
    return None


def montar_texto(textos: Textos, pendentes: Sequence[str]) -> str:
    """Monta o texto do check-in com até 3 pendências encurtadas."""
    lista = "; ".join(_curta(descricao) for descricao in pendentes[:_MAX_TAREFAS])
    restantes = len(pendentes) - _MAX_TAREFAS
    if not pendentes:
        return _texto(textos, "checkin.sem_tarefas")
    if restantes > 0:
        return _texto(
            textos,
            "checkin.com_tarefas_mais",
            tarefas=lista,
            quantidade=str(restantes),
        )
    return _texto(textos, "checkin.com_tarefas", tarefas=lista)


@dataclass(frozen=True, slots=True)
class EnvioCheckin:
    participantes: ConvidadosPort
    abrir_escopo: AbrirEscopoCheckin
    canal: CanalPort
    textos: Textos
    relogio: RelogioPort
    espacamento_segundos: float | None = None
    """Quando preenchido, intervalo entre envios; None lê de Settings."""

    def _espacamento_segundos(self) -> float:
        if self.espacamento_segundos is not None:
            return self.espacamento_segundos
        try:
            return float(Settings().ESPACAMENTO_ENVIOS_SEGUNDOS)
        except Exception:  # p. ex. testes de unidade sem banco configurado
            return 2.0

    async def executar(self) -> RelatorioCheckin:
        """A falha de uma pessoa não impede as demais; a próxima rodada tenta de novo."""
        agora = self.relogio.agora()
        enviados = falhas = 0
        espacamento = self._espacamento_segundos()
        for pessoa in await self.participantes.listar_ativos():
            try:
                if await self._enviar_para(pessoa, agora):
                    enviados += 1
                    await aguardar_espacamento(espacamento)
            except Exception as erro:  # isolamento por pessoa: a contagem vira erro do job
                falhas += 1
                structlog.get_logger().error(
                    "checkin", evento="checkin.falha", tipo=type(erro).__name__
                )
        return RelatorioCheckin(enviados, falhas)

    async def _enviar_para(self, pessoa: Convidado, agora: datetime) -> bool:
        dia = dia_do_checkin(agora, pessoa.fuso, pessoa.horario)
        if dia is None:
            return False
        zona = ZoneInfo(pessoa.fuso)
        agendado = datetime.combine(dia, pessoa.horario, tzinfo=zona)
        if pessoa.consentiu_em > agendado:
            return False
        if not await self.participantes.continua_ativo(pessoa.id):
            return False
        async with self.abrir_escopo() as escopo:
            # Lê antes de marcar: uma falha de leitura não pode gastar o check-in do dia.
            pendentes = await escopo.pendencias.para_depois(pessoa.id, dia, pessoa.fuso)
            texto = montar_texto(self.textos, pendentes)
            if escopo.streak_note is not None:
                aviso = await escopo.streak_note.note(pessoa.id, dia)
                if aviso is not None:
                    texto = f"{texto}\n{aviso}"
            chave = f"checkin:{pessoa.id}:{dia.isoformat()}"
            if not await escopo.registro.marcar(chave, agora):
                return False
            await escopo.unidade_trabalho.commit()
            envio = await self.canal.enviar_texto(pessoa.destino, texto)
            if isinstance(envio, Err):
                await escopo.registro.desmarcar(chave)
                await escopo.unidade_trabalho.commit()
                raise RuntimeError(envio.erro.codigo)
            await escopo.eventos.registrar(
                EventoDominio(
                    tipo=TipoEvento("checkin.enviado"),
                    usuario_id=pessoa.id,
                    ocorrido_em=agora,
                    dados={},
                )
            )
            await escopo.unidade_trabalho.commit()
            if escopo.bateria is not None:
                await self._perguntar_bateria(
                    escopo.bateria, escopo.unidade_trabalho, pessoa, agora
                )
            if escopo.meta is not None:
                await self._perguntar_meta(escopo.meta, escopo.unidade_trabalho, pessoa, agora)
            return True

    async def _perguntar_bateria(
        self,
        bateria: "PerguntaBateriaPort",
        unidade_trabalho: UnidadeTrabalhoPort,
        pessoa: Convidado,
        agora: datetime,
    ) -> None:
        """Opcional: o check-in já saiu, então a falha aqui não conta nem repete o envio."""
        try:
            await bateria.perguntar(pessoa.id, pessoa.destino, pessoa.fuso, agora)
            await unidade_trabalho.commit()
        except Exception as erro:
            await unidade_trabalho.rollback()
            structlog.get_logger().error(
                "checkin", evento="checkin.bateria_falha", tipo=type(erro).__name__
            )

    async def _perguntar_meta(
        self,
        meta: "PerguntaMetaPort",
        unidade_trabalho: UnidadeTrabalhoPort,
        pessoa: Convidado,
        agora: datetime,
    ) -> None:
        """Opcional: o check-in já saiu, então a falha aqui não conta nem repete o envio."""
        try:
            await meta.perguntar(pessoa.id, pessoa.destino, pessoa.fuso, agora)
            await unidade_trabalho.commit()
        except Exception as erro:
            await unidade_trabalho.rollback()
            structlog.get_logger().error(
                "checkin", evento="checkin.meta_falha", tipo=type(erro).__name__
            )


def registrar_checkin(app: App, envio: EnvioCheckin, cron: str = CRON_CHECKIN) -> None:
    """Registra o periódico; ``queueing_lock`` evita rodadas empilhadas."""

    async def enviar_checkins(timestamp: int) -> None:
        relatorio = await envio.executar()
        if relatorio.falhas:
            raise RuntimeError(f"enviar_checkins: {relatorio.falhas} falha(s)")

    # O decorator empilhado do procrastinate dispara um erro interno do mypy
    # 1.15.0 ao inferir os tipos de ``app.periodic``. Aplica-se como chamada
    # com ``cast`` para contornar: o registro da tarefa e do periódico ocorre
    # por efeito colateral (igual ao decorador original), sem mudar o
    # comportamento em tempo de execução.
    cast(
        "Callable[[Callable[[int], object]], Callable[[int], object]]",
        app.periodic(cron=cron),
    )(
        app.task(
            name=NOME_TAREFA_CHECKIN,
            queue="default",
            queueing_lock=NOME_TAREFA_CHECKIN,
            lock=NOME_TAREFA_CHECKIN,
        )(enviar_checkins)
    )


class ConvidadosSQL(ConvidadosPort):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def listar_ativos(self) -> list[Convidado]:
        async with AsyncSession(self._engine) as sessao:
            resultado = await sessao.execute(
                select(UsuarioModelo).where(
                    UsuarioModelo.status == "ativo",
                    UsuarioModelo.horario_checkin.is_not(None),
                    UsuarioModelo.consentiu_em.is_not(None),
                    UsuarioModelo.telefone.is_not(None),
                )
            )
            convidados: list[Convidado] = []
            for m in resultado.scalars():
                if m.horario_checkin is None or m.consentiu_em is None or m.telefone is None:
                    continue
                convidados.append(
                    Convidado(
                        id=UsuarioId(m.id),
                        fuso=m.fuso,
                        destino=m.telefone,
                        horario=m.horario_checkin,
                        consentiu_em=m.consentiu_em,
                    )
                )
            return convidados

    async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
        async with AsyncSession(self._engine) as sessao:
            resultado = await sessao.execute(
                select(UsuarioModelo.status).where(UsuarioModelo.id == usuario_id)
            )
            status = resultado.scalar_one_or_none()
            return status == "ativo"


class EscoposCheckinSQL:
    """Implementa ``AbrirEscopoCheckin``."""

    def __init__(
        self,
        engine: AsyncEngine,
        canal: CanalPort,
        textos: Textos,
        config: LeituraConfiguracaoPort,
    ) -> None:
        self._engine = engine
        self._canal = canal
        self._textos = textos
        self._config = config

    @asynccontextmanager
    async def __call__(self) -> AsyncIterator[EscopoCheckin]:
        async with AsyncSession(self._engine, expire_on_commit=False) as sessao:
            linking_on = self._config.get("ligar_whatsapp_ativo") == "true"
            estados, perguntas = conversation_stores(sessao, linking_on)
            # Jogo único: não há meta a perguntar.
            single_game = self._config.get("jogo_unico_ativo") == "true"
            yield EscopoCheckin(
                registro=RegistroExecucaoSQL(sessao),
                pendencias=PendenciasSQL(sessao),
                eventos=EventosSQL(sessao),
                unidade_trabalho=UnidadeTrabalho(sessao),
                bateria=PerguntaBateriaSQL(
                    sessao, self._canal, self._textos, self._config, perguntas
                ),
                streak_note=SqlStreakNote(sessao, self._textos) if single_game else None,
                meta=None
                if single_game
                else PerguntaMetaSQL(
                    RepositorioDiasSqlAlchemy(sessao),
                    self._canal,
                    self._textos,
                    estados,
                ),
            )


class PerguntaMetaSQL(PerguntaMetaPort):
    """Pergunta a meta do dia no check-in, depois da pergunta da bateria.

    O texto carrega a meta do dia local da pessoa. Quando a bateria já foi
    informada hoje, ``dia.meta`` traz a sugestão calibrada pela bateria
    (baixa, média ou cheia). Sem bateria informada, traz a meta atual da
    pessoa (ou o padrão, quando ainda não há meta para o dia).
    A resposta da pessoa é tratada pelo fluxo META existente a partir do
    estado salvo aqui.
    """

    def __init__(
        self,
        dias: RepositorioDias,
        canal: CanalPort,
        textos: Textos,
        repositorio_estado: RepositorioEstado,
    ) -> None:
        self._dias = dias
        self._canal = canal
        self._textos = textos
        self._repositorio_estado = repositorio_estado

    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None:
        hoje = date.fromisoformat(dia_local(agora, fuso))
        dia = await self._dias.por_dia(usuario_id, hoje)
        meta = dia.meta if dia is not None else META_PADRAO
        history = await self._dias.pontos_fechados(
            usuario_id, hoje - timedelta(days=DIAS_DE_HISTORICO), hoje - timedelta(days=1)
        )
        key = "sugestao_historico" if history else "sugestao_inicial"
        renderizado = self._textos.renderizar(
            ChaveTexto(f"checkin.meta.{key}"), {"meta": str(meta)}
        )
        if isinstance(renderizado, Err):
            raise RuntimeError(renderizado.erro.codigo)
        envio = await self._canal.enviar_texto(destino, renderizado.valor)
        if isinstance(envio, Err):
            raise RuntimeError(envio.erro.codigo)
        dados: DadosEstado = suggestion_data(meta, agora + VALIDADE_META)
        await self._repositorio_estado.salvar(
            usuario_id, _FLUXO_META, _META_SUGGESTION_STEP, dados, agora
        )
