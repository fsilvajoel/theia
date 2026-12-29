from collections.abc import Sequence
from dataclasses import dataclass

import pytest
from tests.fakes.fake_fila import FakeFila

from tehia.apps.worker.orphan_messages import OrphanMessage, OrphanSweep
from tehia.shared.portas.fila import ErroFila, chave_lock_conversa


@dataclass
class _Store:
    messages: list[OrphanMessage]

    async def orphans(self) -> Sequence[OrphanMessage]:
        return self.messages


def _message(message_id: str, *, stale: bool = False) -> OrphanMessage:
    return OrphanMessage("evolution", message_id, "teste@s.whatsapp.net", stale)


@pytest.mark.asyncio
async def test_requeues_in_order_with_webhook_keys_and_skips_stale() -> None:
    queue = FakeFila()
    await OrphanSweep(
        _Store([_message("old", stale=True), _message("a"), _message("b")]), queue
    ).run()

    assert [(kwargs, key) for _, kwargs, key in queue.enfileiradas] == [
        ({"mensagem_id": "a"}, "evolution:a"),
        ({"mensagem_id": "b"}, "evolution:b"),
    ]
    assert queue.locks == [chave_lock_conversa("evolution", "teste@s.whatsapp.net")] * 2


@pytest.mark.asyncio
async def test_job_already_queued_is_not_an_error() -> None:
    queue = FakeFila(enfileirar_erro=ErroFila(codigo="fila.ja_enfileirado", mensagem="ja existe"))
    await OrphanSweep(_Store([_message("a")]), queue).run()


@pytest.mark.asyncio
async def test_queue_failure_fails_the_round() -> None:
    queue = FakeFila(
        enfileirar_erro=ErroFila(codigo="fila.falha_enfileirar", mensagem="falha ao enfileirar")
    )
    with pytest.raises(RuntimeError, match="fila.falha_enfileirar"):
        await OrphanSweep(_Store([_message("a")]), queue).run()
