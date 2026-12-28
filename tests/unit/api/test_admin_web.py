"""Área administrativa do portal: desligada por padrão, lista de contas, TOTP e auditoria."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Final

import pytest
from fastapi.testclient import TestClient
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.adaptadores.configuracao.armazenamento import ValorConfiguracao
from tehia.adaptadores.configuracao.auditoria import (
    FALHAS_POR_JANELA,
    Alteracao,
    ConferirCodigo,
    ResultadoMfa,
)
from tehia.adaptadores.configuracao.parametros import Ritmo
from tehia.adaptadores.configuracao.web import admin_config
from tehia.adaptadores.openrouter.estado import EstadoModelo
from tehia.apps.api import composicao
from tehia.apps.api.web.admin_mfa import DURACAO_ADMIN, codigo_totp, conferir_totp
from tehia.apps.api.web.rotas_admin import AdminWeb
from tehia.settings import Settings

from .test_web_access import BASE, World, register

OWNER: Final = "dona@example.com"
OTHER: Final = "outra@example.com"
PASSWORD: Final = "senha-de-teste"  # noqa: S105
# "12345678901234567890" em base32: a chave dos vetores do RFC 6238.
SECRET: Final = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # noqa: S105
KEY: Final = b"12345678901234567890"
AGORA: Final = datetime(2027, 1, 2, tzinfo=UTC)


class _Store:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self.writes: list[tuple[str, str | None, str]] = []

    def ler(self, chave: str) -> ValorConfiguracao | None:
        value = self.data.get(chave)
        return None if value is None else ValorConfiguracao(value, AGORA)

    def gravar(self, chave: str, valor: str, *, autor: str = "") -> ValorConfiguracao:
        self.writes.append((chave, valor, autor))
        self.data[chave] = valor
        return ValorConfiguracao(valor, AGORA)

    def remover(self, chave: str, *, autor: str) -> None:
        self.writes.append((chave, None, autor))
        self.data.pop(chave, None)


class _States:
    def registrar_sucesso(self, modelo: str, em: datetime) -> None: ...

    def registrar_erro(self, modelo: str, codigo: str, em: datetime) -> None: ...

    def listar(self) -> list[EstadoModelo]:
        return [EstadoModelo("a/um", None, "http_402", AGORA)]


class _Audit:
    def __init__(self) -> None:
        self.failures = 0
        self.used = 0

    def tentar_mfa(self, autor: str, agora: datetime, conferir: ConferirCodigo) -> ResultadoMfa:
        if self.failures >= FALHAS_POR_JANELA:
            return ResultadoMfa.BLOQUEADO
        counter = conferir(self.used)
        if counter is None:
            self.failures += 1
            return ResultadoMfa.INVALIDO
        self.used = counter
        return ResultadoMfa.OK

    def alteracoes(self, limite: int) -> list[Alteracao]:
        return [Alteracao(AGORA, OWNER, "ia.cadeia_modelos", None, '["a/um"]')]


class _Area:
    def __init__(self, **env: object) -> None:
        self.world = World()
        self.store = _Store()
        self.audit = _Audit()
        settings = _settings(**env)
        owners = admin_config(settings)
        admin = (
            None
            if owners is None
            else AdminWeb(
                config=owners,
                armazenamento=self.store,
                estado=_States(),
                auditoria=self.audit,
                ritmo_padrao=Ritmo(1000, 2000),
                padroes={"captura.ia_limite_diario": "20"}.get,
                catalogo=lambda: {"a/um"},
            )
        )
        app = composicao.criar_app(
            settings=settings,
            fila=FakeFila(),
            mensagens=FakeMensagensRecebidas(),
            web=self.world.dependencies(),
            admin_web=admin,
        )
        self.client = TestClient(app, base_url=BASE, headers={"Origin": BASE})

    def sign_in(self, email: str = OWNER) -> None:
        """Entra pelo link de e-mail ou, para a dona, pela senha fixa."""
        body = {"email": email, "password": PASSWORD}
        assert self.client.post("/api/entrar/senha", json=body).status_code == 204
        assert register(self.client).status_code == 204

    def code(self) -> str:
        return codigo_totp(KEY, int(self.world.clock.agora().timestamp()) // 30)

    def elevate(self) -> None:
        assert self.client.post("/api/admin/mfa", json={"codigo": self.code()}).status_code == 204


def _settings(**env: object) -> Settings:
    values: dict[str, object] = {
        "DATABASE_URL": "postgresql+psycopg://localhost:5432/tehia",
        "EVOLUTION_API_KEY": "x",
        "WEBHOOK_APIKEY": "x",
        "CHAVE_MESTRA": "x",
        "WEB_ATIVA": True,
        "WEB_URL_BASE": BASE,
        "WEB_SEGREDO": "s" * 32,
        "LOGIN_FIXO_EMAIL": OWNER,
        "LOGIN_FIXO_SENHA": PASSWORD,
        "ADMIN_WEB_EMAILS": f" {OWNER.upper()} ,",
        "ADMIN_TOTP_SECRET": SECRET,
    }
    values.update(env)
    return Settings.model_validate(values)


@pytest.fixture
def area() -> Iterator[_Area]:
    built = _Area()
    with built.client:
        yield built


ROUTES: Final = [
    ("GET", "/api/admin/sessao"),
    ("GET", "/api/admin/painel"),
    ("POST", "/api/admin/mfa"),
    ("POST", "/api/admin/sair"),
    ("POST", "/api/admin/cadeia"),
    ("POST", "/api/admin/ritmo"),
    ("POST", "/api/admin/parametro"),
    ("DELETE", "/api/admin/valor/ia.cadeia_modelos"),
]
BODIES: Final = {
    "/api/admin/mfa": {"codigo": "000000"},
    "/api/admin/cadeia": {"modelos": ["a/um"]},
    "/api/admin/ritmo": {"min_ms": 0, "max_ms": 0},
    "/api/admin/parametro": {"chave": "captura.ia_limite_diario", "valor": 1},
}


def _call(client: TestClient, method: str, path: str) -> int:
    headers = {"Content-Type": "application/json"}
    body = BODIES.get(path)
    return client.request(method, path, json=body, headers=headers).status_code


@pytest.mark.parametrize(
    "env",
    [
        {"ADMIN_WEB_EMAILS": ""},
        {"ADMIN_TOTP_SECRET": ""},
        {"ADMIN_WEB_EMAILS": " , "},
        {"ADMIN_TOTP_SECRET": "curto"},
        {"ADMIN_TOTP_SECRET": "não é base32 !!!"},
    ],
)
def test_disabled_without_valid_variables(env: dict[str, object]) -> None:
    built = _Area(**env)
    with built.client:
        built.sign_in()
        assert [_call(built.client, m, p) for m, p in ROUTES] == [404] * len(ROUTES)


def test_anonymous_sees_nothing(area: _Area) -> None:
    assert [_call(area.client, m, p) for m, p in ROUTES] == [404] * len(ROUTES)


def test_account_outside_the_list_sees_nothing() -> None:
    built = _Area(ADMIN_WEB_EMAILS=OTHER)
    with built.client:
        built.sign_in()
        assert [_call(built.client, m, p) for m, p in ROUTES] == [404] * len(ROUTES)
    assert not built.store.writes


def test_fixed_password_session_is_not_admin_without_totp(area: _Area) -> None:
    area.sign_in()
    assert area.client.get("/api/admin/sessao").json() == {"elevada": False}
    refused = [_call(area.client, m, p) for m, p in ROUTES if p.split("/")[3] not in OPEN]
    assert refused == [403] * len(refused)
    assert not area.store.writes


OPEN: Final = ("sessao", "mfa", "sair")


def test_wrong_code_is_refused_and_attempts_are_limited(area: _Area) -> None:
    area.sign_in()
    for _ in range(FALHAS_POR_JANELA):
        refused = area.client.post("/api/admin/mfa", json={"codigo": "abcdef"})
        assert refused.status_code == 401
        assert "set-cookie" not in refused.headers
    assert area.client.post("/api/admin/mfa", json={"codigo": area.code()}).status_code == 429


def test_code_cannot_be_reused(area: _Area) -> None:
    area.sign_in()
    code = area.code()
    assert area.client.post("/api/admin/mfa", json={"codigo": code}).status_code == 204
    assert area.client.post("/api/admin/mfa", json={"codigo": code}).status_code == 401


def test_elevation_is_short_and_strict(area: _Area) -> None:
    area.sign_in()
    response = area.client.post("/api/admin/mfa", json={"codigo": area.code()})
    cookie = response.headers["set-cookie"].lower()
    assert cookie.startswith("__host-tehia_admin=")
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=strict" in cookie
    assert area.client.get("/api/admin/painel").status_code == 200
    clock = area.world.clock
    clock.definir(clock.agora() + DURACAO_ADMIN + timedelta(seconds=1))
    assert area.client.get("/api/admin/painel").status_code == 403


def test_leaving_the_area_and_signing_in_again_drop_the_elevation(area: _Area) -> None:
    area.sign_in()
    area.elevate()
    stolen = area.client.cookies["__Host-tehia_admin"]
    assert area.client.post("/api/admin/sair", json={}).status_code == 204
    assert area.client.get("/api/admin/painel").status_code == 403
    area.client.post("/api/entrar/senha", json={"email": OWNER, "password": PASSWORD})
    area.client.cookies.set("__Host-tehia_admin", stolen)
    assert area.client.get("/api/admin/painel").status_code == 403


def test_writes_from_another_origin_are_refused(area: _Area) -> None:
    area.sign_in()
    area.elevate()
    response = area.client.post(
        "/api/admin/ritmo", json={"min_ms": 0, "max_ms": 0}, headers={"Origin": "https://x.test"}
    )
    assert response.status_code == 403
    assert not area.store.writes


def test_reads_and_changes_with_the_author(area: _Area) -> None:
    area.sign_in()
    area.elevate()
    client = area.client
    panel = client.get("/api/admin/painel").json()
    assert panel["cadeia"]["origem"] == "padrao"
    assert panel["ritmo"] == {
        "min_ms": 1000,
        "max_ms": 2000,
        "origem": "padrao",
        "limite_ms": 30000,
    }
    assert {p["chave"]: p["valor"] for p in panel["parametros"]} == {
        "captura.ia_limite_diario": 20,
        "lembrete.intervalo_reduzido_minutos": None,
        "lembrete.espacamento_recuperacao_minutos": None,
    }
    assert panel["modelos"][0]["ultimo_erro_codigo"] == "http_402"
    assert SECRET not in client.get("/api/admin/painel").text
    saved = client.post("/api/admin/cadeia", json={"modelos": ["a/um", "b/dois"]})
    assert saved.json()["avisos"] == ["O modelo b/dois não consta na lista pública da OpenRouter."]
    assert client.post("/api/admin/ritmo", json={"min_ms": 500, "max_ms": 900}).status_code == 204
    body = {"chave": "captura.ia_limite_diario", "valor": 7}
    assert client.post("/api/admin/parametro", json=body).status_code == 204
    changed = client.get("/api/admin/painel").json()
    assert changed["cadeia"]["modelos"] == ["a/um", "b/dois"]
    assert changed["ritmo"]["origem"] == "banco"
    assert client.request("DELETE", "/api/admin/valor/whatsapp.ritmo_resposta", json={}).is_success
    assert client.get("/api/admin/painel").json()["ritmo"]["origem"] == "padrao"
    assert [w[2] for w in area.store.writes] == [OWNER] * 4


@pytest.mark.parametrize(
    ("path", "body"),
    [
        ("/api/admin/cadeia", {"modelos": ["sem-barra"]}),
        ("/api/admin/ritmo", {"min_ms": 2, "max_ms": 1}),
        ("/api/admin/ritmo", {"min_ms": 0, "max_ms": 30001}),
        ("/api/admin/ritmo", {"min_ms": True, "max_ms": 1}),
        ("/api/admin/parametro", {"chave": "lembrete.intervalo_reduzido_minutos", "valor": 30}),
        ("/api/admin/parametro", {"chave": "crise.qualquer", "valor": 1}),
        ("/api/admin/parametro", {"chave": "OPENROUTER_API_KEY", "valor": 1}),
    ],
)
def test_invalid_values_are_refused(area: _Area, path: str, body: dict[str, object]) -> None:
    area.sign_in()
    area.elevate()
    assert area.client.post(path, json=body).status_code == 422
    assert not area.store.writes


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(59, "287082"), (1111111109, "081804"), (1234567890, "005924"), (2000000000, "279037")],
)
def test_totp_matches_rfc_6238(seconds: int, expected: str) -> None:
    assert codigo_totp(KEY, seconds // 30) == expected


def test_totp_accepts_one_step_of_clock_drift_only() -> None:
    now = datetime.fromtimestamp(3000, UTC)
    assert conferir_totp(KEY, codigo_totp(KEY, 99), now, 0) == 99
    assert conferir_totp(KEY, codigo_totp(KEY, 101), now, 0) == 101
    assert conferir_totp(KEY, codigo_totp(KEY, 98), now, 0) is None
    assert conferir_totp(KEY, codigo_totp(KEY, 100), now, 100) is None
