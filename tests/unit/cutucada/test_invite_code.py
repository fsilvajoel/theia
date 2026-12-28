"""6.1: alfabeto e unicidade do código de convite."""

from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.invites import FakeInviteRepository

from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.dominio.code import (
    CODE_ALPHABET,
    CODE_LENGTH,
    generate_code,
    is_valid_code,
)
from tehia.shared.ids import UsuarioId

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


def test_alphabet_is_base32_without_ambiguous_chars() -> None:
    assert len(CODE_ALPHABET) == len(set(CODE_ALPHABET)) == 32
    assert not set(CODE_ALPHABET) & set("0O1I")


def test_generated_codes_have_length_alphabet_and_do_not_repeat() -> None:
    codes = [generate_code() for _ in range(2000)]
    assert all(len(code) == CODE_LENGTH and is_valid_code(code) for code in codes)
    # Sorteio real: uma repetição é rara, mas possível; um gerador preso repete quase tudo.
    assert len(set(codes)) >= len(codes) - 2


async def test_same_user_keeps_the_same_code() -> None:
    service = InviteService(FakeInviteRepository())
    user = UsuarioId(uuid4())
    assert await service.get_or_create_code(user, NOW) == await service.get_or_create_code(
        user, NOW
    )


async def test_collision_draws_another_code() -> None:
    chars = iter("A" * CODE_LENGTH + "A" * CODE_LENGTH + "B" * CODE_LENGTH)
    repository = FakeInviteRepository()
    service = InviteService(repository, choose=lambda _alphabet: next(chars))
    first = await service.get_or_create_code(UsuarioId(uuid4()), NOW)
    second = await service.get_or_create_code(UsuarioId(uuid4()), NOW)
    assert (first, second) == ("AAAAAA", "BBBBBB")


async def test_entry_is_attributed_once_and_never_to_oneself() -> None:
    repository = FakeInviteRepository()
    service = InviteService(repository)
    inviter, other, invited = UsuarioId(uuid4()), UsuarioId(uuid4()), UsuarioId(uuid4())
    code = await service.get_or_create_code(inviter, NOW)
    other_code = await service.get_or_create_code(other, NOW)

    assert not await service.record_entry(inviter, code, NOW)
    assert not await service.record_entry(invited, "ZZZZZZ", NOW)
    assert await service.record_entry(invited, code.lower(), NOW)
    assert not await service.record_entry(invited, other_code, NOW)
    assert repository.entries == {invited: inviter}
