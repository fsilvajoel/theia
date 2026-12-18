"""Cards dos dias 7 e 21, com o link de cutucada, para cada pessoa inscrita e ativa.

Roda a cada poucos minutos e envia na janela depois do corte do dia correspondente
no fuso da pessoa. Os números são gravados e o envio é reservado antes de enviar
(um card por pessoa e dia do desafio; se o canal recusar, a reserva é desfeita).
A imagem não é guardada. Precisa de ``cards_ativos`` e de ``fechamento_ativo``:
sem os dias fechados, o card sairia com números errados.
"""

import asyncio
from collections.abc import Callable, Mapping
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Final, Protocol, cast

import structlog
from procrastinate import App

from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.fluxos.card import ShareLink, _caption_keys
from tehia.modulos.cards.infra.renderer import render_card
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.modulos.conversa.app.processar_entrada import UnidadeTrabalhoPort
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.dominio.links import entry_link, share_link
from tehia.modulos.cutucada.fluxos.cutucada import RenderText
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso, FecharDiaIn
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.invites import InvitesPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .espacamento import aguardar_espacamento
from .fechamento import (
    CORTE_PADRAO,
    FLAG_FECHAMENTO,
    CalendarioDesafioPort,
    Participante,
    ParticipantesPort,
    dia_a_fechar,
)

NOME_TAREFA_CARDS: Final = "enviar_cards"
CRON_CARDS: Final = "*/5 * * * *"
FLAG_CARDS: Final = "cards_ativos"
CARD_DAYS: Final = (7, 21)

_INVITE = ChaveTexto("cutucada.convite")


@dataclass(frozen=True, slots=True)
class InviteShareLink:
    """Link de cutucada anexo ao card (implementa ``ShareLink``).

    Com a cutucada ligada, leva o código da pessoa; desligada, o convite aponta
    só para o número da Tehia. Sem número configurado, não há link.
    """

    invites: InvitesPort
    config: LeituraConfiguracaoPort
    render: RenderText

    async def __call__(self, user_id: UsuarioId, now: datetime) -> str | None:
        number = self.config.get("numero_tehia")
        if number is None:
            return None
        if self.config.get("cutucada_ativa") == "true":
            target = entry_link(number, await self.invites.get_or_create_code(user_id, now))
        else:
            target = f"https://wa.me/{number}"
        return share_link(self.render(_INVITE, {"link": target}))


@dataclass(frozen=True, slots=True)
class WeekTotals:
    tasks_done: int
    days_on_goal: int
    best_streak: int


class CardSourcePort(Protocol):
    async def lock_active(self, user_id: UsuarioId) -> bool:
        """Trava a pessoa até o commit; False se pausou ou apagou os dados."""
        ...

    async def totals(self, user_id: UsuarioId, first: date, last: date) -> WeekTotals: ...


@dataclass(frozen=True, slots=True)
class CardScope:
    """Tudo de uma pessoa sobre a mesma transação."""

    source: CardSourcePort
    cards: CardRepository
    close_day: FecharDiaCasoDeUso
    share: ShareLink
    eventos: EventosPort
    unidade_trabalho: UnidadeTrabalhoPort


class OpenCardScope(Protocol):
    def __call__(self) -> AbstractAsyncContextManager[CardScope]: ...


@dataclass(frozen=True, slots=True)
class CardReport:
    sent: int = 0
    failures: int = 0


@dataclass(frozen=True, slots=True)
class DayCards:
    participants: ParticipantesPort
    open_scope: OpenCardScope
    calendar: CalendarioDesafioPort
    canal: CanalPort
    textos: Textos
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    cutoff: time = CORTE_PADRAO
    espacamento_segundos: float | None = None
    """Quando preenchido, intervalo entre envios; None lê de Settings."""

    def _enabled(self, key: str) -> bool:
        value = self.config.get(key)
        return value is not None and value.strip().lower() in {"1", "true", "sim"}

    def _espacamento_segundos(self) -> float:
        if self.espacamento_segundos is not None:
            return self.espacamento_segundos
        try:
            return float(Settings().ESPACAMENTO_ENVIOS_SEGUNDOS)
        except Exception:  # p. ex. testes de unidade sem banco configurado
            return 2.0

    async def run(self) -> CardReport:
        """A falha de uma pessoa não impede as demais; a próxima rodada tenta de novo."""
        if not (self._enabled(FLAG_CARDS) and self._enabled(FLAG_FECHAMENTO)):
            return CardReport()
        now = self.relogio.agora()
        espacamento = self._espacamento_segundos()
        sent = failures = 0
        for person in await self.participants.listar_ativos():
            try:
                day, in_window = dia_a_fechar(now, person.fuso, self.cutoff)
                if not in_window:
                    continue
                if date.fromisoformat(dia_local(person.criado_em, person.fuso)) > day:
                    continue
                challenge_day = await self.calendar.dia_do_desafio(person.id, day)
                if challenge_day not in CARD_DAYS:
                    continue
                enviado = await self._send(person, day, challenge_day, now)
                if enviado:
                    sent += 1
                    await aguardar_espacamento(espacamento)
            except Exception as error:  # isolamento por pessoa: a contagem vira erro do job
                failures += 1
                structlog.get_logger().error(
                    "cards", evento="cards.falha", tipo=type(error).__name__
                )
        return CardReport(sent, failures)

    async def _numbers(
        self, scope: CardScope, user_id: UsuarioId, day: date, challenge_day: int, now: datetime
    ) -> CardNumbers:
        stored = await scope.cards.get(user_id, challenge_day)
        if stored is not None:
            return stored
        await scope.close_day.executar(FecharDiaIn(user_id, day))
        totals = await scope.source.totals(user_id, day - timedelta(days=challenge_day - 1), day)
        numbers = CardNumbers(
            challenge_day=challenge_day,
            tasks_done=totals.tasks_done,
            days_on_goal=totals.days_on_goal,
            best_streak=totals.best_streak,
        )
        await scope.cards.save(user_id, numbers, now)
        return numbers

    async def _send(
        self, person: Participante, day: date, challenge_day: int, now: datetime
    ) -> bool:
        async with self.open_scope() as scope:
            if not await scope.source.lock_active(person.id):
                return False
            numbers = await self._numbers(scope, person.id, day, challenge_day, now)
            image = await asyncio.to_thread(render_card, numbers)
            key, variables = _caption_keys(challenge_day, await scope.share(person.id, now))
            caption = self._render(key, variables)
            reserved = await scope.cards.reserve_send(person.id, challenge_day, now)
            await scope.unidade_trabalho.commit()
            if not reserved:
                return False
            delivery = await self.canal.enviar_imagem(person.destino, image, caption)
            if isinstance(delivery, Err):
                await scope.cards.release_send(person.id, challenge_day)
                await scope.unidade_trabalho.commit()
                raise RuntimeError(delivery.erro.codigo)
            await scope.eventos.registrar(
                EventoDominio(
                    tipo=TipoEvento("card.enviado"),
                    usuario_id=person.id,
                    ocorrido_em=now,
                    dados={"challenge_day": challenge_day},
                )
            )
            await scope.unidade_trabalho.commit()
            return True

    def _render(self, key: ChaveTexto, variables: Mapping[str, str]) -> str:
        result = self.textos.renderizar(key, variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor


def register_cards(app: App, job: DayCards, cron: str = CRON_CARDS) -> None:
    """Registra o periódico; ``queueing_lock`` evita rodadas empilhadas."""

    async def enviar_cards(timestamp: int) -> None:
        report = await job.run()
        if report.failures:
            raise RuntimeError(f"enviar_cards: {report.failures} falha(s)")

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
            name=NOME_TAREFA_CARDS,
            queue="default",
            queueing_lock=NOME_TAREFA_CARDS,
            lock=NOME_TAREFA_CARDS,
        )(enviar_cards)
    )
