"""Fechamento do dia e resumo noturno (no jogo único, o de ``daily_summary``).

Módulo próprio: a composição do worker registra com ``registrar_fechamento``.

O job roda a cada poucos minutos e, para cada pessoa ativa, fecha o dia cujo
corte (23h55 no fuso dela) já passou. A chave de idempotência é pessoa + dia
local: o fechamento é gravado uma vez, e o resumo é reservado no banco antes do
envio (no máximo um envio; se o canal recusar, a reserva é desfeita).

No jogo único o fechamento continua às 23h55, mas o resumo sai no horário da
pessoa, com reserva própria por dia (``usuarios.resumo_ultimo_dia``).
"""

from collections.abc import Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Final, Protocol
from zoneinfo import ZoneInfo

import structlog
from procrastinate import App

from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso, FecharDiaIn
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.resumo import DEFAULT_SUMMARY_TIME
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .daily_summary import SummaryData, build_summary

NOME_TAREFA_FECHAMENTO: Final = "fechar_dias"
CRON_FECHAMENTO: Final = "*/5 * * * *"
CORTE_PADRAO: Final = time(23, 55)
JANELA_ENVIO: Final = timedelta(hours=2)
"""Depois disso o dia ainda fecha, mas o resumo não sai (nada de mensagem de manhã)."""

FLAG_FECHAMENTO: Final = "fechamento_ativo"
CHAVE_INICIO_DESAFIO: Final = "desafio_inicio"
INICIO_DESAFIO_PADRAO: Final = date(2027, 1, 2)
DIAS_DO_DESAFIO: Final = 21
_MAX_TAREFAS: Final = 3
_MAX_DESCRICAO: Final = 40


@dataclass(frozen=True, slots=True)
class Participante:
    id: UsuarioId
    fuso: str
    destino: str
    """Só em memória: nunca vai para log, evento nem ``repr``."""
    criado_em: datetime
    resumo_horario: time | None = None

    def __repr__(self) -> str:
        return f"Participante(id={self.id}, fuso={self.fuso!r})"


class ParticipantesPort(Protocol):
    async def listar_ativos(self) -> list[Participante]:
        """Pessoas com cadastro concluído e sem pausa."""
        ...


class PendenciasPort(Protocol):
    async def para_depois(self, usuario_id: UsuarioId, ate: date, fuso: str) -> list[str]:
        """Descrições pendentes sem data ou com data local até ``ate``."""
        ...


class CalendarioDesafioPort(Protocol):
    async def dia_do_desafio(self, usuario_id: UsuarioId, dia: date) -> int | None:
        """De 1 a 21, ou ``None`` fora do desafio."""
        ...


class CalendarioDesafioFixo(CalendarioDesafioPort):
    """Turma única, com início por configuração, até o TD-04 entregar as turmas."""

    def __init__(self, config: LeituraConfiguracaoPort) -> None:
        self._config = config

    async def dia_do_desafio(self, usuario_id: UsuarioId, dia: date) -> int | None:
        valor = self._config.get(CHAVE_INICIO_DESAFIO)
        inicio = date.fromisoformat(valor) if valor else INICIO_DESAFIO_PADRAO
        numero = (dia - inicio).days + 1
        return numero if 1 <= numero <= DIAS_DO_DESAFIO else None


class SingleGameSummaryPort(Protocol):
    async def enabled(self, user_id: UsuarioId) -> bool: ...

    async def data(
        self, user_id: UsuarioId, day: date, now: datetime, pending: Sequence[str]
    ) -> SummaryData: ...

    async def reserve(self, user_id: UsuarioId, day: date) -> bool:
        """Reserva o envio do dia; ``False`` se já saiu ou a pessoa desligou."""
        ...

    async def release(self, user_id: UsuarioId, day: date) -> None: ...


@dataclass(frozen=True, slots=True)
class EscopoFechamento:
    """O que é preciso por pessoa, sobre uma mesma transação."""

    fechar: FecharDiaCasoDeUso
    dias: RepositorioDias
    pendencias: PendenciasPort
    eventos: EventosPort
    unidade_trabalho: UnidadeTrabalhoPort
    single_game: SingleGameSummaryPort | None = None


class AbrirEscopo(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[EscopoFechamento]: ...


@dataclass(frozen=True, slots=True)
class RelatorioFechamento:
    enviados: int = 0
    falhas: int = 0


def dia_a_fechar(agora: datetime, fuso: str, corte: time = CORTE_PADRAO) -> tuple[date, bool]:
    """Último dia local cujo corte passou, e se ainda está na janela de envio.

    Compara horas de relógio locais: hora repetida ou inexistente na virada de
    fuso no máximo repete a mesma chave (pessoa, dia), que é idempotente.
    """
    local = agora.astimezone(ZoneInfo(fuso)).replace(tzinfo=None)
    dia = local.date() if local.time() >= corte else local.date() - timedelta(days=1)
    return dia, local - datetime.combine(dia, corte) <= JANELA_ENVIO


def _curta(descricao: str) -> str:
    limpa = " ".join(descricao.split()).rstrip(".;,")
    if len(limpa) <= _MAX_DESCRICAO:
        return limpa
    return limpa[: _MAX_DESCRICAO - 1].rstrip() + "…"


def _texto(textos: Textos, chave: str, **variaveis: str) -> str:
    resultado = textos.renderizar(chave, variaveis)
    if isinstance(resultado, Err):
        raise RuntimeError(resultado.erro.codigo)
    return resultado.valor


def montar_resumo(
    textos: Textos,
    pendentes: Sequence[str],
    dia_desafio: int | None,
    pontos: int,
    meta: int,
    na_meta: bool,
) -> str:
    """Resumo de até 3 linhas: pontos, o que fica para amanhã, dia do desafio."""
    # Linha 1: pontos do dia
    if na_meta:
        primeira = _texto(
            textos, "pontuacao.resumo.pontos_na_meta", pontos=str(pontos), meta=str(meta)
        )
    else:
        primeira = _texto(
            textos, "pontuacao.resumo.pontos_abaixo_da_meta", pontos=str(pontos), meta=str(meta)
        )

    # Linha 2: o que fica para amanhã
    lista = "; ".join(_curta(descricao) for descricao in pendentes[:_MAX_TAREFAS])
    restantes = len(pendentes) - _MAX_TAREFAS
    if not pendentes:
        segunda = _texto(textos, "pontuacao.resumo.nada_pendente")
    elif restantes > 0:
        segunda = _texto(
            textos,
            "pontuacao.resumo.para_amanha_mais",
            tarefas=lista,
            quantidade=str(restantes),
        )
    else:
        segunda = _texto(textos, "pontuacao.resumo.para_amanha", tarefas=lista)

    # Linha 3: dia do desafio (só dentro do desafio)
    linhas = [primeira, segunda]
    if dia_desafio is not None:
        linhas.append(_texto(textos, "pontuacao.resumo.dia_desafio", dia=str(dia_desafio)))
    return "\n".join(linhas)


@dataclass(frozen=True, slots=True)
class FechamentoNoturno:
    participantes: ParticipantesPort
    abrir_escopo: AbrirEscopo
    calendario: CalendarioDesafioPort
    canal: CanalPort
    textos: Textos
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    corte: time = CORTE_PADRAO

    def _ativo(self) -> bool:
        valor = self.config.get(FLAG_FECHAMENTO)
        return valor is not None and valor.strip().lower() in {"1", "true", "sim"}

    async def executar(self) -> RelatorioFechamento:
        """A falha de uma pessoa não impede as demais; a próxima rodada tenta de novo."""
        if not self._ativo():
            return RelatorioFechamento()
        agora = self.relogio.agora()
        enviados = falhas = 0
        # Jogo único: outro resumo, sem meta nem calendário fixo, no horário da pessoa.
        single = self.config.get("jogo_unico_ativo") == "true"
        for pessoa in await self.participantes.listar_ativos():
            try:
                nascimento = date.fromisoformat(dia_local(pessoa.criado_em, pessoa.fuso))
                dia, na_janela = dia_a_fechar(agora, pessoa.fuso, self.corte)
                if nascimento <= dia:
                    enviados += await self._fechar_pessoa(
                        pessoa, dia, na_janela and not single, agora
                    )
                if single:
                    horario = pessoa.resumo_horario or DEFAULT_SUMMARY_TIME
                    dia, na_janela = dia_a_fechar(agora, pessoa.fuso, horario)
                    if na_janela and nascimento <= dia:
                        enviados += await self._send_daily_summary(pessoa, dia, agora)
            except Exception as erro:  # isolamento por pessoa: a contagem vira erro do job
                falhas += 1
                structlog.get_logger().error(
                    "fechamento", evento="fechamento.falha", tipo=type(erro).__name__
                )
        return RelatorioFechamento(enviados, falhas)

    async def _fechar_pessoa(
        self, pessoa: Participante, dia: date, enviar: bool, agora: datetime
    ) -> bool:
        async with self.abrir_escopo() as escopo:
            fechado = await escopo.fechar.executar(FecharDiaIn(pessoa.id, dia))
            await escopo.unidade_trabalho.commit()
            if not enviar or fechado.resumo_enviado_em is not None:
                return False
            texto = montar_resumo(
                self.textos,
                await self._pending(escopo, pessoa, dia),
                await self.calendario.dia_do_desafio(pessoa.id, dia),
                fechado.pontos,
                fechado.meta,
                fechado.na_meta,
            )
            if not await escopo.dias.reservar_resumo(pessoa.id, dia, agora):
                return False
            await escopo.unidade_trabalho.commit()
            envio = await self.canal.enviar_texto(pessoa.destino, texto)
            if isinstance(envio, Err):
                await escopo.dias.liberar_resumo(pessoa.id, dia)
                await escopo.unidade_trabalho.commit()
                raise RuntimeError(envio.erro.codigo)
            await self._record_sent(
                escopo,
                pessoa,
                agora,
                {"pontos": fechado.pontos, "meta": fechado.meta, "na_meta": fechado.na_meta},
            )
            return True

    async def _send_daily_summary(self, pessoa: Participante, dia: date, agora: datetime) -> bool:
        async with self.abrir_escopo() as escopo:
            summary = escopo.single_game
            if summary is None or not await summary.enabled(pessoa.id):
                return False
            pending = await self._pending(escopo, pessoa, dia)
            data = await summary.data(pessoa.id, dia, agora, pending)
            texto = build_summary(self.textos, data)
            if texto is None or not await summary.reserve(pessoa.id, dia):
                return False
            await escopo.unidade_trabalho.commit()
            envio = await self.canal.enviar_texto(pessoa.destino, texto)
            if isinstance(envio, Err):
                await summary.release(pessoa.id, dia)
                await escopo.unidade_trabalho.commit()
                raise RuntimeError(envio.erro.codigo)
            await self._record_sent(escopo, pessoa, agora, {"pontos": data.points})
            return True

    async def _record_sent(
        self,
        escopo: EscopoFechamento,
        pessoa: Participante,
        agora: datetime,
        dados: Mapping[str, int | bool],
    ) -> None:
        await escopo.eventos.registrar(
            EventoDominio(
                tipo=TipoEvento("resumo.enviado"),
                usuario_id=pessoa.id,
                ocorrido_em=agora,
                dados=dados,
            )
        )
        await escopo.unidade_trabalho.commit()

    async def _pending(
        self, escopo: EscopoFechamento, pessoa: Participante, dia: date
    ) -> list[str]:
        return await escopo.pendencias.para_depois(pessoa.id, dia + timedelta(1), pessoa.fuso)


def registrar_fechamento(
    app: App, fechamento: FechamentoNoturno, cron: str = CRON_FECHAMENTO
) -> None:
    """Registra o periódico; ``queueing_lock`` evita rodadas empilhadas."""

    @app.periodic(cron=cron)
    @app.task(
        name=NOME_TAREFA_FECHAMENTO,
        queue="default",
        queueing_lock=NOME_TAREFA_FECHAMENTO,
        lock=NOME_TAREFA_FECHAMENTO,
    )
    async def fechar_dias(timestamp: int) -> None:
        relatorio = await fechamento.executar()
        if relatorio.falhas:
            raise RuntimeError(f"fechar_dias: {relatorio.falhas} falha(s)")
