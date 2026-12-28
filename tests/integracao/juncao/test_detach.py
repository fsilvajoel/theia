"""Desligar o WhatsApp: a conta volta a ser da web sem perder dados."""

from uuid import uuid4

import pytest

from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.shared.ids import UsuarioId
from tests.integracao.juncao.support import NOW, Database

pytestmark = pytest.mark.integracao


async def _pending_message(db: Database, sender: str) -> str:
    external = uuid4().hex
    await db.run(
        "INSERT INTO mensagens_recebidas VALUES ('whatsapp', :id, :now)", id=external, now=NOW
    )
    await db.run(
        "INSERT INTO mensagens_pendentes (canal, id_externo, remetente, tipo, texto) "
        "VALUES ('whatsapp', :id, :sender, 'texto', 'oi')",
        id=external,
        sender=sender,
    )
    return external


async def test_detach_keeps_the_account_and_drops_the_channel(db: Database) -> None:
    phone = uuid4().hex
    user = await db.account(phone=phone, status="pausado")
    other = await db.account(phone=uuid4().hex)
    for account, peer in ((user, other), (other, user)):
        if account == user:
            await db.everything(account, peer)
        else:
            await db.personal(account)
    await db.run(
        "INSERT INTO whatsapp_link_codes VALUES (:u, :digest, 'waiting_web', :phone, :now)",
        u=other,
        digest=uuid4().hex,
        phone=user,
        now=NOW,
    )
    pending = await _pending_message(db, phone)
    foreign = await _pending_message(db, "outro")
    reminder = await db.job(user)
    running = await db.job(user, status="doing")
    totals = await db.totals(user)
    active = await db.active_days(user)
    before = await db.references(user)

    assert await SqlAccountMerge(db.session).detach_phone(UsuarioId(user))

    (row,) = await db.rows(
        "SELECT canal, telefone, horario_checkin, status FROM usuarios WHERE id = :u", u=user
    )
    assert row == ("web", None, None, "pausado")
    assert await db.totals(user) == totals
    assert await db.active_days(user) == active
    gone = {
        ("estado_conversa", "usuario_id"),
        ("perguntas", "usuario_id"),
        ("acoes_desfazer", "usuario_id"),
        ("muse_links", "user_id"),
        ("muse_link_codes", "user_id"),
        ("whatsapp_link_codes", "user_id"),
        ("whatsapp_link_codes", "phone_user_id"),
        ("procrastinate_jobs", "args"),
    }
    after = await db.references(user)
    assert after == {
        column: (1 if column == ("procrastinate_jobs", "args") else 0) if column in gone else count
        for column, count in before.items()
    }
    assert await db.rows(
        "SELECT id FROM procrastinate_jobs WHERE id = ANY(:ids)", ids=[reminder, running]
    ) == [(running,)]
    assert await db.rows(
        "SELECT id_externo FROM mensagens_pendentes WHERE id_externo IN (:a, :b)",
        a=pending,
        b=foreign,
    ) == [(foreign,)]
    assert (await db.references(other))["estado_conversa", "usuario_id"] == 1


async def test_detach_without_phone_changes_nothing(db: Database) -> None:
    user = await db.account()
    await db.personal(user)
    before = await db.references(user)
    merger = SqlAccountMerge(db.session)

    assert not await merger.detach_phone(UsuarioId(user))
    assert not await merger.detach_phone(UsuarioId(uuid4()))
    assert await db.references(user) == before
