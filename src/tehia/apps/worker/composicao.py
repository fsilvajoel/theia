"""Composição do worker: monta o motor de conversa com os adaptadores reais.

Cada job abre uma ``AsyncSession`` própria; todos os adaptadores SQL do job
usam essa sessão e o commit é da unidade de trabalho (fase 1). Os
adaptadores sem estado de banco (canal, fila, IA, transcrição, relógio,
configuração e textos) são criados uma vez por processo.
"""

import asyncio
from collections.abc import Awaitable, Callable, Coroutine, Mapping, Sequence
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import partial

from procrastinate import App
from pydantic import SecretStr
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.channel_erasures import SqlPendingErasures
from tehia.adaptadores.banco.daily_goal import SqlDailyGoal
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.queue_health import QueueHealthSQL
from tehia.adaptadores.banco.resumo import SqlSummaryPreference
from tehia.adaptadores.banco.sessao import criar_engine, criar_engine_sincrono
from tehia.adaptadores.configuracao.adaptador import ConfiguracaoTabela
from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.configuracao.muse import muse_config
from tehia.adaptadores.configuracao.parametros import ConfiguracaoComBanco, ler_ritmo
from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.adaptadores.configuracao.web import web_config
from tehia.adaptadores.email.smtp import SmtpEmail
from tehia.adaptadores.evolution.audio import BaixadorAudioEvolution
from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.evolution.copies import EvolutionMessageCopies
from tehia.adaptadores.groq.cliente import GroqCliente
from tehia.adaptadores.groq.transcricao import GroqTranscricao
from tehia.adaptadores.monitor.healthchecks import HealthchecksWatchdog
from tehia.adaptadores.openrouter.balance import OpenRouterKeyBalance
from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.ia import OpenRouterIA
from tehia.adaptadores.openrouter.montagem import criar_ia_openrouter
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.adaptadores.relogio.sistema import RelogioSistema
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import ExtratorTarefas, FluxoCaptura
from tehia.modulos.captura.tarefa.casos_de_uso.actions import TaskActions
from tehia.modulos.captura.tarefa.infra.repositorio import RepositorioTarefasSQL
from tehia.modulos.captura.tarefa.infra.undo import UndoJournalSQL
from tehia.modulos.captura.tarefa.providers.repositorio import (
    AlteracaoPeso,
    RepositorioTarefas,
)
from tehia.modulos.cards.fluxos.card import FluxoCard
from tehia.modulos.cards.infra.repositorio import SqlCardRepository
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.modulos.comandos.fluxos.ajuda import FluxoAjuda, help_messages
from tehia.modulos.comandos.fluxos.apagar import ApagarDadosUsuario, FluxoApagar
from tehia.modulos.comandos.fluxos.concluir import DoneFlow
from tehia.modulos.comandos.fluxos.daily_goal import DailyGoalFlow
from tehia.modulos.comandos.fluxos.desfazer import UndoFlow
from tehia.modulos.comandos.fluxos.ligar_whatsapp import FluxoLigarWhatsapp
from tehia.modulos.comandos.fluxos.pausar import FluxoPausar
from tehia.modulos.comandos.fluxos.progresso import GoalAsProgressFlow, ProgressFlow
from tehia.modulos.comandos.fluxos.remover import RemoveFlow
from tehia.modulos.comandos.fluxos.resumo import summary_flows
from tehia.modulos.comandos.fluxos.voltar import FluxoVoltar
from tehia.modulos.conversa.app.etapa_ack import EtapaAck
from tehia.modulos.conversa.app.etapa_comando import (
    COMANDOS_PADRAO,
    EtapaComando,
    normalizar_comando,
)
from tehia.modulos.conversa.app.etapa_ia import EtapaIA
from tehia.modulos.conversa.app.etapa_interpretador import EtapaInterpretador
from tehia.modulos.conversa.app.etapa_opcao import ClosedReminder, EtapaOpcao
from tehia.modulos.conversa.app.etapa_papo import EtapaPapo
from tehia.modulos.conversa.app.etapa_proativo import EtapaProativo
from tehia.modulos.conversa.app.etapa_regra import EtapaRegra
from tehia.modulos.conversa.app.etapas import EtapaCadastro, EtapaFluxoAtivo, EtapaPadrao
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.infra.registro_execucao import RegistroExecucaoSQL
from tehia.modulos.conversa.app.processar_entrada import (
    Origem,
    ProcessarEntrada,
    UnidadeTrabalhoPort,
)
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.app.summary_question import SummaryQuestion
from tehia.modulos.conversa.estado.infra.repositorio import RepositorioEstadoSQL
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.crise.deteccao.dominio.detector import DetectorCrise
from tehia.modulos.cutucada.fluxos.cutucada import FluxoCutucada, RenderText
from tehia.modulos.desafios.fluxos.challenge_flow import ChallengeAccess, FluxoDesafio
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.fluxos.guild import FluxoGuilda
from tehia.modulos.guildas.infra.repository import SqlGuildRepository
from tehia.modulos.guildas.providers.repository import GuildRepository
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.modulos.muse.infra.repository import SqlMuseRepository
from tehia.modulos.muse.providers.repository import MuseRepository
from tehia.modulos.perguntas.pergunta.infra.repositorio import RepositorioPerguntasSQL
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.fluxos.bateria import FluxoBateria, FluxoConsentimentoBateria
from tehia.modulos.pontuacao.fluxos.revogar_bateria import FluxoRevogarBateria
from tehia.modulos.pontuacao.infra.repositorio import RepositorioDiasSqlAlchemy
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.modulos.usuarios.fluxos.onboarding import (
    ConcluirOnboarding,
    FluxoOnboarding,
    RecordConsent,
)
from tehia.modulos.usuarios.usuario.infra.casos_de_uso import (
    ConcluirOnboarding as ConcluirOnboardingSQL,
)
from tehia.modulos.usuarios.usuario.infra.casos_de_uso import (
    RecordConsent as RecordConsentSQL,
)
from tehia.modulos.usuarios.usuario.infra.pausa import PausaSQL
from tehia.settings import Settings
from tehia.shared.conversa.acoes import Acao, ChaveTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.open_reminders import REMINDER_FLOW
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort, MensagemRecebida, RespostaOpcao
from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise
from tehia.shared.portas.daily_goal import DailyGoalPort
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.ia import CODIGO_IA_INDISPONIVEL, ErroIA, IAPort
from tehia.shared.portas.identidade import IdentidadePort
from tehia.shared.portas.invites import InvitesPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import ConclusaoPorLembretePort, LembretesTarefasPort
from tehia.shared.portas.mensagens import TIPO_VOTO, MensagensRecebidasPort
from tehia.shared.portas.pausa import PausaPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.resumo import SummaryPreferencePort
from tehia.shared.portas.task_actions import TaskActionsPort
from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.portas.turmas import ReservarVaga
from tehia.shared.portas.whatsapp_link import PhoneSideLinking
from tehia.shared.resultado import Err, Ok, Resultado
from tehia.shared.timings import measure_stage

from .bateria import montar_bateria, registrar_apagamento_bateria
from .cards import DayCards, InviteShareLink, register_cards
from .cards_sql import CardScopesSQL, EnrolledSQL
from .challenges import challenge_access
from .channel_copies import ChannelCopyCleanup, parse_retention_days, register_channel_copies
from .charges import build_charging, register_charge_check
from .checkin import ConvidadosSQL, EnvioCheckin, EscoposCheckinSQL, registrar_checkin
from .concluir import (
    build_action_flows,
    build_done_flow,
    build_list_flow,
    close_reminder_questions,
    pending_reader,
    reminded_tasks,
)
from .consented_audio import ConsentedAudioDownloader, consent_lookup
from .exclusao import montar_apagar_dados
from .fechamento import CalendarioDesafioFixo, FechamentoNoturno, registrar_fechamento
from .fechamento_sql import EscoposSQL, ParticipantesSQL
from .guilds import GuildMessages, register_guild_messages
from .guilds_sql import GuildMembersSQL, GuildScopesSQL
from .interpreter import CallLog, Interpreter
from .invites import montar_invites
from .meta import montar_fluxo_meta
from .monitor import OperationalSignals, register_monitor
from .muse import register_link_confirmation
from .muse_commands import build_muse_flows
from .orphan_messages import OrphanSweep, SqlOrphanStore, register_orphan_sweep
from .peso import montar_fluxo_peso
from .pontos import montar_reminder_completion
from .processador import ConsumidorMensagens, EntregaMotor, ProcessadorEco, ProcessadorMensagem
from .queue_cleanup import register_queue_cleanup
from .salas_avisos import register_room_notices
from .snapshot import build_conversation_reads
from .tarefas import (
    BaixadorAudio,
    EfeitosLembrados,
    ProcessadorEntrada,
    ProcessadorIdempotente,
    limpar_estados_expirados,
    registrar_limpeza_periodica,
    registrar_tarefa_proativa,
    registrar_tarefas,
)
from .transcription_events import recording_transcription
from .turmas import (
    TURMA_ATUAL,
    PromotionScopesSQL,
    QueuePromotion,
    montar_reservar_vaga,
    register_queue_promotion,
)
from .web_notices import NoticeSweep, SqlWebNoticeStore, register_web_notices
from .whatsapp_link import build_whatsapp_linking


@dataclass(frozen=True, slots=True)
class Portas:
    """Tudo o que o motor precisa de fora; os adaptadores reais entram aqui."""

    identidade: IdentidadePort
    transcricao: TranscricaoPort
    repositorio_estado: RepositorioEstado
    eventos: EventosPort
    pausa: PausaPort
    perguntas: PerguntasPort
    canal: CanalPort
    fila: FilaPort
    registro: RegistroExecucao
    unidade_trabalho: UnidadeTrabalhoPort
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    textos: Textos
    extrator: ExtratorTarefas
    tarefas: RepositorioTarefas
    alteracao_peso: AlteracaoPeso
    lembretes: LembretesTarefasPort
    ia: IAPort
    concluir_onboarding: ConcluirOnboarding
    record_consent: RecordConsent
    apagar_dados: ApagarDadosUsuario
    reservar_vaga: ReservarVaga
    reminder_completion: ConclusaoPorLembretePort
    invites: InvitesPort
    bateria: BateriaCasoDeUso
    cards: CardRepository
    guilds: GuildRepository
    dias: RepositorioDias
    muse: MuseRepository | None = None
    muse_secret: str | None = field(default=None, repr=False)
    challenges: ChallengeAccess | None = None
    linking: PhoneSideLinking | None = None
    active_days: ActiveDaysPort | None = None
    summary: SummaryPreferencePort | None = None
    daily_goals: DailyGoalPort | None = None
    task_actions: TaskActionsPort | None = None
    """Núcleo de ações; sem ele não há salvar direto nem "desfaz"."""
    ai_calls: CallLog | None = None
    closed_reminder: ClosedReminder | None = None
    """Sem ela, um número a um lembrete resolvido em outro lugar segue o caminho normal."""


class _DetectorCriseAdaptado:
    """Converte o sinal do detector do domínio de crise no sinal da porta."""

    def __init__(self, detector: DetectorCrise) -> None:
        self._detector = detector

    def detectar(self, texto: str) -> SinalCrise | None:
        sinal = self._detector.detectar(texto)
        if sinal is None:
            return None
        return SinalCrise(termo_id=sinal.termo_id, versao_lista=sinal.versao_lista)


def detector_padrao() -> DetectorCrisePort:
    """Detector de crise por palavras-chave (sem IA)."""
    return _DetectorCriseAdaptado(DetectorCrise.padrao())


def _render_with(textos: Textos) -> RenderText:
    def render(chave: ChaveTexto, variaveis: Mapping[str, str]) -> str:
        resultado = textos.renderizar(chave, variaveis)
        if isinstance(resultado, Err):
            raise RuntimeError(resultado.erro.codigo)
        return resultado.valor

    return render


def _daily_goals(portas: Portas) -> DailyGoalPort | None:
    """A porta só vale com ``META_DIARIA_ATIVA`` (e o jogo único)."""
    return portas.daily_goals if portas.config.get("meta_diaria_ativa") == "true" else None


def _goal_flow(portas: Portas, *, single_game: bool) -> FluxoPorPassos:
    if not single_game:
        return montar_fluxo_meta(portas.dias)
    goals = _daily_goals(portas)
    if goals is None:
        return GoalAsProgressFlow(portas.active_days)
    return DailyGoalFlow(portas.active_days, goals)


def registro_de_fluxos(portas: Portas) -> RegistroFluxos:
    """Fluxos de produção. O fluxo de referência (``nota_rapida``) fica de fora."""
    guild_flow = FluxoGuilda(
        GuildService(portas.guilds), portas.config, _render_with(portas.textos)
    )
    reminder_flow = FluxoLembrete(portas.lembretes, portas.config, portas.reminder_completion)
    single_game = portas.config.get("jogo_unico_ativo") == "true"
    capture_flow = FluxoCaptura(
        portas.extrator,
        portas.tarefas,
        actions=portas.task_actions,
        help_actions=lambda: help_messages(portas.config),
    )
    return RegistroFluxos(
        [
            FluxoOnboarding(
                portas.concluir_onboarding,
                portas.reservar_vaga,
                portas.record_consent,
                portas.invites.record_entry,
                guild_flow.join_after_signup,
                portas.config.get("web_url_base"),
                offer_account_link=portas.linking is not None
                and portas.config.get("ligar_whatsapp_ativo") == "true",
                **(
                    {
                        "ask_summary": SummaryQuestion(
                            portas.summary, portas.config, portas.linking
                        ).claim
                    }
                    if portas.summary
                    else {}
                ),
            ),
            FluxoPausar(),
            FluxoVoltar(),
            FluxoApagar(portas.apagar_dados),
            FluxoAjuda(portas.config),
            montar_fluxo_peso(portas.tarefas, portas.alteracao_peso),
            build_done_flow(
                portas.tarefas,
                portas.lembretes,
                portas.reminder_completion,
                portas.perguntas,
                reminder_flow,
            ),
            build_list_flow(portas.tarefas),
            capture_flow,
            *(
                build_action_flows(
                    portas.tarefas,
                    portas.task_actions,
                    portas.perguntas,
                    capture_flow,
                )
                if portas.task_actions
                else ()
            ),
            reminder_flow,
            FluxoCutucada(portas.invites, portas.config, _render_with(portas.textos)),
            FluxoCard(
                portas.cards,
                InviteShareLink(portas.invites, portas.config, _render_with(portas.textos)),
            ),
            guild_flow,
            FluxoConsentimentoBateria(portas.bateria),
            FluxoBateria(portas.bateria, portas.config),
            FluxoRevogarBateria(portas.bateria),
            _goal_flow(portas, single_game=single_game),
            ProgressFlow(portas.active_days, _daily_goals(portas)),
            *(summary_flows(portas.summary) if portas.summary else ()),
            *(
                build_muse_flows(portas.muse, portas.muse_secret, single_game=single_game)
                if portas.muse
                else ()
            ),
            *(
                (FluxoDesafio(portas.challenges, portas.config, _render_with(portas.textos)),)
                if portas.challenges
                else ()
            ),
            *((FluxoLigarWhatsapp(portas.linking),) if portas.linking else ()),
        ],
        comandos=COMANDOS_PADRAO,
    )


def _interpreter_stage(portas: Portas, flows: RegistroFluxos) -> EtapaInterpretador | None:
    """Só com o núcleo de ações; a flag e a lista de números são lidas a cada mensagem."""
    done, remove = flows.obter("concluir"), flows.obter("remover")
    undo, listing, helping = flows.obter("desfazer"), flows.obter("listar"), flows.obter("ajuda")
    capture = flows.obter("captura")
    if (
        portas.task_actions is None
        or portas.ai_calls is None
        or not isinstance(done, DoneFlow)
        or not isinstance(remove, RemoveFlow)
        or not isinstance(undo, UndoFlow)
        or listing is None
        or helping is None
        or not isinstance(capture, FluxoCaptura)
    ):
        return None
    interpreter = Interpreter(
        tasks=portas.tarefas,
        reminders=portas.lembretes,
        actions=portas.task_actions,
        events=portas.eventos,
        calls=portas.ai_calls,
        config=portas.config,
        close_questions=close_reminder_questions(portas.perguntas),
        done_flow=done,
        remove_flow=remove,
        undo_flow=undo,
        list_flow=listing,
        help_flow=helping,
        capture_flow=capture,
    )
    return EtapaInterpretador(portas.config, portas.ia, interpreter)


def montar_roteador(
    portas: Portas,
    detector: DetectorCrisePort | None = None,
    fluxos: RegistroFluxos | None = None,
) -> Roteador:
    """Monta o roteador com o registro de fluxos e as etapas na ordem final.

    Ordem: crise, proativo, opção, ack, comando, interpretador (``conversa_ia_ativa``),
    papo, fluxo ativo, cadastro, regra, ia (``roteamento_ia_ativo``) e padrão
    (``captura``). Sem ``fluxos``, usa ``registro_de_fluxos`` (o de produção).
    """
    if fluxos is None:
        fluxos = registro_de_fluxos(portas)
    interpreter = _interpreter_stage(portas, fluxos)
    return Roteador(
        fluxos,
        portas.config,
        etapas=[
            EtapaCrise(detector or detector_padrao()),
            EtapaProativo(fluxos),
            EtapaOpcao(
                fluxos,
                portas.perguntas,
                reminded_tasks(portas.tarefas),
                portas.closed_reminder,
            ),
            EtapaAck(portas.perguntas),
            EtapaComando(fluxos, portas.config),
            *((interpreter,) if interpreter else ()),
            EtapaPapo(fluxos, portas.config, pending_reader(portas.tarefas)),
            EtapaFluxoAtivo(fluxos),
            EtapaCadastro(fluxos, portas.config),
            EtapaRegra(fluxos),
            EtapaIA(fluxos, portas.config, portas.ia),
            EtapaPadrao(fluxos, portas.config),
        ],
    )


def montar_processador(
    portas: Portas,
    detector: DetectorCrisePort | None = None,
    efeitos: EfeitosLembrados | None = None,
    fluxos: RegistroFluxos | None = None,
) -> ProcessadorIdempotente:
    """Monta ``ProcessarEntrada`` sobre o roteador de ``montar_roteador``.

    ``efeitos`` permite manter a fase 2 pendente entre jobs (uma sessão por job).
    """
    roteador = montar_roteador(portas, detector, fluxos)
    etapa_crise = roteador.etapas[0]
    if efeitos is None:
        efeitos = EfeitosLembrados(
            portas.canal, portas.fila, portas.textos, portas.registro, portas.config
        )
    motor = ProcessarEntrada(
        identidade=portas.identidade,
        transcricao=portas.transcricao,
        repositorio_estado=portas.repositorio_estado,
        roteador=roteador,
        etapa_crise=etapa_crise,
        transacional=ExecutorTransacional(
            portas.repositorio_estado,
            portas.eventos,
            portas.pausa,
            portas.perguntas,
            portas.textos,
        ),
        efeitos=efeitos,
        unidade_trabalho=portas.unidade_trabalho,
        relogio=portas.relogio,
        config=portas.config,
        follow_up=(
            SummaryQuestion(portas.summary, portas.config, portas.linking).after_reply
            if portas.summary
            else None
        ),
    )
    return ProcessadorIdempotente(
        motor, efeitos, portas.registro, portas.relogio, portas.unidade_trabalho
    )


# --- adaptadores de reserva (chave ausente) ------------------------------------


class IAIndisponivel:
    """IA sem chave configurada: tudo vira ``Err`` e o motor segue o caminho padrão."""

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        return Err(ErroIA(codigo=CODIGO_IA_INDISPONIVEL, mensagem="IA não configurada."))

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Err(ErroIA(codigo=CODIGO_IA_INDISPONIVEL, mensagem="IA não configurada."))


class TranscricaoIndisponivel:
    """Transcrição sem chave: o motor responde "não consegui ouvir"."""

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Err(ErroTranscricao(codigo="transcricao.indisponivel", mensagem="Sem transcrição."))


class _IAPorLista:
    """Ajusta a assinatura da OpenRouter (``list``) à porta (``Sequence``)."""

    def __init__(self, ia: OpenRouterIA) -> None:
        self._ia = ia

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        with measure_stage("ai"):
            return self._ia.completar(prompt, schema)

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        with measure_stage("ai"):
            return self._ia.classificar_intencao(texto, list(intencoes))


# --- extração de tarefas fora do loop ------------------------------------------

_EVENTOS_DA_EXTRACAO: ContextVar[list[EventoDominio] | None] = ContextVar(
    "eventos_da_extracao", default=None
)


class EventosEmBuffer:
    """Eventos da extração guardados na memória da chamada, gravados depois no job."""

    async def registrar(self, evento: EventoDominio) -> None:
        buffer = _EVENTOS_DA_EXTRACAO.get()
        if buffer is None:
            raise RuntimeError("eventos.sem_buffer")
        buffer.append(evento)


def _rodar[T](corotina: Coroutine[object, object, T]) -> T:
    return asyncio.run(corotina)


@dataclass(frozen=True, slots=True)
class ExtratorEmThread:
    """Roda ``ExtrairTarefas`` (IA síncrona) numa thread, sem bloquear o loop do worker.

    O caso de uso é compartilhado (o limite diário fica na memória dele) e
    registra eventos num buffer da chamada; os eventos vão para ``eventos``
    (a sessão do job) quando a thread termina.
    """

    base: ExtrairTarefas
    eventos: EventosPort

    async def executar(
        self,
        usuario_id: UsuarioId,
        texto: str,
        agora: datetime | None = None,
        pendentes: Sequence[TarefaExtraida] = (),
    ) -> Resultado[list[TarefaExtraida], Erro]:
        buffer: list[EventoDominio] = []
        token = _EVENTOS_DA_EXTRACAO.set(buffer)
        try:
            resultado = await asyncio.to_thread(
                _rodar, self.base.executar(usuario_id, texto, agora, pendentes)
            )
        finally:
            _EVENTOS_DA_EXTRACAO.reset(token)
        for evento in buffer:
            await self.eventos.registrar(evento)
        return resultado


# --- motor por sessão ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Compartilhadas:
    """Adaptadores sem sessão de banco, criados uma vez por processo."""

    canal: CanalPort
    fila: FilaPort
    transcricao: TranscricaoPort
    ia: IAPort
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    textos: Textos
    extrator: ExtrairTarefas
    muse_secret: str | None = field(default=None, repr=False)
    link_secret: str | None = field(default=None, repr=False)
    """``WEB_SEGREDO``; só com ``LIGAR_WHATSAPP_ATIVO``."""
    erase_channel_copies: bool = False
    refresh_config: Callable[[], Awaitable[None]] | None = None
    """Relê fora do laço o que venceu no cache da configuração."""


def portas_da_sessao(
    sessao: AsyncSession, compartilhadas: Compartilhadas, *, preload: bool = True
) -> Portas:
    """Portas de um job: adaptadores SQL sobre a mesma sessão, commit da unidade de trabalho."""
    eventos = EventosSQL(sessao)
    tarefas = RepositorioTarefasSQL(sessao)
    reads = build_conversation_reads(
        sessao, compartilhadas.link_secret is not None, preload=preload
    )
    perguntas = reads.questions
    return Portas(
        identidade=reads.identity,
        transcricao=compartilhadas.transcricao,
        repositorio_estado=reads.states,
        eventos=eventos,
        pausa=PausaSQL(sessao),
        perguntas=perguntas,
        canal=compartilhadas.canal,
        fila=compartilhadas.fila,
        registro=RegistroExecucaoSQL(sessao),
        unidade_trabalho=reads.unit_of_work,
        relogio=compartilhadas.relogio,
        config=compartilhadas.config,
        textos=compartilhadas.textos,
        extrator=ExtratorEmThread(compartilhadas.extrator, eventos),
        tarefas=tarefas,
        alteracao_peso=tarefas,
        lembretes=tarefas,
        ia=compartilhadas.ia,
        concluir_onboarding=ConcluirOnboardingSQL(sessao),
        record_consent=RecordConsentSQL(sessao),
        apagar_dados=partial(
            montar_apagar_dados(sessao, erase_channel_copies=compartilhadas.erase_channel_copies),
            require_account=True,
        ),
        reservar_vaga=montar_reservar_vaga(sessao, compartilhadas.relogio),
        reminder_completion=montar_reminder_completion(
            sessao,
            compartilhadas.relogio,
            single_game=compartilhadas.config.get("jogo_unico_ativo") == "true",
            daily_goal=compartilhadas.config.get("meta_diaria_ativa") == "true",
        ),
        active_days=SqlActiveDays(sessao),
        summary=SqlSummaryPreference(sessao),
        daily_goals=SqlDailyGoal(sessao),
        task_actions=TaskActions(tarefas, UndoJournalSQL(sessao)),
        ai_calls=CallLog(sessao),
        closed_reminder=partial(RepositorioPerguntasSQL(sessao).has_closed, flow=REMINDER_FLOW),
        invites=montar_invites(sessao),
        bateria=montar_bateria(sessao),
        cards=SqlCardRepository(sessao),
        guilds=SqlGuildRepository(sessao),
        dias=RepositorioDiasSqlAlchemy(sessao),
        muse=SqlMuseRepository(sessao),
        muse_secret=compartilhadas.muse_secret,
        challenges=challenge_access(sessao),
        linking=(
            build_whatsapp_linking(sessao, compartilhadas.link_secret)
            if compartilhadas.link_secret is not None
            else None
        ),
    )


async def resolver_voto(
    portas: Portas, mensagem: MensagemRecebida
) -> tuple[RespostaOpcao, Origem] | None:
    """Voto de enquete (número da opção) vira resposta à pergunta aberta mais recente.

    Sem pergunta aberta, o voto é descartado (não vira texto livre).
    """
    agora = portas.relogio.agora()
    usuario = await portas.identidade.identificar(mensagem.canal, mensagem.remetente, agora)
    abertas = await portas.perguntas.abertas(usuario.id, agora)
    if not abertas:
        return None
    voted = normalizar_comando(mensagem.texto)
    pergunta = next((q for q in abertas if voted in map(normalizar_comando, q.opcoes)), abertas[0])
    resposta = RespostaOpcao(opcao_id=str(pergunta.pergunta_id), texto=mensagem.texto)
    return resposta, Origem(canal=mensagem.canal, remetente=mensagem.remetente)


@dataclass
class MotorPorSessao:
    """``ProcessadorEntrada`` de produção: uma sessão do banco por entrada.

    A fase 2 pendente (``EfeitosLembrados.pendentes``) é compartilhada entre os
    jobs, para o retry refazer só os efeitos.
    """

    sessoes: async_sessionmaker[AsyncSession]
    compartilhadas: Compartilhadas
    detector: DetectorCrisePort = field(default_factory=detector_padrao)
    pendentes: dict[str, tuple[list[Acao], Contexto]] = field(default_factory=dict)

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        shared = self.compartilhadas
        if shared.refresh_config is not None:
            with measure_stage("preparation"):
                await shared.refresh_config()
        # A transcrição leva segundos: no áudio, o estado é lido depois dela.
        slow = isinstance(entrada, MensagemRecebida) and entrada.tipo == "audio"
        async with (
            recording_transcription(self.sessoes, shared.transcricao, shared.relogio) as recorder,
            self.sessoes() as sessao,
        ):
            portas = portas_da_sessao(
                sessao, replace(shared, transcricao=recorder), preload=not slow
            )
            if isinstance(entrada, MensagemRecebida) and entrada.tipo == TIPO_VOTO:
                with measure_stage("preparation"):
                    voto = await resolver_voto(portas, entrada)
                if voto is None:
                    await sessao.rollback()
                    return Ok(None)
                entrada, origem = voto
            efeitos = EfeitosLembrados(
                portas.canal,
                portas.fila,
                portas.textos,
                portas.registro,
                portas.config,
                self.pendentes,
            )
            processador = montar_processador(portas, self.detector, efeitos)
            return await processador.executar(entrada, audio=audio, origem=origem)


# --- worker ---------------------------------------------------------------------


def criar_compartilhadas(settings: Settings, relogio: RelogioPort | None = None) -> Compartilhadas:
    """Adaptadores reais; sem chave da OpenRouter ou da Groq, usa a reserva indisponível."""
    relogio_real = relogio if relogio is not None else RelogioSistema()
    # Parâmetros que o administrador troca sem deploy (cache de 45 s).
    tabela = ConfiguracaoTabela(settings, ArmazenamentoSql(criar_engine_sincrono(settings)))
    config = ConfiguracaoComBanco(ConfiguracaoSettings(settings), tabela)
    ia: IAPort = (
        _IAPorLista(criar_ia_openrouter(settings, OpenRouterCliente(settings.OPENROUTER_API_KEY)))
        if settings.OPENROUTER_API_KEY is not None
        else IAIndisponivel()
    )
    transcricao: TranscricaoPort = (
        GroqTranscricao(GroqCliente(settings.GROQ_API_KEY))
        if settings.GROQ_API_KEY is not None
        else TranscricaoIndisponivel()
    )
    muse = muse_config(settings)
    web = web_config(settings)
    return Compartilhadas(
        link_secret=web.secret if web is not None and settings.LIGAR_WHATSAPP_ATIVO else None,
        muse_secret=muse.secret if muse is not None else None,
        erase_channel_copies=settings.EVOLUTION_LIMPEZA_ATIVA,
        # "Digitando..." curto antes de cada envio, contra banimento no canal não oficial.
        canal=EvolutionCliente(settings, atraso=lambda: ler_ritmo(tabela, settings.typing_delay)),
        fila=FilaProcrastinate(settings),
        transcricao=transcricao,
        ia=ia,
        relogio=relogio_real,
        config=config,
        refresh_config=tabela.atualizar_vencidas,
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(ia, config, EventosEmBuffer(), relogio_real),
    )


def criar_worker(
    settings: Settings,
    *,
    sessoes: async_sessionmaker[AsyncSession] | None = None,
    compartilhadas: Compartilhadas | None = None,
    mensagens: MensagensRecebidasPort | None = None,
    baixador: BaixadorAudio | None = None,
    consumidor: ProcessadorMensagem | None = None,
) -> App:
    """Cria o app do worker com o motor de conversa ligado.

    Tarefas: a do webhook (``mensagem_id`` de ``mensagens_pendentes``), a
    ``processar_mensagem`` com a entrada serializada, a ``disparar_evento_proativo``
    (usada por ``Agendar``), a limpeza horária do estado expirado, o check-in
    da manhã (``enviar_checkins``) o fechamento do dia (``fechar_dias``, inerte
    com a flag ``fechamento_ativo`` desligada), o card do dia 7 (``enviar_cards``,
    inerte com ``cards_ativos`` desligada) e os avisos e rankings de guilda
    (``enviar_guildas``, inerte com ``guildas_ativas`` desligada) e a promoção da fila da turma
    (``promover_fila_turma``). A cada minuto, a mensagem gravada sem job volta à fila
    (``requeue_orphan_messages``). De hora em hora, os jobs
    terminados antigos saem da fila (``clean_old_jobs``). Com ``SALAS_ATIVAS``, o aviso
    de sessão a cada minuto. Com as credenciais do Mercado Pago, a conferência das cobranças a
    cada 15 minutos. Com as URLs do vigia externo, os sinais por minuto.
    Com ``ECO_ATIVO``, o eco de teste controlado continua, depois da crise.
    """
    if sessoes is None:
        sessoes = async_sessionmaker(
            criar_engine(settings), class_=AsyncSession, expire_on_commit=False
        )
    engine = sessoes.kw.get("bind")
    if not isinstance(engine, AsyncEngine):
        raise TypeError("sessoes precisa estar ligado a um AsyncEngine")
    partes = compartilhadas if compartilhadas is not None else criar_compartilhadas(settings)
    detector = detector_padrao()
    motor = MotorPorSessao(sessoes, partes, detector)
    # Sem aceite registrado, o áudio nem é baixado.
    baixador_audio = ConsentedAudioDownloader(
        baixador if baixador is not None else BaixadorAudioEvolution(settings),
        consent_lookup(sessoes),
    )
    if consumidor is None:
        repositorio: MensagensRecebidasPort = (
            mensagens if mensagens is not None else MensagensRecebidasRepositorio(engine)
        )
        eco = (
            ProcessadorEco(
                canal=partes.canal,
                eco_ativo=True,
                destino_teste=settings.ECO_DESTINO_TESTE,
            )
            if settings.ECO_ATIVO
            else None
        )
        entrega = EntregaMotor(motor, baixador_audio, eco=eco, detector=detector)
        consumidor = ConsumidorMensagens(repositorio, entrega)
    app = criar_app(settings, consumidor)
    # O worker já mantém o pool do próprio app aberto: a fila criada aqui enfileira por ele.
    if compartilhadas is None and isinstance(partes.fila, FilaProcrastinate):
        partes.fila.usar_app(app)
    registrar_tarefas(app, motor, baixador_audio)
    register_orphan_sweep(
        app,
        OrphanSweep(
            SqlOrphanStore(engine),
            partes.fila,
            partes.canal,
            partes.textos,
            partes.relogio,
            settings.ESPACAMENTO_ENVIOS_SEGUNDOS,
        ),
    )
    register_queue_cleanup(app, engine)
    registrar_tarefa_proativa(app, motor, partes.relogio)

    async def limpar() -> int:
        async with sessoes() as sessao:
            removidos = await limpar_estados_expirados(
                RepositorioEstadoSQL(sessao), EventosSQL(sessao), partes.relogio
            )
            await sessao.commit()
            return removidos

    registrar_limpeza_periodica(app, limpar)
    registrar_apagamento_bateria(app, engine, partes.config, partes.relogio)
    register_link_confirmation(app, engine, partes.canal, partes.textos)
    registrar_checkin(
        app,
        EnvioCheckin(
            participantes=ConvidadosSQL(engine),
            abrir_escopo=EscoposCheckinSQL(engine, partes.canal, partes.textos, partes.config),
            canal=partes.canal,
            textos=partes.textos,
            relogio=partes.relogio,
        ),
    )
    registrar_fechamento(
        app,
        FechamentoNoturno(
            participantes=ParticipantesSQL(engine),
            abrir_escopo=EscoposSQL(engine, partes.relogio),
            calendario=CalendarioDesafioFixo(partes.config),
            canal=partes.canal,
            textos=partes.textos,
            relogio=partes.relogio,
            config=partes.config,
        ),
    )
    register_cards(
        app,
        DayCards(
            participants=EnrolledSQL(engine, TURMA_ATUAL),
            open_scope=CardScopesSQL(
                engine, partes.relogio, partes.config, _render_with(partes.textos)
            ),
            calendar=CalendarioDesafioFixo(partes.config),
            canal=partes.canal,
            textos=partes.textos,
            relogio=partes.relogio,
            config=partes.config,
        ),
    )
    register_guild_messages(
        app,
        GuildMessages(
            enrolled=EnrolledSQL(engine, TURMA_ATUAL),
            members=GuildMembersSQL(engine),
            open_scope=GuildScopesSQL(engine),
            canal=partes.canal,
            textos=partes.textos,
            relogio=partes.relogio,
            config=partes.config,
        ),
    )
    register_queue_promotion(
        app,
        QueuePromotion(PromotionScopesSQL(engine), partes.canal, partes.textos, partes.relogio),
    )
    web = web_config(settings)
    # Sem SMTP o aviso nem é reservado: a tarefa não existe.
    if settings.SALAS_ATIVAS and web is not None and settings.email_delivery_active:
        register_room_notices(
            app, engine, _smtp_email(settings), web.secret, web.base_url, partes.relogio
        )
    if settings.AVISOS_WEB_ATIVOS:
        register_web_notices(
            app,
            NoticeSweep(
                SqlWebNoticeStore(engine),
                partes.canal,
                partes.fila,
                partes.textos,
                partes.relogio,
                settings.ESPACAMENTO_ENVIOS_SEGUNDOS,
            ),
        )
    # Só depende das credenciais: desligar a flag não abandona cobrança aberta.
    charging = build_charging(settings, sessoes, partes.relogio)
    if charging is not None:
        register_charge_check(app, charging.service)
    _register_watchdog(app, settings, engine)
    _register_copy_cleanup(app, settings, engine, partes.relogio)
    return app


def _register_copy_cleanup(
    app: App, settings: Settings, engine: AsyncEngine, clock: RelogioPort
) -> None:
    """Desligada por padrão: sem a flag o worker nem se conecta ao banco da Evolution."""
    if not settings.EVOLUTION_LIMPEZA_ATIVA:
        return
    url = settings.EVOLUTION_DB_URL
    register_channel_copies(
        app,
        ChannelCopyCleanup(
            copies=EvolutionMessageCopies(url.get_secret_value()) if url is not None else None,
            pending=SqlPendingErasures(engine),
            retention_days=parse_retention_days(settings.EVOLUTION_RETENCAO_DIAS),
            clock=clock,
        ),
    )


def _register_watchdog(app: App, settings: Settings, engine: AsyncEngine) -> None:
    """Sem URL do vigia não há tarefa nem chamada."""
    heartbeat, whatsapp = settings.HEARTBEAT_URL, settings.MONITOR_WHATSAPP_URL
    reminders, ai = settings.MONITOR_LEMBRETES_URL, settings.MONITOR_IA_URL
    if heartbeat is None and whatsapp is None and reminders is None and ai is None:
        return

    def watchdog(url: SecretStr | None) -> HealthchecksWatchdog | None:
        return HealthchecksWatchdog(url) if url is not None else None

    key = settings.OPENROUTER_API_KEY
    register_monitor(
        app,
        OperationalSignals(
            heartbeat=watchdog(heartbeat),
            whatsapp=watchdog(whatsapp),
            channel=EvolutionCliente(settings) if whatsapp is not None else None,
            reminders=watchdog(reminders),
            queue=QueueHealthSQL(engine) if reminders is not None else None,
            ai=watchdog(ai),
            balance=OpenRouterKeyBalance(key) if ai is not None and key is not None else None,
        ),
    )


def _smtp_email(settings: Settings) -> SmtpEmail:
    password = settings.SMTP_SENHA
    return SmtpEmail(
        settings.SMTP_HOST,
        settings.SMTP_PORTA,
        settings.EMAIL_REMETENTE,
        username=settings.SMTP_USUARIO,
        password=password.get_secret_value() if password is not None else "",
        use_tls=settings.SMTP_TLS,
    )


__all__ = [
    "Compartilhadas",
    "MotorPorSessao",
    "Portas",
    "ProcessadorEntrada",
    "criar_worker",
    "montar_processador",
    "montar_roteador",
    "registro_de_fluxos",
]
