"""Fase 2: bloqueio até o dia 8, top 5, cutucadas e entrada pelo link."""

from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.guilds import FakeGuildRepository

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking, GuildService
from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry, opening_date
from tehia.modulos.guildas.fluxos.guild import FluxoGuilda, ranking_message
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

PHONE = "5511988887777"


def _render(key: ChaveTexto, variables: object) -> str:
    result = Textos.carregar().renderizar(key, variables)  # type: ignore[arg-type]
    assert isinstance(result, Ok)
    return result.valor


def _context(user: UsuarioId, now: datetime) -> Contexto:
    profile = UsuarioContexto(user, "ativo", "America/Sao_Paulo", PHONE)
    return Contexto(usuario=profile, agora=now, id_entrada="m1", flags={})


async def _say(flow: FluxoGuilda, user: UsuarioId, text: str, now: datetime) -> list[Acao]:
    message = MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=PHONE,
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em=now.isoformat(),
    )
    result = await flow.iniciar(message, _context(user, now))
    assert isinstance(result, Ok)
    return result.valor


def _keys(actions: list[Acao]) -> list[str]:
    return [str(item.chave) for item in actions if isinstance(item, EnviarTexto)]


def test_opening_is_day_eight_of_the_class() -> None:
    assert opening_date(date(2027, 1, 2)) == date(2027, 1, 9)
    assert opening_date(None) == date(2027, 1, 9)
    assert opening_date(date(2027, 3, 1)) == date(2027, 3, 8)


@pytest.mark.parametrize(
    ("now", "block", "locked"),
    [
        (datetime(2027, 1, 4, 15, 0, tzinfo=UTC), "true", True),
        # 23h de 08/01 em São Paulo ainda é dia 7.
        (datetime(2027, 1, 9, 2, 0, tzinfo=UTC), "true", True),
        (datetime(2027, 1, 9, 3, 0, tzinfo=UTC), "true", False),
        (datetime(2026, 12, 17, 15, 0, tzinfo=UTC), "false", False),
    ],
)
async def test_guilds_locked_before_day_eight(now: datetime, block: str, locked: bool) -> None:
    repository = FakeGuildRepository()
    user = UsuarioId(uuid4())
    repository.nicknames[user] = "ana"
    config = FakeConfiguracao(valores={"guildas_bloqueio_dia8": block})
    flow = FluxoGuilda(GuildService(repository), config, _render)

    actions = await _say(flow, user, "criar guilda Firmes", now)

    assert _keys(actions) == (["guildas.abrem_dia_8"] if locked else ["guildas.criada"])
    assert bool(repository.guilds) is not locked


def test_ranking_text_has_top_five_and_own_position() -> None:
    entries = [RankingEntry(f"p{index}", 7 - index, 7.0 - index) for index in range(7)]
    ranking = GuildRanking(Guild(uuid4(), "Firmes", "ABCDEFG2", "t"), entries)

    lines = ranking_message(_render, ranking, "p6")["linhas"].split("\n")

    assert [line.split(".")[0] for line in lines[:6]] == ["1", "2", "3", "4", "5", "7"]
    assert lines[6] == "Sua posição: 7 de 7."
    assert "p5" not in "".join(lines)
    assert "ponto" not in "".join(lines)


async def test_guild_nudge_has_code_and_share_link() -> None:
    repository = FakeGuildRepository()
    user = UsuarioId(uuid4())
    repository.nicknames[user] = "ana"
    flow = FluxoGuilda(GuildService(repository), FakeConfiguracao(valores={}), _render)
    now = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)
    await _say(flow, user, "criar guilda Firmes", now)
    code = next(iter(repository.guilds.values())).code

    [ready] = await _say(flow, user, "cutucar guilda", now)

    assert isinstance(ready, EnviarTexto)
    assert f"ENTRAR {code}" in ready.variaveis["convite"]
    assert ready.variaveis["link"].startswith("https://wa.me/?text=")


async def test_after_signup_asks_nickname_then_keeps_the_code() -> None:
    config = FakeConfiguracao(valores={"guildas_ativas": "true"})
    flow = FluxoGuilda(GuildService(FakeGuildRepository()), config, _render)
    now = datetime(2027, 1, 10, 15, 0, tzinfo=UTC)

    actions = await flow.join_after_signup("ABCDEFG2", _context(UsuarioId(uuid4()), now))

    saved = actions[0]
    assert isinstance(saved, SalvarEstado)
    assert saved.dados == {"acao": "join", "argumento": "ABCDEFG2"}
    assert _keys(actions) == ["guildas.pedir_apelido"]
