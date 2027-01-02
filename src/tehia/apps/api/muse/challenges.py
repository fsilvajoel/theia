"""``ChallengePort`` sobre o Postgres, pelas mesmas regras da web.

As regras são ``ViewChallenges`` e ``Participation``; aqui só se escolhe o que sai para o Muse:
apelidos, pontos, total e meta quando visíveis e frases prontas. Apelido e título (que leva
apelido) ficam nos campos de dados, nunca em ``message``.
"""

from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Final
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.casos_de_uso.participate import MarkStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ChallengeView, ViewChallenges
from tehia.modulos.desafios.dominio.challenge import (
    Challenge,
    ChallengeId,
    Phase,
    Topic,
    can_mark,
    local_day,
    room_url,
)
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err

from .contracts import (
    BoardOutput,
    ChallengeOption,
    ChallengeOutput,
    ChallengePort,
    ChallengeSituation,
    ChallengesOutput,
    DayChoice,
    MarkChallengeOutput,
    MarkChallengeStatus,
    MuseUser,
)

_PREFIX: Final = "muse.desafios."
RESULT_DAYS: Final = 7
"""Por quantos dias um desafio encerrado ainda aparece."""

_SITUATIONS: Final[Mapping[Phase, ChallengeSituation]] = {
    Phase.WAITING_RELEASE: ChallengeSituation.WAITING_RELEASE,
    Phase.UPCOMING: ChallengeSituation.UPCOMING,
    Phase.OPEN: ChallengeSituation.RUNNING,
    Phase.RUNNING: ChallengeSituation.RUNNING,
    Phase.FINISHED: ChallengeSituation.FINISHED,
}


class SqlMuseChallenges(ChallengePort):
    def __init__(
        self,
        engine: AsyncEngine,
        clock: RelogioPort,
        texts: Textos,
        secret: str,
        *,
        session_base: str | None = None,
    ) -> None:
        """``secret`` é o da web: ``Participation`` o exige para os convites.

        ``session_base`` é o endereço da web; ``None`` com as salas desligadas.
        """
        self._sessions = async_sessionmaker(engine, expire_on_commit=False)
        self._clock = clock
        self._texts = texts
        self._secret = secret
        self._session_base = session_base

    def _text(self, key: str, variables: Mapping[str, str] = {}) -> str:
        result = self._texts.renderizar(_PREFIX + key, variables)
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor

    def _subject(self, topic: Topic) -> str:
        """Mesmos nomes de assunto do WhatsApp."""
        result = self._texts.renderizar(f"desafios.whatsapp.assunto_{topic.value}", {})
        if isinstance(result, Err):
            raise RuntimeError(result.erro.codigo)
        return result.valor

    def _title(self, topic: Topic, owner: str, duration: int) -> str:
        return self._text(
            "titulo",
            {
                "assunto": self._subject(topic),
                "apelido": owner,
                "duracao": str(duration),
            },
        )

    async def show_challenges(self, user: MuseUser) -> ChallengesOutput:
        now = self._clock.agora()
        async with self._sessions() as session:
            view = ViewChallenges(SqlChallengeRepository(session), SqlActiveDays(session))
            cards = await view.mine(user.user_id, now)
        current = [
            card
            for card in cards
            if card.phase is not Phase.FINISHED
            or (card.today - card.starts_on).days < card.duration + RESULT_DAYS
        ]
        found: list[ChallengeOutput] = []
        for card in current:
            # Uma transação por desafio, como na web: o detalhe trava e pode fixar a meta.
            async with self._sessions() as session, session.begin():
                view = ViewChallenges(SqlChallengeRepository(session), SqlActiveDays(session))
                details = await view.details(user.user_id, card.id, now)
            if details is not None:
                found.append(self._challenge(details))
        key = "resumo" if found else "sem_desafio"
        return ChallengesOutput(message=self._text(key), challenges=tuple(found))

    def _challenge(self, view: ChallengeView) -> ChallengeOutput:
        card = view.card
        return ChallengeOutput(
            challenge_id=card.id,
            title=self._title(card.topic, card.owner_nickname, card.duration),
            situation=_SITUATIONS[card.phase],
            day=card.day,
            duration=card.duration,
            my_points=view.points,
            marked_today=card.marked_today,
            group_total=view.group_total,
            group_goal=None if view.group_total is None else view.group_goal,
            board=tuple(
                BoardOutput(
                    nickname=row.nickname,
                    points=row.points,
                    position=row.position,
                    is_me=row.is_me,
                )
                for row in view.board
            ),
            feed=tuple(
                self._phrase(card.topic, item.nickname, item.day, view.today)
                for item in view.feed
                if item.day >= view.today - timedelta(days=1)
            ),
            session_url=self._session_url(card.id, card.phase),
        )

    def _session_url(self, challenge_id: ChallengeId, phase: Phase) -> str | None:
        if self._session_base is None or _SITUATIONS[phase] is not ChallengeSituation.RUNNING:
            return None
        return room_url(self._session_base, challenge_id)

    def _phrase(self, topic: Topic, nickname: str, day: date, today: date) -> str:
        when = "hoje" if day >= today else "ontem"
        return self._text(f"frases.{topic.value}", {"apelido": nickname, "quando": when})

    async def mark_challenge(
        self, user: MuseUser, challenge_id: UUID | None, day: DayChoice
    ) -> MarkChallengeOutput:
        now = self._clock.agora()
        wanted_day = local_day(now, user.timezone)
        if day == "ontem":
            wanted_day -= timedelta(days=1)
        async with self._sessions() as session, session.begin():
            # Ordem de travas: conta, pessoa, desafio. O APAGAR espera o commit.
            account = await session.execute(
                select(UsuarioModelo.id)
                .where(UsuarioModelo.id == user.user_id)
                .with_for_update(read=True)
            )
            if account.scalar_one_or_none() is None:
                return self._outcome(MarkChallengeStatus.NOT_FOUND)
            repository = SqlChallengeRepository(session)
            await repository.lock_user(user.user_id)
            if challenge_id is None:
                options = await self._options(repository, user, wanted_day, now)
                if not options:
                    return self._outcome(MarkChallengeStatus.NO_CHALLENGE)
                if len(options) > 1:
                    return self._outcome(MarkChallengeStatus.CHOOSE, options=options)
                challenge_id = options[0].challenge_id
            wanted = ChallengeId(challenge_id)
            participation = Participation(repository, self._secret, SqlActiveDays(session))
            status = await participation.mark(user.user_id, user.timezone, wanted, wanted_day, now)
            if status is MarkStatus.NOT_FOUND:
                return self._outcome(MarkChallengeStatus.NOT_FOUND)
            if status is MarkStatus.NOT_ALLOWED:
                return self._outcome(MarkChallengeStatus.DAY_NOT_ALLOWED)
            challenge = await repository.get(wanted)
            if challenge is None:
                raise RuntimeError("desafio sumiu sob trava")
            title = await self._title_of(repository, challenge)
            if status is MarkStatus.UNCHANGED:
                return self._outcome(MarkChallengeStatus.ALREADY_MARKED, title=title)
            await EventosSQL(session).registrar(
                EventoDominio(
                    TipoEvento("desafio.marcado"),
                    user.user_id,
                    now,
                    {"assunto": challenge.topic.value},
                )
            )
            return self._outcome(MarkChallengeStatus.MARKED, title=title)

    def _outcome(
        self,
        status: MarkChallengeStatus,
        *,
        title: str | None = None,
        options: tuple[ChallengeOption, ...] = (),
    ) -> MarkChallengeOutput:
        return MarkChallengeOutput(
            message=self._text(f"marcar.{status.value}"),
            status=status,
            title=title,
            options=options,
        )

    async def _title_of(self, repository: SqlChallengeRepository, challenge: Challenge) -> str:
        rows = await repository.members(challenge.id)
        owner = next(
            (row.nickname for row in rows if row.user_id == challenge.owner_id), rows[0].nickname
        )
        return self._title(challenge.topic, owner, challenge.duration)

    async def _options(
        self,
        repository: SqlChallengeRepository,
        user: MuseUser,
        day: date,
        now: datetime,
    ) -> tuple[ChallengeOption, ...]:
        """Desafios em que o dia pode ser marcado, inclusive os já marcados.

        Contar os já marcados impede que repetir o pedido marque outro desafio.
        """
        user_id: UsuarioId = user.user_id
        today = local_day(now, user.timezone)
        options: list[ChallengeOption] = []
        for challenge in await repository.of_user(user_id):
            rows = await repository.members(challenge.id)
            me = next((row for row in rows if row.user_id == user_id), None)
            if me is None:
                continue
            if can_mark(challenge, day, today, local_day(me.joined_at, user.timezone)):
                options.append(
                    ChallengeOption(
                        challenge_id=challenge.id,
                        title=await self._title_of(repository, challenge),
                        already_marked=day in me.marked,
                    )
                )
        return tuple(options)
