"""6.2: codificação dos links e textos sem menção a saúde."""

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from tests.fakes.invites import FakeInviteRepository

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.cutucada.dominio.links import entry_link, share_link
from tehia.modulos.cutucada.fluxos.cutucada import FluxoCutucada
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
NUMBER = "5511999990000"
HEALTH_WORDS = (
    "tdah",
    "déficit",
    "hiperativ",
    "diagnóstic",
    "remédio",
    "medica",
    "sintoma",
    "tratamento",
    "terapia",
    "saúde",
    "ansiedade",
    "humor",
)


class _Config:
    def __init__(self, number: str | None) -> None:
        self._number = number

    def get(self, chave: str) -> str | None:
        return self._number if chave == "numero_tehia" else None


def _render(chave: ChaveTexto, variaveis: object) -> str:
    assert isinstance(variaveis, dict)
    result = Textos.carregar().renderizar(chave, variaveis)
    assert isinstance(result, Ok)
    return result.valor


def _context() -> Contexto:
    user = UsuarioContexto(UsuarioId(uuid4()), "ativo", "America/Sao_Paulo", "5511888880000")
    return Contexto(usuario=user, agora=NOW, id_entrada="m1", flags={})


def _input() -> Entrada:
    return MensagemRecebida(
        canal="evolution",
        remetente="5511888880000",
        id_externo="m1",
        tipo="texto",
        texto="cutucar alguém",
        encaminhada=False,
        recebida_em=NOW.isoformat(),
    )


def test_entry_link_matches_the_design() -> None:
    assert entry_link(NUMBER, "ABC234") == f"https://wa.me/{NUMBER}?text=ENTRAR%20ABC234"


def test_share_link_encodes_the_whole_message() -> None:
    message = "Olá & tchau? " + entry_link(NUMBER, "ABC234")
    link = share_link(message)
    assert link.startswith("https://wa.me/?text=")
    assert " " not in link
    assert "&" not in link
    assert parse_qs(urlsplit(link).query) == {"text": [message]}


async def test_nudge_returns_ready_text_and_share_link() -> None:
    repository = FakeInviteRepository()
    flow = FluxoCutucada(InviteService(repository), _Config(NUMBER), _render)

    result = await flow.iniciar(_input(), _context())

    assert isinstance(result, Ok)
    [action] = result.valor
    assert isinstance(action, EnviarTexto)
    [code] = repository.codes
    assert entry_link(NUMBER, code) in action.variaveis["convite"]
    assert action.variaveis["link"] == share_link(str(action.variaveis["convite"]))
    text = _render(action.chave, dict(action.variaveis)).lower()
    assert not [word for word in HEALTH_WORDS if word in text]


async def test_without_tehia_number_no_link_is_produced() -> None:
    repository = FakeInviteRepository()
    flow = FluxoCutucada(InviteService(repository), _Config(None), _render)

    result = await flow.iniciar(_input(), _context())

    assert result == Ok([EnviarTexto(ChaveTexto("geral.em_breve"))])
    assert repository.codes == {}


def test_nudge_texts_do_not_mention_health() -> None:
    texts = Textos.carregar()
    for key in texts.chaves():
        if key.startswith("cutucada."):
            lowered = texts.textos[key].lower()
            assert not [word for word in HEALTH_WORDS if word in lowered], key
