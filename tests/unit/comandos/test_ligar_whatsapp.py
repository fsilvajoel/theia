"""``LIGAR <código>``: reconhecimento da mensagem e respostas do fluxo."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.whatsapp_link import FakePhoneSide

from tehia.modulos.comandos.fluxos.ligar_whatsapp import FluxoLigarWhatsapp
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Perguntar
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.whatsapp_link import parse_link_command
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.whatsapp_link import ClaimStatus
from tehia.shared.resultado import Ok

NOW = datetime(2026, 12, 12, 12, tzinfo=UTC)
ME = UsuarioId(uuid4())


@pytest.mark.parametrize(
    "text",
    ["LIGAR ABCD2345", "ligar abcd2345", "  Ligar ABCD-2345  ", "ligar   abcd-2345"],
)
def test_comando_no_formato_exato(text: str) -> None:
    assert parse_link_command(text) == "ABCD2345"


@pytest.mark.parametrize(
    "text",
    [
        "ligar dentista",
        "ligar dentista.",
        "ligar para a Ana às 15h",
        "LIGAR 12345678",
        "LIGAR 23456789",
        "ligar ABCDEFGH",
        "LIGAR ABCD234",
        "LIGAR ABCD23456",
        "LIGAR ABCD2340",
        "LIGAR ABCD234O",
        "LIGAR AB-CD2345",
        "LIGAR ABCD2345 hoje",
        "LIGAR ABCD2345 👍",
        "preciso LIGAR ABCD2345",
        "LIGARABCD2345",
        "LIGAR\nABCD2345",
        "ligar ſala2345",
        "ABCD2345",
    ],
)
def test_o_resto_continua_sendo_tarefa(text: str) -> None:
    assert parse_link_command(text) is None


def _context() -> Contexto:
    user = UsuarioContexto(id=ME, status="novo", fuso="America/Sao_Paulo", destino="x")
    return Contexto(usuario=user, agora=NOW, id_entrada="m1", flags={})


def _message(text: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente="x",
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em=NOW.isoformat(),
    )


async def _run(side: FakePhoneSide, entry: Entrada) -> list[Acao]:
    result = await FluxoLigarWhatsapp(side).iniciar(entry, _context())
    assert isinstance(result, Ok)
    return result.valor


async def test_passa_so_o_codigo_e_so_pergunta() -> None:
    side = FakePhoneSide()
    (question,) = await _run(side, _message("ligar abcd-2345"))
    assert side.claims == [(ME, "ABCD2345")]
    assert isinstance(question, Perguntar)
    assert question.expira_em == NOW + timedelta(minutes=10)
    assert question.variaveis == {}
    assert "ABCD" not in repr(question)


@pytest.mark.parametrize(
    ("status", "key"),
    [
        (ClaimStatus.INVALID, "codigo_invalido"),
        (ClaimStatus.TOO_MANY_ATTEMPTS, "muitas_tentativas"),
        (ClaimStatus.ALREADY_LINKED, "ja_ligado"),
    ],
)
async def test_recusas_sao_um_texto_fixo_sem_variavel(status: ClaimStatus, key: str) -> None:
    actions = await _run(FakePhoneSide(status=status), _message("LIGAR ABCD2345"))
    assert actions == [EnviarTexto(ChaveTexto(f"comandos.ligar_whatsapp.{key}"))]


@pytest.mark.parametrize(
    ("option", "accepted", "accept", "key"),
    [
        ("1", True, True, "confirme_na_web"),
        ("2", True, False, "nao_ligado"),
        ("1", False, True, "vencido"),
    ],
)
async def test_respostas(option: str, accepted: bool, accept: bool, key: str) -> None:
    side = FakePhoneSide(accepted=accepted)
    actions = await _run(side, RespostaOpcao(opcao_id=option, texto=""))
    assert side.answers == [(ME, accept)]
    assert actions == [EnviarTexto(ChaveTexto(f"comandos.ligar_whatsapp.{key}"))]


async def test_opcao_fora_da_pergunta_nao_responde_nada() -> None:
    side = FakePhoneSide()
    assert await _run(side, RespostaOpcao(opcao_id="3", texto="")) == []
    assert side.answers == []
