from datetime import UTC, date, datetime
from uuid import uuid4

import pytest
from tests.fakes.bateria import FakeBateria
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_configuracao import FakeConfiguracao

from tehia.modulos.pontuacao.casos_de_uso.bateria import (
    ApagarBateriaEncerradaCasoDeUso,
    BateriaCasoDeUso,
    PerguntaDoCheckin,
)
from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.fluxos.bateria import FluxoBateria, FluxoConsentimentoBateria
from tehia.shared.conversa.acoes import Acao, EnviarTexto, Perguntar
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
HOJE = date(2026, 12, 17)
FIM = "2027-03-01"
USUARIO = UsuarioId(uuid4())


def _cenario(
    consentimento: ConsentimentoBateria | None = ConsentimentoBateria.ACEITO,
) -> tuple[FakeBateria, BateriaCasoDeUso]:
    repositorio = FakeBateria()
    if consentimento is not None:
        repositorio.consentimentos[USUARIO] = consentimento
    return repositorio, BateriaCasoDeUso(repositorio, repositorio.dias)


def _historico(repositorio: FakeBateria, pontos: int) -> None:
    dia = date(2026, 12, 16)
    repositorio.dias.dias[(USUARIO, dia)] = Dia(USUARIO, dia, 10, pontos=pontos, fechado_em=AGORA)


def _contexto(flag: bool = True) -> Contexto:
    usuario = UsuarioContexto(USUARIO, "ativo", "America/Sao_Paulo", "x")
    return Contexto(usuario=usuario, agora=AGORA, id_entrada="m1", flags={"bateria_ativa": flag})


def _voto(numero: str) -> Entrada:
    return RespostaOpcao(opcao_id=numero, texto="")


def _chaves(acoes: list[Acao]) -> list[str]:
    return [a.chave for a in acoes if isinstance(a, EnviarTexto | Perguntar)]


@pytest.mark.parametrize(
    ("bateria", "meta"), [(Bateria.BAIXA, 6), (Bateria.MEDIA, 10), (Bateria.CHEIA, 11)]
)
async def test_fator_calibra_a_meta_do_dia(bateria: Bateria, meta: int) -> None:
    repositorio, caso = _cenario()
    _historico(repositorio, 10)
    assert await caso.registrar(USUARIO, HOJE, bateria, True, FIM) == meta
    assert repositorio.dias.dias[(USUARIO, HOJE)].meta == meta


async def test_meta_baixa_nunca_passa_do_minimo() -> None:
    repositorio, caso = _cenario()
    _historico(repositorio, 1)
    assert await caso.registrar(USUARIO, HOJE, Bateria.BAIXA, True, FIM) == 3


async def test_meta_ja_definida_no_dia_e_preservada() -> None:
    repositorio, caso = _cenario()
    repositorio.dias.dias[(USUARIO, HOJE)] = Dia(USUARIO, HOJE, 15)
    assert await caso.registrar(USUARIO, HOJE, Bateria.BAIXA, True, FIM) == 15


@pytest.mark.parametrize(
    ("flag", "fim", "consentimento"),
    [
        (False, FIM, ConsentimentoBateria.ACEITO),
        (True, None, ConsentimentoBateria.ACEITO),
        (True, "2026-12-17", ConsentimentoBateria.ACEITO),
        (True, FIM, ConsentimentoBateria.AUSENTE),
        (True, FIM, ConsentimentoBateria.RETIRADO),
    ],
)
async def test_sem_flag_prazo_ou_consentimento_nada_e_gravado(
    flag: bool, fim: str | None, consentimento: ConsentimentoBateria
) -> None:
    repositorio, caso = _cenario(consentimento)
    assert await caso.registrar(USUARIO, HOJE, Bateria.BAIXA, flag, fim) is None
    assert repositorio.valores == {}
    assert repositorio.dias.dias == {}


async def test_consentimento_e_pedido_uma_unica_vez() -> None:
    _, caso = _cenario(None)
    primeira = await caso.pergunta_do_checkin(USUARIO, HOJE, True, FIM, AGORA)
    segunda = await caso.pergunta_do_checkin(USUARIO, HOJE, True, FIM, AGORA)
    assert primeira is PerguntaDoCheckin.CONSENTIMENTO
    assert segunda is PerguntaDoCheckin.NENHUMA


async def test_flag_desligada_nao_pergunta_nada() -> None:
    repositorio, caso = _cenario(None)
    tipo = await caso.pergunta_do_checkin(USUARIO, HOJE, False, FIM, AGORA)
    assert tipo is PerguntaDoCheckin.NENHUMA
    assert repositorio.consentimentos == {}


async def test_revogar_para_de_perguntar_e_zera_os_valores() -> None:
    repositorio, caso = _cenario()
    await caso.registrar(USUARIO, HOJE, Bateria.CHEIA, True, FIM)
    await caso.revogar(USUARIO, AGORA)
    assert repositorio.valores == {}
    tipo = await caso.pergunta_do_checkin(USUARIO, HOJE, True, FIM, AGORA)
    assert tipo is PerguntaDoCheckin.NENHUMA


async def test_aceite_de_um_toque_leva_a_pergunta_da_bateria() -> None:
    repositorio, caso = _cenario(ConsentimentoBateria.AUSENTE)
    resultado = await FluxoConsentimentoBateria(caso).iniciar(_voto("1"), _contexto())
    assert isinstance(resultado, Ok)
    [pergunta] = resultado.valor
    assert isinstance(pergunta, Perguntar)
    assert [o.rsplit("_", 1)[1] for o in pergunta.opcoes] == ["baixa", "media", "cheia", "pular"]
    assert repositorio.consentimentos[USUARIO] is ConsentimentoBateria.ACEITO


async def test_recusa_nao_pergunta_bateria() -> None:
    repositorio, caso = _cenario(ConsentimentoBateria.AUSENTE)
    resultado = await FluxoConsentimentoBateria(caso).iniciar(_voto("2"), _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves(resultado.valor) == ["checkin.bateria.consentimento_recusado"]
    assert repositorio.consentimentos[USUARIO] is ConsentimentoBateria.RETIRADO


async def test_pular_nao_grava_nada() -> None:
    repositorio, caso = _cenario()
    fluxo = FluxoBateria(caso, FakeConfiguracao({"bateria_encerramento": FIM}))
    resultado = await fluxo.iniciar(_voto("4"), _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves(resultado.valor) == ["checkin.bateria.pulou"]
    assert repositorio.valores == {}


async def test_resposta_so_muda_a_meta_sem_eventos_nem_log(
    caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    repositorio, caso = _cenario()
    fluxo = FluxoBateria(caso, FakeConfiguracao({"bateria_encerramento": FIM}))
    resultado = await fluxo.iniciar(_voto("1"), _contexto())
    assert isinstance(resultado, Ok)
    [resposta] = resultado.valor  # só a sugestão: nenhum RegistrarEvento nem SalvarEstado
    assert isinstance(resposta, EnviarTexto)
    assert resposta.variaveis == {"meta": "10"}
    saida = capsys.readouterr()
    assert "baixa" not in caplog.text + saida.out + saida.err


@pytest.mark.parametrize("fim", [None, "data ruim", "2026-12-18"])
async def test_antes_do_marco_ou_sem_data_valida_nada_e_apagado(fim: str | None) -> None:
    repositorio, caso = _cenario()
    await caso.registrar(USUARIO, HOJE, Bateria.CHEIA, True, FIM)
    eventos = FakeEventos()
    assert await ApagarBateriaEncerradaCasoDeUso(repositorio, eventos).executar(fim, AGORA) == 0
    assert len(repositorio.valores) == 1
    assert eventos.registrados == []


async def test_apagamento_no_marco_e_idempotente_e_sem_identificacao() -> None:
    repositorio, caso = _cenario()
    await caso.registrar(USUARIO, HOJE, Bateria.CHEIA, True, FIM)
    eventos = FakeEventos()
    apagar = ApagarBateriaEncerradaCasoDeUso(repositorio, eventos)
    assert await apagar.executar("2026-12-17", AGORA) == 1
    assert await apagar.executar("2026-12-17", AGORA) == 0
    assert repositorio.valores == {}
    assert repositorio.dias.dias[(USUARIO, HOJE)].meta == 10
    [evento] = eventos.registrados
    assert (evento.usuario_id, dict(evento.dados)) == (None, {"quantidade": 1})
