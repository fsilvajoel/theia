"""Testes unitários dos cards dos dias 7 e 21."""

from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from typing import Final, cast
from uuid import uuid4

import pytest

from tehia.apps.worker.cards import (
    CardScope,
    CardSourcePort,
    DayCards,
    OpenCardScope,
    WeekTotals,
)
from tehia.apps.worker.fechamento import Participante, ParticipantesPort
from tehia.modulos.cards.dominio.numbers import CardNumbers
from tehia.modulos.cards.providers.repository import CardRepository
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import (
    CanalPort,
    Ignorada,
    MensagemRecebida,
    ReciboEnvio,
    RespostaOpcao,
)
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Ok

CORTE_PADRAO: Final = time(23, 55)
FLAG_CARDS: Final = "cards_ativos"
FLAG_FECHAMENTO: Final = "fechamento_ativo"
INICIO_DESAFIO_PADRAO: Final = date(2027, 1, 2)
NOW = datetime(2027, 1, 9, 2, 55, tzinfo=UTC)


class FakeConfig(LeituraConfiguracaoPort):
    def __init__(self, values: dict[str, str]) -> None:
        self._values = values

    def get(self, key: str) -> str | None:
        return self._values.get(key)


class FakeRelogio(RelogioPort):
    def __init__(self, agora: datetime) -> None:
        self._agora = agora

    def agora(self) -> datetime:
        return self._agora


class FakeCanal(CanalPort):
    def __init__(self) -> None:
        self.envios: list[tuple[str, bytes, str]] = []
        self.falhar = False

    async def enviar_texto(self, destino: str, texto: str) -> Ok[ReciboEnvio]:
        return Ok(ReciboEnvio(id_externo="", destino=destino, enviado_em=""))

    async def enviar_imagem(self, destino: str, imagem: bytes, legenda: str) -> Ok[ReciboEnvio]:
        if self.falhar:
            raise RuntimeError("canal falhou")
        self.envios.append((destino, imagem, legenda))
        return Ok(ReciboEnvio(id_externo="", destino=destino, enviado_em=""))

    async def perguntar(
        self, destino: str, pergunta_id: str, texto: str, opcoes: tuple[str, ...]
    ) -> Ok[ReciboEnvio]:
        return Ok(ReciboEnvio(id_externo="", destino=destino, enviado_em=""))

    def normalizar(self, payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
        raise NotImplementedError("não usado nestes testes")

    async def enviar_audio(self, destino: str, audio: bytes) -> Ok[None]:
        return Ok(None)

    async def enviar_documento(self, destino: str, documento: bytes, nome: str) -> Ok[None]:
        return Ok(None)


class FakeEventos(EventosPort):
    def __init__(self) -> None:
        self.eventos: list[EventoDominio] = []

    async def registrar(self, evento: EventoDominio) -> None:
        self.eventos.append(evento)


class FakeUOW:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        pass

    def __enter__(self) -> "FakeUOW":
        return self

    async def __aenter__(self) -> "FakeUOW":
        return self

    async def __aexit__(self, *args: object) -> None:
        pass


class FakeCards(CardRepository):
    def __init__(self) -> None:
        self.stored: dict[tuple[UsuarioId, int], CardNumbers] = {}
        self.reserved: dict[tuple[UsuarioId, int], datetime] = {}

    async def save(self, user_id: UsuarioId, numbers: CardNumbers, now: datetime) -> None:
        self.stored.setdefault((user_id, numbers.challenge_day), numbers)

    async def get(self, user_id: UsuarioId, challenge_day: int) -> CardNumbers | None:
        return self.stored.get((user_id, challenge_day))

    async def get_latest(self, user_id: UsuarioId) -> CardNumbers | None:
        user_cards = [(cd, n) for (u, cd), n in self.stored.items() if u == user_id]
        if not user_cards:
            return None
        return max(user_cards, key=lambda x: x[0])[1]

    async def reserve_send(self, user_id: UsuarioId, challenge_day: int, now: datetime) -> bool:
        key = (user_id, challenge_day)
        if key not in self.stored or key in self.reserved:
            return False
        self.reserved[key] = now
        return True

    async def release_send(self, user_id: UsuarioId, challenge_day: int) -> None:
        self.reserved.pop((user_id, challenge_day), None)


@dataclass
class FakeSource(CardSourcePort):
    lock_result: bool = True
    totals_result: WeekTotals = WeekTotals(2, 1, 3)

    async def lock_active(self, user_id: UsuarioId) -> bool:
        return self.lock_result

    async def totals(self, user_id: UsuarioId, first: date, last: date) -> WeekTotals:
        return self.totals_result


@dataclass
class FakeCalendar:
    day_map: dict[tuple[UsuarioId, date], int | None] = field(default_factory=dict)

    async def dia_do_desafio(self, user_id: UsuarioId, day: date) -> int | None:
        return self.day_map.get((user_id, day))


class FakeScope:
    def __init__(
        self,
        source: CardSourcePort,
        cards: CardRepository,
        close_day: "FakeCloseDay",
        share: "FakeShare",
        eventos: EventosPort,
        uow: FakeUOW,
    ) -> None:
        self.source = source
        self.cards = cards
        self.close_day = close_day
        self.share = share
        self.eventos = eventos
        self.unidade_trabalho = uow


class FakeCloseDay:
    def __init__(self) -> None:
        self.called: list[tuple[UsuarioId, date]] = []

    async def executar(self, inp: "FecharDiaIn") -> "FecharDiaOut":
        self.called.append((inp.usuario_id, inp.dia))
        return FecharDiaOut()


@dataclass
class FecharDiaIn:
    usuario_id: UsuarioId
    dia: date


@dataclass
class FecharDiaOut:
    pontos: int = 0
    meta: int = 0
    na_meta: bool = False
    resumo_enviado_em: datetime | None = None


class FakeShare:
    def __init__(self, link: str | None = "https://wa.me/5511999999999") -> None:
        self._link = link

    async def __call__(self, user_id: UsuarioId, now: datetime) -> str | None:
        return self._link


class FakeOpenScope(OpenCardScope):
    def __init__(self, scope: FakeScope) -> None:
        self._scope = scope

    def __call__(self) -> AbstractAsyncContextManager[CardScope]:
        class _Ctx(AbstractAsyncContextManager[CardScope]):
            def __init__(self, scope: FakeScope) -> None:
                self._scope = scope

            async def __aenter__(self) -> CardScope:
                return cast(CardScope, self._scope)

            async def __aexit__(self, *args: object) -> None:
                pass

        return _Ctx(self._scope)


class FakeParticipantes(ParticipantesPort):
    def __init__(self, participants: list[Participante]) -> None:
        self._participants = participants

    async def listar_ativos(self) -> list[Participante]:
        return self._participants


class FakeTextos(Textos):
    def __init__(self) -> None:
        super().__init__(
            {
                "cards.legenda": "Card dia 7 com {link}",
                "cards.legenda_sem_link": "Card dia 7 sem link",
                "cards.legenda_dia21": "Card dia 21 com {link}",
                "cards.legenda_dia21_sem_link": "Card dia 21 sem link",
            }
        )


@pytest.fixture
def user_id() -> UsuarioId:
    return UsuarioId(uuid4())


@pytest.fixture
def participant(user_id: UsuarioId) -> Participante:
    return Participante(user_id, "America/Sao_Paulo", "5511999999999", NOW)


Cenario = tuple[FakeScope, FakeCards, FakeSource, FakeCloseDay, FakeShare, FakeEventos, FakeUOW]


@pytest.fixture
def scope(
    user_id: UsuarioId,
) -> Cenario:
    cards = FakeCards()
    source = FakeSource()
    close_day = FakeCloseDay()
    share = FakeShare()
    eventos = FakeEventos()
    uow = FakeUOW()
    scope_obj = FakeScope(source, cards, close_day, share, eventos, uow)
    return scope_obj, cards, source, close_day, share, eventos, uow


async def test_envia_card_dia_7(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    relogio = FakeRelogio(NOW)
    calendar = FakeCalendar()
    calendar.day_map[(participant.id, date(2027, 1, 8))] = 7

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    report = await job.run()

    assert report.sent == 1
    assert report.failures == 0
    assert len(canal.envios) == 1
    assert "Card dia 7 com" in canal.envios[0][2]
    assert len(eventos.eventos) == 1
    assert eventos.eventos[0].dados["challenge_day"] == 7
    assert (participant.id, 7) in cards.stored
    assert cards.stored[(participant.id, 7)].challenge_day == 7


async def test_envia_card_dia_21(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    # 2027-01-22 02:55 UTC = 2027-01-21 23:55 em São Paulo (corte do dia 21)
    relogio = FakeRelogio(datetime(2027, 1, 22, 2, 55, tzinfo=UTC))
    calendar = FakeCalendar()
    # dia_a_fechar retorna o dia local cujo corte passou = 2027-01-21
    calendar.day_map[(participant.id, date(2027, 1, 21))] = 21

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    report = await job.run()

    assert report.sent == 1
    assert report.failures == 0
    assert len(canal.envios) == 1
    assert "Card dia 21 com" in canal.envios[0][2]
    assert len(eventos.eventos) == 1
    assert eventos.eventos[0].dados["challenge_day"] == 21
    assert (participant.id, 21) in cards.stored
    assert cards.stored[(participant.id, 21)].challenge_day == 21


async def test_nao_envia_dia_20(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    relogio = FakeRelogio(datetime(2027, 1, 21, 2, 55, tzinfo=UTC))
    calendar = FakeCalendar()
    calendar.day_map[(participant.id, date(2027, 1, 21))] = 20

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    report = await job.run()

    assert report.sent == 0
    assert report.failures == 0
    assert len(canal.envios) == 0
    assert len(eventos.eventos) == 0


async def test_reenvio_idempotente(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    # Pré-popula o card do dia 7
    cards.stored[(participant.id, 7)] = CardNumbers(
        challenge_day=7, tasks_done=5, days_on_goal=3, best_streak=4
    )
    # Marca como já enviado
    cards.reserved[(participant.id, 7)] = NOW

    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    relogio = FakeRelogio(NOW)
    calendar = FakeCalendar()
    calendar.day_map[(participant.id, date(2027, 1, 8))] = 7

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    report = await job.run()

    # Deve pular o envio pois já estava reservado
    assert report.sent == 0
    assert report.failures == 0
    assert len(canal.envios) == 0


async def test_apenas_um_card_por_dia_por_pessoa(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    relogio = FakeRelogio(NOW)
    calendar = FakeCalendar()
    calendar.day_map[(participant.id, date(2027, 1, 8))] = 7

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    # Primeira execução
    report1 = await job.run()
    assert report1.sent == 1

    # Segunda execução no mesmo dia - não deve enviar de novo
    report2 = await job.run()
    assert report2.sent == 0

    assert len(canal.envios) == 1
    assert len(cards.stored) == 1


async def test_card_dia_21_sem_link(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    # Share retorna None (sem número da Tehia)
    share._link = None

    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    # 2027-01-22 02:55 UTC = 2027-01-21 23:55 em São Paulo (corte do dia 21)
    relogio = FakeRelogio(datetime(2027, 1, 22, 2, 55, tzinfo=UTC))
    calendar = FakeCalendar()
    # dia_a_fechar retorna o dia local cujo corte passou = 2027-01-21
    calendar.day_map[(participant.id, date(2027, 1, 21))] = 21

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    report = await job.run()

    assert report.sent == 1
    assert "Card dia 21 sem link" in canal.envios[0][2]


async def test_totais_dia_21_cobrem_dias_1_a_21(participant: Participante, scope: Cenario) -> None:
    scope_obj, cards, source, close_day, share, eventos, uow = scope
    captured_first: date | None = None
    captured_last: date | None = None

    original_totals = source.totals

    async def capturing_totals(user_id: UsuarioId, first: date, last: date) -> WeekTotals:
        nonlocal captured_first, captured_last
        captured_first = first
        captured_last = last
        return await original_totals(user_id, first, last)

    setattr(source, "totals", capturing_totals)  # noqa: B010 — sobrescreve o método no fake

    canal = FakeCanal()
    textos = FakeTextos()
    config = FakeConfig({FLAG_CARDS: "true", FLAG_FECHAMENTO: "true"})
    # 2027-01-23 02:55 UTC = 2027-01-22 23:55 em São Paulo (corte do dia 22 = dia 21 do desafio)
    relogio = FakeRelogio(datetime(2027, 1, 23, 2, 55, tzinfo=UTC))
    calendar = FakeCalendar()
    # dia_a_fechar retorna o dia local cujo corte passou = 2027-01-22
    calendar.day_map[(participant.id, date(2027, 1, 22))] = 21

    participantes = FakeParticipantes([participant])
    open_scope = FakeOpenScope(scope_obj)

    job = DayCards(
        participants=participantes,
        open_scope=open_scope,
        calendar=calendar,
        canal=canal,
        textos=textos,
        relogio=relogio,
        config=config,
    )

    await job.run()

    # O primeiro dia deve ser day - 20 = 2027-01-02 (início do desafio)
    assert captured_first == date(2027, 1, 2)
    assert captured_last == date(2027, 1, 22)
