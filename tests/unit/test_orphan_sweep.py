from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

import pytest
import structlog
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.orphan_messages import (
    Account,
    Discard,
    OrphanMessage,
    OrphanSweep,
)
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.observabilidade.logs import CAMPOS_PERMITIDOS
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.portas.fila import ErroFila, chave_lock_conversa
from tehia.shared.resultado import Err, Resultado

NOTICE = "Perdi uma mensagem sua. Pode mandar de novo?"
PHONE = "teste@s.whatsapp.net"
# 12h em São Paulo, fora do silêncio.
NOON = datetime(2026, 12, 29, 15, 0, tzinfo=UTC)
# 23h em São Paulo.
NIGHT = datetime(2026, 12, 30, 2, 0, tzinfo=UTC)


@dataclass
class _Store:
    messages: list[OrphanMessage]
    accounts: dict[str, Account] = field(default_factory=dict)
    noticed: set[UsuarioId] = field(default_factory=set)

    async def orphans(self) -> Sequence[OrphanMessage]:
        return list(self.messages)

    async def account(self, channel: str, sender: str) -> Account | None:
        return self.accounts.get(sender)

    async def discard_stale(
        self, channel: str, sender: str, user_id: UsuarioId | None, now: datetime
    ) -> Discard:
        gone = [m for m in self.messages if m.stale and m.sender == sender]
        self.messages = [m for m in self.messages if m not in gone]
        notify = bool(gone) and user_id is not None and user_id not in self.noticed
        if notify and user_id is not None:
            self.noticed.add(user_id)
        return Discard(len(gone), notify)


def _message(message_id: str, *, stale: bool = False, sender: str = PHONE) -> OrphanMessage:
    return OrphanMessage("evolution", message_id, sender, stale)


def _account() -> Account:
    return Account(UsuarioId(uuid4()), "America/Sao_Paulo")


def _sweep(
    store: _Store,
    *,
    queue: FakeFila | None = None,
    canal: FakeCanal | None = None,
    now: datetime = NOON,
) -> OrphanSweep:
    return OrphanSweep(
        store,
        queue if queue is not None else FakeFila(),
        canal if canal is not None else FakeCanal(),
        Textos.carregar(),
        FakeRelogio(now),
        spacing_seconds=0,
    )


def _sent(canal: FakeCanal) -> list[tuple[str, str]]:
    return list(canal.mensagens_enviadas)


@pytest.mark.asyncio
async def test_requeues_in_order_with_webhook_keys_and_skips_stale() -> None:
    queue = FakeFila()
    store = _Store([_message("old", stale=True), _message("a"), _message("b")])
    await _sweep(store, queue=queue).run()

    assert [(kwargs, key) for _, kwargs, key in queue.enfileiradas] == [
        ({"mensagem_id": "a"}, "evolution:a"),
        ({"mensagem_id": "b"}, "evolution:b"),
    ]
    assert queue.locks == [chave_lock_conversa("evolution", PHONE)] * 2


@pytest.mark.asyncio
async def test_job_already_queued_is_not_an_error() -> None:
    queue = FakeFila(enfileirar_erro=ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
    await _sweep(_Store([_message("a")]), queue=queue).run()


@pytest.mark.asyncio
async def test_queue_failure_fails_the_round() -> None:
    queue = FakeFila(
        enfileirar_erro=ErroFila(codigo="fila.falha_enfileirar", mensagem="falha ao enfileirar")
    )
    with pytest.raises(RuntimeError, match="fila.falha_enfileirar"):
        await _sweep(_Store([_message("a")]), queue=queue).run()


@pytest.mark.asyncio
async def test_several_lost_messages_give_one_notice_and_one_error() -> None:
    canal = FakeCanal()
    store = _Store(
        [_message("a", stale=True), _message("b", stale=True)], accounts={PHONE: _account()}
    )
    with structlog.testing.capture_logs() as logs:
        await _sweep(store, canal=canal).run()
        # Outra rodada (ou o worker reiniciado) sobre o mesmo armazenamento.
        await _sweep(store, canal=canal).run()
        # Mais uma mensagem vence depois do aviso: descartada sem novo envio.
        store.messages.append(_message("c", stale=True))
        await _sweep(store, canal=canal).run()

    assert _sent(canal) == [(PHONE, NOTICE)]
    assert [(log["event"], log["quantidade"]) for log in logs] == [
        ("mensagem.sem_job_vencida", 2),
        ("mensagem.sem_job_vencida", 1),
    ]
    assert "quantidade" in CAMPOS_PERMITIDOS


@pytest.mark.asyncio
async def test_no_notice_without_an_eligible_account() -> None:
    """Sem cadastro, sem vínculo ou pausado: ``account`` não devolve ninguém."""
    canal = FakeCanal()
    store = _Store([_message("a", stale=True)])
    await _sweep(store, canal=canal).run()

    assert _sent(canal) == []
    assert store.messages == []


@pytest.mark.asyncio
async def test_quiet_hours_defer_the_notice_without_logging() -> None:
    canal = FakeCanal()
    store = _Store([_message("a", stale=True)], accounts={PHONE: _account()})
    with structlog.testing.capture_logs() as logs:
        await _sweep(store, canal=canal, now=NIGHT).run()
    assert _sent(canal) == []
    assert logs == []
    assert len(store.messages) == 1

    await _sweep(store, canal=canal).run()
    assert _sent(canal) == [(PHONE, NOTICE)]


class _FailingCanal(FakeCanal):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        await super().enviar_texto(destino, texto)
        return Err(ErroCanal(codigo="canal.indisponivel", mensagem="fora do ar"))


@pytest.mark.asyncio
async def test_send_failure_is_not_retried_and_does_not_stop_the_others() -> None:
    other = "outro@s.whatsapp.net"
    canal = _FailingCanal()
    store = _Store(
        [_message("a", stale=True), _message("b", stale=True, sender=other)],
        accounts={PHONE: _account(), other: _account()},
    )
    await _sweep(store, canal=canal).run()
    await _sweep(store, canal=canal).run()

    assert [destination for destination, _ in _sent(canal)] == [PHONE, other]


@pytest.mark.asyncio
async def test_notices_are_spaced(monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    async def fake_wait(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr("tehia.apps.worker.orphan_messages.aguardar_espacamento", fake_wait)
    other = "outro@s.whatsapp.net"
    store = _Store(
        [_message("a", stale=True), _message("b", stale=True, sender=other)],
        accounts={PHONE: _account(), other: _account()},
    )
    sweep = OrphanSweep(store, FakeFila(), FakeCanal(), Textos.carregar(), FakeRelogio(NOON), 2.0)
    await sweep.run()

    assert waits == [2.0, 2.0]
