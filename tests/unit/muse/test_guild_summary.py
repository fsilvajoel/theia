"""Resumo de guilda do conector: só dados da própria pessoa, com flag e abertura."""

from datetime import UTC, date, datetime
from uuid import uuid4

from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.guilds import FakeGuildRepository

from tehia.apps.api.muse.contracts import GuildsOutput, GuildsStatus, MuseUser
from tehia.apps.api.muse.gamification import summarize_guilds
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.guildas.dominio.guild import Guild, RankingEntry
from tehia.shared.ids import UsuarioId

AGORA = datetime(2027, 1, 20, 15, 0, tzinfo=UTC)
USUARIO = UsuarioId(uuid4())
OUTRA = UsuarioId(uuid4())
PESSOA = MuseUser(USUARIO, "America/Sao_Paulo")
GUILDA = Guild(uuid4(), "Firmes 2027", "ABC234", "token-secreto-da-pagina")


class _Repository(FakeGuildRepository):
    """O fake não calcula ranking: entrega as linhas prontas."""

    async def ranking(self, guild_id: object, since: str, until: str) -> list[RankingEntry]:
        return [RankingEntry("apelido_alheio", 6, 6.0), RankingEntry("eu_mesma", 3, 3.5)]


def _repository(member: bool = True) -> _Repository:
    repository = _Repository()
    repository.guilds[GUILDA.id] = GUILDA
    repository.members[GUILDA.id] = [OUTRA, USUARIO] if member else [OUTRA]
    repository.nicknames = {USUARIO: "eu_mesma", OUTRA: "apelido_alheio"}
    repository.class_starts[USUARIO] = date(2027, 1, 2)
    return repository


async def _resumo(
    repository: _Repository, flags: dict[str, str], agora: datetime = AGORA
) -> GuildsOutput:
    return await summarize_guilds(
        GuildService(repository),
        FakeConfiguracao(valores=flags),
        Textos.carregar(),
        FakeRelogio(agora),
        PESSOA,
    )


_LIGADA = {"guildas_ativas": "true"}


async def test_resumo_so_com_dados_da_propria_pessoa() -> None:
    saida = await _resumo(_repository(), _LIGADA)

    assert saida.status is GuildsStatus.AVAILABLE
    (guilda,) = saida.guilds
    assert guilda.model_dump() == {
        "name": "Firmes 2027",
        "members": 2,
        "position": 2,
        "days_on_goal": 3,
        "percent": 50,
    }
    texto = saida.model_dump_json()
    for proibido in ("apelido_alheio", "eu_mesma", "ABC234", "token-secreto", "http", "/g/"):
        assert proibido not in texto
    assert "Firmes" not in saida.message


async def test_flag_desligada() -> None:
    saida = await _resumo(_repository(), {})

    assert saida.status is GuildsStatus.DISABLED
    assert saida.guilds == ()


async def test_antes_do_dia_8_e_com_bloqueio_desligado() -> None:
    cedo = datetime(2027, 1, 5, 15, 0, tzinfo=UTC)

    fechada = await _resumo(_repository(), _LIGADA, cedo)
    liberada = await _resumo(_repository(), {**_LIGADA, "guildas_bloqueio_dia8": "false"}, cedo)

    assert fechada.status is GuildsStatus.NOT_OPEN_YET
    assert "09/01" in fechada.message
    assert liberada.status is GuildsStatus.AVAILABLE


async def test_sem_guilda() -> None:
    saida = await _resumo(_repository(member=False), _LIGADA)

    assert saida.status is GuildsStatus.NO_GUILD
    assert saida.guilds == ()
