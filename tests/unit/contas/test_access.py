"""E-mail, destino após entrar e ``AccessService`` sobre o repositório em memória."""

from datetime import UTC, datetime, timedelta

import pytest
from tests.fakes.accounts import FakeAccessRepository

from tehia.modulos.contas.casos_de_uso.access import AccessService
from tehia.modulos.contas.dominio.access import WebSession, normalize_email, safe_next_path

EMAIL = "ana@exemplo.com"
SIGNING_KEY = "segredo-ficticio-dos-testes-de-contas"
NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
UUID_PATH = "/desafios/0b6f7c1e-4a2d-4f3b-9c8a-1d2e3f4a5b6c"


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        (" Ana@Exemplo.com ", EMAIL),
        ("ANA@EXEMPLO.COM", EMAIL),
        ("a" * 248 + "@x.com", "a" * 248 + "@x.com"),
        ("a" * 249 + "@x.com", None),
        ("  " + "a" * 248 + "@x.com  ", "a" * 248 + "@x.com"),
        ("ana", None),
        ("a@b", None),
        ("@exemplo.com", None),
        ("ana@@exemplo.com", None),
        ("ana@exemplo..com", None),
        ("ana maria@exemplo.com", None),
        ("ana@exemplo.com\nBcc: x@y.com", None),
        ("ana\r@exemplo.com", None),
        ("ana\x00@exemplo.com", None),
        ("ana,bia@exemplo.com", None),
    ],
)
def test_normalize_email(typed: str, expected: str | None) -> None:
    """Sem espaços nas pontas e em minúsculas, até 254 caracteres; inválido é ``None``."""
    assert normalize_email(typed) == expected


@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/espaco",
        "/conta",
        "/jogo",
        "/ajuda",
        "/desafios/novo",
        f"{UUID_PATH}/sala",
        UUID_PATH,
        "/convite/" + "a" * 22,
        "/convite/" + "A-_9" * 16,
    ],
)
def test_safe_next_path_keeps_known_internal_paths(path: str) -> None:
    """Os destinos da lista passam sem alteração."""
    assert safe_next_path(path) == path


@pytest.mark.parametrize(
    "path",
    [
        None,
        "",
        "https://mal.com",
        "https://mal.com/conta",
        "javascript:alert(1)",
        "//mal.com",
        "//conta",
        "/\\mal.com",
        "\\\\mal.com",
        "/conta\\..",
        "/conta?next=https://mal.com",
        UUID_PATH + "?x=1",
        "/conta#x",
        "/conta\n",
        "/conta/outra",
        "/jogo/",
        "/jogo?x=1",
        "/desafios/123",
        "/desafios/123/sala",
        f"{UUID_PATH}/sala/",
        f"{UUID_PATH}/outra",
        "/desafios/../conta",
        "/convite/" + "a" * 21,
        "/convite/" + "a" * 65,
    ],
)
def test_safe_next_path_sends_everything_else_home(path: str | None) -> None:
    """Destino externo, barra dupla ou invertida, query e caminho desconhecido viram ``/``."""
    assert safe_next_path(path) == "/"


def _service() -> AccessService:
    return AccessService(FakeAccessRepository(), SIGNING_KEY)


async def _link(service: AccessService, email: str = EMAIL, now: datetime = NOW) -> str:
    token = await service.request_link(email, now)
    assert token is not None
    return token


async def _enter(service: AccessService, email: str, now: datetime) -> tuple[str, WebSession]:
    session_token = await service.confirm(await _link(service, email, now), now)
    assert session_token is not None
    session = await service.session(session_token, now)
    assert session is not None
    return session_token, session


async def test_same_email_typed_differently_is_one_account() -> None:
    """Maiúsculas e espaços não criam outra conta."""
    service = _service()
    _, first = await _enter(service, "Ana@Exemplo.com", NOW)
    _, second = await _enter(service, " ana@exemplo.com ", NOW + timedelta(minutes=2))
    assert first.user_id == second.user_id
    assert await service.email_of(first.user_id) == EMAIL


async def test_invalid_email_gets_no_link() -> None:
    """E-mail inválido não gera token nem grava nada."""
    repository = FakeAccessRepository()
    service = AccessService(repository, SIGNING_KEY)
    assert await service.request_link("ana@exemplo.com\nBcc: x@y.com", NOW) is None
    assert repository.links == {}


async def test_link_is_single_use() -> None:
    """O link gasto não abre outra sessão."""
    service = _service()
    token = await _link(service)
    assert await service.confirm(token, NOW) is not None
    assert await service.confirm(token, NOW) is None


@pytest.mark.parametrize(
    ("age", "accepted"),
    [(timedelta(minutes=15, seconds=-1), True), (timedelta(minutes=15), False)],
)
async def test_link_expires_at_exactly_15_minutes(age: timedelta, accepted: bool) -> None:
    """Um segundo antes ainda entra; no minuto 15 não."""
    service = _service()
    token = await _link(service)
    assert (await service.confirm(token, NOW + age) is not None) is accepted


async def test_resend_is_refused_at_59_seconds_and_keeps_the_link() -> None:
    """Dentro da espera não sai token novo e o anterior continua valendo."""
    service = _service()
    first = await _link(service)
    assert await service.request_link(EMAIL, NOW + timedelta(seconds=59)) is None
    assert await service.confirm(first, NOW + timedelta(seconds=59)) is not None


async def test_resend_at_60_seconds_replaces_the_previous_link() -> None:
    """Passados 60 s sai outro link e o antigo deixa de valer."""
    service = _service()
    first = await _link(service)
    later = NOW + timedelta(seconds=60)
    second = await _link(service, now=later)
    assert second != first
    assert await service.confirm(first, later) is None
    assert await service.confirm(second, later) is not None


async def test_session_lasts_30_days() -> None:
    """Vale até um segundo antes dos 30 dias; no instante exato, não."""
    service = _service()
    token, _ = await _enter(service, EMAIL, NOW)
    assert await service.session(token, NOW + timedelta(days=30, seconds=-1)) is not None
    assert await service.session(token, NOW + timedelta(days=30)) is None


async def test_sign_out_revokes_only_that_device() -> None:
    """Sair num aparelho mantém o outro."""
    service = _service()
    phone, _ = await _enter(service, EMAIL, NOW)
    laptop, _ = await _enter(service, EMAIL, NOW + timedelta(minutes=2))
    later = NOW + timedelta(minutes=3)
    await service.sign_out(phone)
    assert await service.session(phone, later) is None
    assert await service.session(laptop, later) is not None


async def test_sign_out_everywhere_revokes_every_device_of_that_person_only() -> None:
    """Todas as sessões da pessoa caem; a de outra pessoa fica."""
    service = _service()
    phone, ana = await _enter(service, EMAIL, NOW)
    laptop, _ = await _enter(service, EMAIL, NOW + timedelta(minutes=2))
    other, _ = await _enter(service, "bia@exemplo.com", NOW)
    later = NOW + timedelta(minutes=3)
    await service.sign_out_everywhere(ana.user_id)
    assert await service.session(phone, later) is None
    assert await service.session(laptop, later) is None
    assert await service.session(other, later) is not None
