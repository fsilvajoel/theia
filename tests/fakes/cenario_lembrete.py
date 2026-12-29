"""Worker do lembrete ponta a ponta em memória: job, motor, fluxo e canal fake."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, time
from uuid import UUID

from procrastinate import App
from procrastinate.testing import InMemoryConnector
from procrastinate.types import JSONValue

from tehia.apps.worker.composicao import Portas, montar_processador
from tehia.apps.worker.pontos import ScoringReminderCompletion
from tehia.apps.worker.tarefas import NOME_TAREFA_PROATIVA, registrar_tarefa_proativa
from tehia.modulos.captura.tarefa.casos_de_uso.concluir_tarefa import ConcluirTarefaCasoDeUso
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.conversa.app.processar_entrada import Origem as EntryOrigin
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Ok, Resultado
from tests.fakes.bateria import FakeBateria
from tests.fakes.captura import FakeAlteracaoPeso, FakeExtrator, FakeRepositorioTarefas
from tests.fakes.challenges import FakeSummaryPreference
from tests.fakes.consent import FakeRecordConsent
from tests.fakes.daily_goal import FakeDailyGoals
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.ia import FakeIA
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.invites import FakeInviteRepository
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.pontos import FakePontuacao
from tests.fakes.registro_execucao import FakeRegistroExecucao
from tests.fakes.turmas import reservar_vaga_livre

INICIO = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
_CANAL = "evolution"
_FONE = "5511988887777"


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _Transcricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        raise AssertionError("lembrete não transcreve")


async def _concluir_onboarding(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _apagar_dados(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    return Ok(None)


class PointsActiveDays(ActiveDaysPort):
    """Dias ativos como no banco: os do livro-razão mais os postos à mão em ``extra``."""

    def __init__(self, points: FakePontuacao) -> None:
        self._points = points
        self.extra: dict[UsuarioId, set[date]] = {}

    async def days_by_user(
        self, user_ids: Sequence[UsuarioId], since: date, until: date
    ) -> dict[UsuarioId, frozenset[date]]:
        found: dict[UsuarioId, frozenset[date]] = {}
        for user_id in user_ids:
            days = set(self.extra.get(user_id, set()))
            days.update(
                date.fromisoformat(event.dia_local)
                for event in self._points.eventos.values()
                if event.usuario_id == user_id
            )
            found[user_id] = frozenset(day for day in days if since <= day <= until)
        return found

    async def heavy_days(self, user_id: UsuarioId, until: date) -> frozenset[date]:
        return frozenset(
            date.fromisoformat(event.dia_local)
            for event in self._points.eventos.values()
            if event.usuario_id == user_id
            and event.pontos >= 3
            and event.dia_local <= until.isoformat()
        )

    async def points_on(self, user_id: UsuarioId, day: date) -> int:
        return sum(
            event.pontos
            for event in self._points.eventos.values()
            if event.usuario_id == user_id and event.dia_local == day.isoformat()
        )


class CenarioLembrete:
    def __init__(self, config: dict[str, str] | None = None) -> None:
        self.relogio = FakeRelogio(INICIO)
        self.canal = FakeCanal()
        self.fila = FakeFila()
        self.eventos = FakeEventos()
        self.ia = FakeIA()
        self.extrator = FakeExtrator()
        self.tarefas = FakeRepositorioTarefas()
        self.points = FakePontuacao()
        self.summary = FakeSummaryPreference()
        self.days = FakeDias()
        self.daily_goals = FakeDailyGoals()
        self.perguntas = FakePerguntas()
        self.identidade = FakeIdentidade()
        if config is None:
            config = {"lembrete.espacamento_recuperacao_minutos": "10"}
        self.config = FakeConfiguracao(valores=config)
        self.active_days = PointsActiveDays(self.points)
        single_game = config.get("jogo_unico_ativo") == "true"
        processador = montar_processador(
            Portas(
                identidade=self.identidade,
                transcricao=_Transcricao(),
                repositorio_estado=FakeRepositorioEstado(),
                eventos=self.eventos,
                pausa=FakePausa(),
                perguntas=self.perguntas,
                canal=self.canal,
                fila=self.fila,
                registro=FakeRegistroExecucao(),
                unidade_trabalho=_Uow(),
                relogio=self.relogio,
                config=self.config,
                dias=self.days,
                textos=Textos.carregar(),
                extrator=self.extrator,
                tarefas=self.tarefas,
                alteracao_peso=FakeAlteracaoPeso(),
                summary=self.summary,
                daily_goals=self.daily_goals,
                lembretes=self.tarefas,
                ia=self.ia,
                concluir_onboarding=_concluir_onboarding,
                record_consent=FakeRecordConsent(),
                reservar_vaga=reservar_vaga_livre,
                apagar_dados=_apagar_dados,
                reminder_completion=ScoringReminderCompletion(
                    ConcluirTarefaCasoDeUso(
                        self.tarefas, RegistrarPontosCasoDeUso(self.points), self.relogio
                    ),
                    self.days,
                    active_days=self.active_days if single_game else None,
                    goals=self.daily_goals if config.get("meta_diaria_ativa") == "true" else None,
                ),
                active_days=self.active_days,
                invites=InviteService(FakeInviteRepository()),
                bateria=BateriaCasoDeUso(FakeBateria(), FakeDias()),
                cards=FakeCards(),
                guilds=FakeGuildRepository(),
            )
        )
        app = App(connector=InMemoryConnector())
        registrar_tarefa_proativa(app, processador, self.relogio)
        self._disparar = app.tasks[NOME_TAREFA_PROATIVA]
        self._processador = processador
        self._usuario: UsuarioId | None = None
        self._respostas = 0

    def ir_para(self, instante: datetime) -> None:
        self.relogio.definir(instante)

    async def _usuario_ativo(self) -> UsuarioId:
        if self._usuario is None:
            await self.identidade.set_status(_CANAL, _FONE, "ativo", INICIO)
            usuario = await self.identidade.identificar(_CANAL, _FONE, INICIO)
            self._usuario = usuario.id
        return self._usuario

    async def pausar(self) -> None:
        await self._usuario_ativo()
        await self.identidade.set_status(_CANAL, _FONE, "pausado", INICIO)

    async def usuario_ativo(self) -> UsuarioId:
        return await self._usuario_ativo()

    async def criar_tarefa(self, texto: str, weight: int = 1) -> UUID:
        usuario = await self._usuario_ativo()
        nova = NovaTarefa(texto=texto, origem=Origem.TEXTO, peso=weight, quando=None)
        (tarefa,) = await self.tarefas.criar(usuario, [nova], self.relogio.agora())
        return tarefa.id

    async def disparar(
        self, tarefa: UUID, devido_em: datetime, toque: int = 1, chave: str | None = None
    ) -> None:
        """Executa o job do toque como o worker faria ao retirá-lo da fila."""
        usuario = await self._usuario_ativo()
        await self._executar_job(
            chave or f"lembrete.{tarefa}.{toque}",
            {
                "usuario_id": str(usuario),
                "fluxo": "lembrete",
                "tipo": "lembrete.toque",
                "dados": {
                    "tarefa_id": str(tarefa),
                    "toque": toque,
                    "devido_em": devido_em.isoformat(),
                },
            },
        )

    async def executar_agendado(self, chave: str) -> None:
        """Executa um job já agendado pelo próprio fluxo."""
        kwargs = next(k for c, _, _, k in self.fila.agendadas if c == chave)
        await self._executar_job(chave, {n: v for n, v in kwargs.items() if n != "id_evento"})

    async def _executar_job(self, chave: str, kwargs: dict[str, JSONValue]) -> None:
        await self._disparar.func(id_evento=chave, **kwargs)

    async def responder(self, texto: str, id_mensagem: str | None = None) -> None:
        self._respostas += 1
        await self._processador.executar(
            MensagemRecebida(
                canal=_CANAL,
                id_externo=id_mensagem or f"resposta-{self._respostas}",
                remetente=_FONE,
                tipo="texto",
                texto=texto,
                encaminhada=False,
                recebida_em=self.relogio.agora().isoformat(),
            )
        )

    async def vote(self, option: str) -> None:
        """Voto de enquete na última pergunta, como a composição entrega ao motor."""
        question_id = self.canal.perguntas_feitas[-1][1]
        await self._processador.executar(
            RespostaOpcao(opcao_id=question_id, texto=option),
            origem=EntryOrigin(canal=_CANAL, remetente=_FONE),
        )

    def quando_agendado(self, chave: str) -> datetime:
        return next(q for c, q, _, _ in self.fila.agendadas if c == chave)

    def chaves_pendentes(self) -> set[str]:
        return set(self.fila.active_schedules)

    def textos_perguntados(self) -> list[str]:
        return [pergunta[2] for pergunta in self.canal.perguntas_feitas]

    def tipos_de_evento(self) -> list[str]:
        return [evento.tipo for evento in self.eventos.registrados]
