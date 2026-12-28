"""Ligar, desligar e separar os avisos, com o repositório em memória."""

from datetime import date, timedelta
from typing import Final
from uuid import uuid4

import pytest
from tests.fakes.rooms import FakeNoticeRepository

from tehia.modulos.salas.casos_de_uso.notify import RoomNotices
from tehia.modulos.salas.dominio.notice import unsubscribe_token
from tehia.shared.assuntos import Topic
from tehia.shared.ids import UsuarioId

from .support import NOW, candidate

SECRET: Final = "s" * 32
BASE: Final = "https://tehia.test"


def _notices(repository: FakeNoticeRepository) -> RoomNotices:
    return RoomNotices(repository, SECRET)


async def test_vem_desligado_e_so_sai_para_quem_ligou() -> None:
    repository = FakeNoticeRepository()
    person = candidate()
    repository.due.append(person)
    notices = _notices(repository)

    assert await notices.is_on(person.user_id) is False
    assert await notices.claim_due(NOW, BASE) == []

    await notices.turn(person.user_id, True, NOW)

    assert await notices.is_on(person.user_id) is True
    assert len(await notices.claim_due(NOW, BASE)) == 1

    await notices.turn(person.user_id, False, NOW)

    assert await notices.is_on(person.user_id) is False


async def test_no_maximo_um_por_dia_mesmo_em_outro_desafio() -> None:
    repository = FakeNoticeRepository()
    first = candidate()
    second = candidate(user_id=first.user_id)
    repository.due.extend([first, second])
    notices = _notices(repository)
    await notices.turn(first.user_id, True, NOW)

    assert len(await notices.claim_due(NOW, BASE)) == 1
    assert await notices.claim_due(NOW, BASE) == []

    tomorrow = NOW + timedelta(days=1)
    repository.due[:] = [candidate(tomorrow, user_id=first.user_id)]

    assert len(await notices.claim_due(tomorrow, BASE)) == 1


async def test_o_dia_reservado_e_o_do_fuso_da_pessoa() -> None:
    repository = FakeNoticeRepository()
    # 23:00 de 28/12 em São Paulo já é 29/12 às 11:00 em Tóquio.
    now = NOW + timedelta(hours=13)
    person = candidate(now, timezone="Asia/Tokyo")
    repository.due.append(person)
    notices = _notices(repository)
    await notices.turn(person.user_id, True, now)

    await notices.claim_due(now, BASE)

    assert repository.sent == {(person.user_id, date(2026, 12, 29))}


async def test_quem_esta_fora_do_horario_nao_gasta_o_aviso_do_dia() -> None:
    repository = FakeNoticeRepository()
    person = candidate(remaining=timedelta(minutes=4))
    repository.due.append(person)
    notices = _notices(repository)
    await notices.turn(person.user_id, True, NOW)

    assert await notices.claim_due(NOW, BASE) == []
    assert repository.sent == set()


@pytest.mark.parametrize(
    ("topic", "words"),
    [
        (Topic.STUDY, "estudos"),
        (Topic.READING, "leitura"),
        (Topic.LANGUAGES, "idiomas"),
        (Topic.PROJECT, "projeto"),
        (Topic.CREATION, "criação"),
    ],
)
async def test_texto_do_aviso_nao_traz_apelido_nem_email(topic: Topic, words: str) -> None:
    repository = FakeNoticeRepository()
    person = candidate(topic=topic)
    repository.due.append(person)
    notices = _notices(repository)
    await notices.turn(person.user_id, True, NOW)

    (notice,) = await notices.claim_due(NOW, BASE)

    token = unsubscribe_token(SECRET, person.user_id)
    assert notice.to == "leo@exemplo.com"
    assert notice.subject == "Alguém começou um Bora junto"
    assert notice.body == (
        f"Alguém começou um Bora junto no seu desafio de {words}.\n\n"
        f"Abrir o desafio: {BASE}/desafios/{person.challenge.id}\n\n"
        f"Não quer mais este aviso? Desligue aqui: {BASE}/avisos/desligar#{token}\n"
    )


async def test_apaga_os_registros_com_mais_de_7_dias() -> None:
    repository = FakeNoticeRepository()
    user_id = UsuarioId(uuid4())
    repository.sent = {(user_id, date(2026, 12, 20)), (user_id, date(2026, 12, 21))}

    await _notices(repository).claim_due(NOW, BASE)

    assert repository.sent == {(user_id, date(2026, 12, 21))}


async def test_link_desliga_sem_login_e_repetir_vale() -> None:
    repository = FakeNoticeRepository()
    person = candidate()
    repository.due.append(person)
    notices = _notices(repository)
    await notices.turn(person.user_id, True, NOW)
    token = unsubscribe_token(SECRET, person.user_id)

    assert await notices.unsubscribe(token) is True
    assert await notices.unsubscribe(token) is True
    assert await notices.is_on(person.user_id) is False
    assert await notices.claim_due(NOW, BASE) == []


async def test_token_invalido_nao_desliga() -> None:
    repository = FakeNoticeRepository()
    user_id = UsuarioId(uuid4())
    notices = _notices(repository)
    await notices.turn(user_id, True, NOW)

    assert await notices.unsubscribe(unsubscribe_token("o" * 32, user_id)) is False
    assert await notices.is_on(user_id) is True
