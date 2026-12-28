"""MUSE e MUSE SAIR pelo motor de conversa, com fakes."""

import re
from dataclasses import replace
from datetime import timedelta

import pytest
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.muse import FakeMuseRepository
from tests.fakes.portas_worker import AGORA, portas_fake
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.apps.worker.composicao import Portas, montar_processador
from tehia.modulos.muse.dominio.credentials import (
    CONSENT_VERSION,
    LINK_CODE_ALPHABET,
    LINK_CODE_TTL,
    SCOPE_READ,
    digest,
)
from tehia.modulos.muse.providers.repository import Approval, AuthorizationRequest
from tehia.shared.conversa.contexto import StatusUsuario
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

_SECRET = "s" * 32
_PHONE = "5511988887777"
_CODE = re.compile(rf"Muse: ([{LINK_CODE_ALPHABET}]{{8}})\b")


class _Scenario:
    def __init__(self, *, enabled: bool = True) -> None:
        portas, self.canal, _, self.events = portas_fake()
        self.repo = FakeMuseRepository()
        self.portas: Portas = replace(
            portas,
            muse=self.repo,
            muse_secret=_SECRET if enabled else None,
            config=FakeConfiguracao({"muse_ativo": "true" if enabled else "false"}),
        )
        self.processor = montar_processador(self.portas)
        self.count = 0

    async def user(self, status: StatusUsuario = "ativo") -> UsuarioId:
        identity = self.portas.identidade
        assert isinstance(identity, FakeIdentidade)
        await identity.set_status("evolution", _PHONE, status, AGORA)
        user_id = (await identity.identificar("evolution", _PHONE, AGORA)).id
        self.repo.add_user(user_id)
        return user_id

    async def send(self, text: str) -> str:
        """Manda a mensagem e devolve o que saiu para a pessoa."""
        self.count += 1
        before = len(self.canal.mensagens_enviadas)
        result = await self.processor.executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=f"muse-{self.count}",
                remetente=_PHONE,
                tipo="texto",
                texto=text,
                encaminhada=False,
                recebida_em=AGORA.isoformat(),
            )
        )
        assert result == Ok(None)
        return "\n".join(message for _, message in self.canal.mensagens_enviadas[before:])


def _code(message: str) -> str:
    found = _CODE.search(message)
    assert found is not None, "a resposta não trouxe o código"
    return found.group(1)


async def _approve(repo: FakeMuseRepository, code: str) -> UsuarioId | None:
    request = AuthorizationRequest(
        request_digest="req",
        client_id="client",
        redirect_uri="https://muse.example/cb",
        redirect_uri_explicit=True,
        state=None,
        code_challenge="challenge",
        scopes=(SCOPE_READ,),
        resource="https://tehia.example/muse/mcp",
        expires_at=AGORA + timedelta(minutes=15),
    )
    await repo.save_request(request, AGORA)
    return await repo.approve(
        Approval(
            request_digest="req",
            link_code_digest=digest(_SECRET, code),
            authorization_code_digest="auth",
            authorization_code_expires_at=AGORA + timedelta(minutes=5),
            consent_version=CONSENT_VERSION,
            scopes=(SCOPE_READ,),
        ),
        AGORA,
    )


@pytest.mark.parametrize("status", ["ativo", "pausado"])
async def test_muse_replies_code_and_stores_only_hmac(status: StatusUsuario) -> None:
    scenario = _Scenario()
    user_id = await scenario.user(status)

    reply = await scenario.send("Muse!")

    code = _code(reply)
    assert "10 minutos" in reply
    assert "Não passe este código a ninguém" in reply
    stored = scenario.repo.link_codes[user_id]
    assert stored.digest == digest(_SECRET, code)
    assert stored.expires_at == AGORA + LINK_CODE_TTL


async def test_clear_code_lives_only_in_the_message() -> None:
    scenario = _Scenario()
    await scenario.user()

    code = _code(await scenario.send("MUSE"))

    state, record = scenario.portas.repositorio_estado, scenario.portas.registro
    assert isinstance(state, FakeRepositorioEstado)
    assert isinstance(record, FakeRegistroExecucao)
    for stored in (state, record, scenario.events, scenario.repo):
        assert code not in repr(vars(stored))


async def test_new_code_invalidates_previous() -> None:
    scenario = _Scenario()
    user_id = await scenario.user()
    first = _code(await scenario.send("MUSE"))
    second = _code(await scenario.send("muse"))

    assert await _approve(scenario.repo, first) is None
    assert await _approve(scenario.repo, second) == user_id


@pytest.mark.parametrize("status", ["novo", "em_cadastro"])
async def test_without_consent_no_code(status: StatusUsuario) -> None:
    scenario = _Scenario()
    await scenario.user(status)

    reply = await scenario.send("MUSE")

    assert _CODE.search(reply) is None
    assert scenario.repo.link_codes == {}


async def test_flag_off_muse_is_not_a_command() -> None:
    scenario = _Scenario(enabled=False)
    await scenario.user()

    reply = await scenario.send("MUSE")

    assert _CODE.search(reply) is None
    assert scenario.repo.link_codes == {}


@pytest.mark.parametrize("enabled", [True, False])
async def test_muse_sair_unlinks_even_when_disabled(enabled: bool) -> None:
    scenario = _Scenario(enabled=enabled)
    user_id = await scenario.user()
    await scenario.repo.replace_link_code(
        user_id, digest(_SECRET, "ABCDEFGH"), AGORA + LINK_CODE_TTL, AGORA
    )
    assert await _approve(scenario.repo, "ABCDEFGH") == user_id
    await scenario.repo.replace_link_code(user_id, "pending", AGORA + LINK_CODE_TTL, AGORA)

    reply = await scenario.send("Muse sair")

    assert "desliguei o Muse" in reply
    assert scenario.repo.links == {}
    assert scenario.repo.link_codes == {}
    assert scenario.repo.authorization_codes == {}


async def test_muse_sair_without_link_drops_pending_code() -> None:
    scenario = _Scenario()
    await scenario.user()
    code = _code(await scenario.send("MUSE"))

    reply = await scenario.send("MUSE SAIR")

    assert "Não há Muse ligado" in reply
    assert await _approve(scenario.repo, code) is None
