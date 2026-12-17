"""Fluxo de guilda: apelido, criar, entrar, limites, sair e ranking."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.guilds import FakeGuildRepository

from tehia.modulos.conversa.app.etapa_comando import EtapaComando
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.fluxos.guild import FluxoGuilda
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

NOW = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)
PHONE = "5511988887777"


def _context(user: UsuarioId, status: StatusUsuario = "ativo") -> Contexto:
    profile = UsuarioContexto(user, status, "America/Sao_Paulo", PHONE)
    return Contexto(usuario=profile, agora=NOW, id_entrada="m1", flags={})


def _message(text: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=PHONE,
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em=NOW.isoformat(),
    )


def _render(key: ChaveTexto, variables: object) -> str:
    result = Textos.carregar().renderizar(key, variables)  # type: ignore[arg-type]
    assert isinstance(result, Ok)
    return result.valor


class _Scene:
    def __init__(self, **config: str) -> None:
        self.repository = FakeGuildRepository()
        self.flow = FluxoGuilda(
            GuildService(self.repository), FakeConfiguracao(valores=config), _render
        )

    async def say(self, user: UsuarioId, text: str) -> list[Acao]:
        result = await self.flow.iniciar(_message(text), _context(user))
        assert isinstance(result, Ok)
        return result.valor

    async def answer(self, user: UsuarioId, saved: SalvarEstado, text: str) -> list[Acao]:
        state = EstadoConversa(user, saved.fluxo, saved.passo, saved.dados, NOW, NOW)
        result = await self.flow.tratar(_message(text), state, _context(user))
        assert isinstance(result, Ok)
        return result.valor

    async def create(self, user: UsuarioId, name: str) -> str:
        self.repository.nicknames.setdefault(user, f"u{len(self.repository.nicknames):03d}")
        await self.say(user, f"criar guilda {name}")
        return list(self.repository.guilds.values())[-1].code


def _user() -> UsuarioId:
    return UsuarioId(uuid4())


def _keys(actions: list[Acao]) -> list[str]:
    return [str(item.chave) for item in actions if isinstance(item, EnviarTexto)]


async def test_first_guild_asks_nickname_and_suggests_variation() -> None:
    scene = _Scene(numero_tehia="5511900000000", url_publica="https://exemplo.test")
    other, user = _user(), _user()
    scene.repository.nicknames[other] = "Ana"
    first = await scene.say(user, "criar guilda Firmes 2027")
    saved = first[0]
    assert isinstance(saved, SalvarEstado)
    assert _keys(first) == ["guildas.pedir_apelido"]

    assert _keys(await scene.answer(user, saved, "11988887777")) == ["guildas.apelido_invalido"]
    assert _keys(await scene.answer(user, saved, "ana")) == ["guildas.apelido_ocupado"]

    done = await scene.answer(user, saved, "bia")
    assert isinstance(done[0], LimparEstado)
    assert _keys(done) == ["guildas.criada", "guildas.pagina_link"]
    guild = next(iter(scene.repository.guilds.values()))
    created, page = (item for item in done if isinstance(item, EnviarTexto))
    assert guild.code in created.variaveis["convite"] + created.variaveis["codigo"]
    assert page.variaveis["link"] == f"https://exemplo.test/g/{guild.token}"
    assert len(guild.token) >= 22


async def test_without_base_url_there_is_no_page_link() -> None:
    scene = _Scene()
    user = _user()
    scene.repository.nicknames[user] = "ana"
    assert _keys(await scene.say(user, "criar guilda Firmes")) == ["guildas.criada"]
    assert _keys(await scene.say(user, "ranking")) == ["guildas.ranking"]


async def test_join_limits_and_leave() -> None:
    scene = _Scene()
    owner = _user()
    code = await scene.create(owner, "Firmes")
    for index in range(29):
        member = _user()
        scene.repository.nicknames[member] = f"m{index:03d}"
        assert _keys(await scene.say(member, f"entrar {code}")) == ["guildas.entrou"]
    assert _keys(await scene.say(owner, f"entrar {code}")) == ["guildas.ja_participa"]
    late = _user()
    scene.repository.nicknames[late] = "late"
    assert _keys(await scene.say(late, f"entrar {code}")) == ["guildas.cheia"]
    assert _keys(await scene.say(late, "entrar ZZZZZZZ9")) == ["guildas.codigo_desconhecido"]

    await scene.create(owner, "Segunda")
    third = await scene.create(owner, "Terceira")
    assert _keys(await scene.say(owner, "criar guilda Quarta")) == ["guildas.limite_pessoa"]
    assert _keys(await scene.say(owner, "sair")) == ["guildas.qual_sair"]
    assert _keys(await scene.say(owner, f"sair {third}")) == ["guildas.saiu"]
    assert len(scene.repository.guilds) == 2  # sem ninguém, a guilda some
    assert _keys(await scene.say(_user(), "sair")) == ["guildas.sem_guilda"]


async def test_cancel_at_nickname() -> None:
    scene = _Scene()
    user = _user()
    saved = (await scene.say(user, "criar guilda Firmes"))[0]
    assert isinstance(saved, SalvarEstado)
    assert _keys(await scene.answer(user, saved, "cancelar")) == ["guildas.cancelado"]
    assert not scene.repository.guilds


@pytest.mark.parametrize(
    ("enabled", "status", "text", "routed"),
    [
        ("true", "ativo", "ranking", True),
        ("true", "ativo", "entrar ABCDEFG2", True),
        ("true", "novo", "entrar ABCDEFG2", False),
        ("true", "ativo", "entrar ABC234", False),
        ("false", "ativo", "ranking", False),
    ],
)
async def test_command_needs_flag_and_registration(
    enabled: str, status: StatusUsuario, text: str, routed: bool
) -> None:
    scene = _Scene()
    stage = EtapaComando(
        RegistroFluxos([scene.flow]), FakeConfiguracao(valores={"guildas_ativas": enabled})
    )
    decision = await stage.aplicar(_message(text), None, _context(_user(), status))
    assert (decision is not None) is routed
