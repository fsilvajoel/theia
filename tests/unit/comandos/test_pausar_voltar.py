from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas

from tehia.modulos.comandos.fluxos.pausar import FluxoPausar
from tehia.modulos.comandos.fluxos.voltar import FluxoVoltar
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Pausar, Retomar
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _contexto(status: StatusUsuario, usuario_id: UsuarioId | None = None) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=usuario_id or UsuarioId(uuid4()),
            status=status,
            fuso="America/Sao_Paulo",
            destino="destino-de-teste",
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _entrada(contexto: Contexto) -> Entrada:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente=contexto.usuario.destino,
        tipo="texto",
        texto="pausar",
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )


def _acoes(resultado: object) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def test_nomes_batem_com_os_reservados() -> None:
    assert FluxoPausar().nome == "pausar"
    assert FluxoVoltar().nome == "voltar"


@pytest.mark.asyncio
async def test_pausar_emite_pausar_pedido_e_confirmacao() -> None:
    contexto = _contexto("ativo")
    acoes = _acoes(await FluxoPausar().iniciar(_entrada(contexto), contexto))
    assert Pausar(motivo="pedido") in acoes
    assert EnviarTexto(ChaveTexto("comandos.pausar.confirmacao")) in acoes


@pytest.mark.asyncio
async def test_pausar_ja_pausado_so_avisa_sem_pausar_de_novo() -> None:
    contexto = _contexto("pausado")
    acoes = _acoes(await FluxoPausar().iniciar(_entrada(contexto), contexto))
    assert not any(isinstance(a, Pausar) for a in acoes)
    assert acoes == [EnviarTexto(ChaveTexto("comandos.pausar.ja_pausado"))]


@pytest.mark.asyncio
async def test_voltar_pausado_emite_retomar_e_confirmacao() -> None:
    contexto = _contexto("pausado")
    acoes = _acoes(await FluxoVoltar().iniciar(_entrada(contexto), contexto))
    assert acoes == [Retomar(), EnviarTexto(ChaveTexto("comandos.voltar.confirmacao"))]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["ativo", "novo", "em_cadastro"])
async def test_voltar_sem_pausa_nao_retoma(status: StatusUsuario) -> None:
    contexto = _contexto(status)
    acoes = _acoes(await FluxoVoltar().iniciar(_entrada(contexto), contexto))
    assert acoes == [EnviarTexto(ChaveTexto("comandos.voltar.ja_ativo"))]


def test_textos_dos_fluxos_existem() -> None:
    chaves = Textos.carregar().chaves()
    for chave in (
        "comandos.pausar.confirmacao",
        "comandos.pausar.ja_pausado",
        "comandos.voltar.confirmacao",
        "comandos.voltar.ja_ativo",
    ):
        assert chave in chaves


@pytest.mark.asyncio
async def test_executor_leva_pausar_e_retomar_para_a_porta() -> None:
    pausa = FakePausa()
    executor = ExecutorTransacional(
        FakeRepositorioEstado(), FakeEventos(), pausa, FakePerguntas(), Textos.carregar()
    )
    usuario_id = UsuarioId(uuid4())
    contexto = _contexto("ativo", usuario_id)
    await executor.fase1(usuario_id, [Pausar(motivo="pedido")], contexto)
    assert pausa.status_de(usuario_id) == "pausado"
    fase2 = await executor.fase1(usuario_id, [Retomar()], contexto)
    assert pausa.status_de(usuario_id) == "ativo"
    assert fase2 == []


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["novo", "em_cadastro"])
async def test_pausar_sem_cadastro_concluido_nao_pausa(status: StatusUsuario) -> None:
    contexto = _contexto(status)
    resultado = await FluxoPausar().iniciar(_entrada(contexto), contexto)
    acoes = _acoes(resultado)
    assert not any(isinstance(a, Pausar) for a in acoes)
    assert acoes == [EnviarTexto(ChaveTexto("comandos.pausar.sem_cadastro"))]
