from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas

from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    AlertarOperador,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Pausar,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import PerguntaId, UsuarioId

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _contexto(usuario_id: UsuarioId) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=usuario_id,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino="destino-de-teste",
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _montar() -> tuple[
    ExecutorTransacional, FakeRepositorioEstado, FakeEventos, FakePausa, FakePerguntas, UsuarioId
]:
    repositorio = FakeRepositorioEstado()
    eventos = FakeEventos()
    pausa = FakePausa()
    perguntas = FakePerguntas()
    executor = ExecutorTransacional(repositorio, eventos, pausa, perguntas, Textos.carregar())
    return executor, repositorio, eventos, pausa, perguntas, UsuarioId(uuid4())


def _pergunta(opcoes: tuple[ChaveTexto, ...] | None = None) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(uuid4()),
        fluxo="referencia",
        chave=ChaveTexto("referencia.pergunta_nota"),
        opcoes=opcoes
        if opcoes is not None
        else (ChaveTexto("referencia.opcao_sim"), ChaveTexto("referencia.opcao_nao")),
        expira_em=AGORA + timedelta(hours=1),
    )


async def test_fase1_devolve_so_acoes_da_fase2_na_ordem_sem_executa_las() -> None:
    executor, repositorio, eventos, pausa, perguntas, usuario_id = _montar()
    enviar = EnviarTexto(chave=ChaveTexto("geral.recomecar"))
    agendar = Agendar(
        chave="lembrete-1",
        quando=AGORA + timedelta(minutes=15),
        fluxo="lembrete",
        tipo="lembrete",
        dados={},
    )
    cancelar = Cancelar(chave="lembrete-1")
    alertar = AlertarOperador(motivo="crise")
    pergunta = _pergunta()
    acoes: list[Acao] = [
        SalvarEstado(fluxo="referencia", passo="inicio", dados={"nota": "oi"}),
        enviar,
        pergunta,
        agendar,
        cancelar,
        alertar,
        RegistrarEvento(tipo=TipoEvento("teste.feito"), dados={"valor": 1}),
    ]

    fase2 = await executor.fase1(usuario_id, acoes, _contexto(usuario_id))

    assert fase2 == [enviar, pergunta, agendar, cancelar, alertar]
    assert await repositorio.obter(usuario_id, AGORA) is not None
    assert [evento.tipo for evento in eventos.registrados] == ["teste.feito"]
    assert pausa.pausas == []
    assert await perguntas.por_id(pergunta.pergunta_id) is not None


async def test_salvar_estado_valido_chama_salvar() -> None:
    executor, repositorio, eventos, _pausa, _perguntas, usuario_id = _montar()

    fase2 = await executor.fase1(
        usuario_id,
        [SalvarEstado(fluxo="referencia", passo="escolha", dados={"nota": "texto"})],
        _contexto(usuario_id),
    )

    estado = await repositorio.obter(usuario_id, AGORA)
    assert fase2 == []
    assert estado is not None
    assert estado.fluxo == "referencia"
    assert estado.passo == "escolha"
    assert estado.dados == {"nota": "texto"}
    assert estado.atualizado_em == AGORA
    assert eventos.registrados == []


async def test_salvar_estado_invalido_nao_salva_e_registra_estado_recusado() -> None:
    executor, repositorio, eventos, _pausa, _perguntas, usuario_id = _montar()
    chave_longa = "k" * 41

    fase2 = await executor.fase1(
        usuario_id,
        [SalvarEstado(fluxo="referencia", passo="escolha", dados={chave_longa: "texto"})],
        _contexto(usuario_id),
    )

    assert fase2 == []
    assert await repositorio.obter(usuario_id, AGORA) is None
    assert len(eventos.registrados) == 1
    evento = eventos.registrados[0]
    assert evento.tipo == "estado.recusado"
    assert evento.usuario_id == usuario_id
    assert evento.ocorrido_em == AGORA
    assert evento.dados == {"fluxo": "referencia", "codigo": "estado.chave_muito_longa"}


async def test_salvar_estado_com_fluxo_diferente_troca_o_estado() -> None:
    executor, repositorio, _eventos, _pausa, _perguntas, usuario_id = _montar()
    contexto = _contexto(usuario_id)
    await executor.fase1(
        usuario_id,
        [SalvarEstado(fluxo="referencia", passo="inicio", dados={})],
        contexto,
    )

    await executor.fase1(
        usuario_id,
        [SalvarEstado(fluxo="captura", passo="pedir_nota", dados={"nota": "x"})],
        contexto,
    )

    estado = await repositorio.obter(usuario_id, AGORA)
    assert estado is not None
    assert estado.fluxo == "captura"
    assert estado.passo == "pedir_nota"
    assert estado.dados == {"nota": "x"}


async def test_limpar_estado_registrar_evento_e_pausar_chegam_as_portas() -> None:
    executor, repositorio, eventos, pausa, _perguntas, usuario_id = _montar()
    contexto = _contexto(usuario_id)
    await executor.fase1(
        usuario_id,
        [SalvarEstado(fluxo="referencia", passo="inicio", dados={})],
        contexto,
    )

    fase2 = await executor.fase1(
        usuario_id,
        [
            LimparEstado(),
            RegistrarEvento(tipo=TipoEvento("teste.limpeza"), dados={"ok": True}),
            Pausar(motivo="pedido"),
        ],
        contexto,
    )

    assert fase2 == []
    assert await repositorio.obter(usuario_id, AGORA) is None
    assert len(eventos.registrados) == 1
    assert eventos.registrados[0].tipo == "teste.limpeza"
    assert eventos.registrados[0].usuario_id == usuario_id
    assert eventos.registrados[0].ocorrido_em == AGORA
    assert eventos.registrados[0].dados == {"ok": True}
    assert pausa.pausas == [(usuario_id, "pedido", AGORA)]


async def test_perguntar_registra_opcoes_renderizadas_e_segue_para_fase2() -> None:
    executor, _repositorio, eventos, _pausa, perguntas, usuario_id = _montar()
    pergunta = _pergunta()

    fase2 = await executor.fase1(usuario_id, [pergunta], _contexto(usuario_id))

    assert fase2 == [pergunta]
    aberta = await perguntas.por_id(pergunta.pergunta_id)
    assert aberta is not None
    assert aberta.usuario_id == usuario_id
    assert aberta.fluxo == "referencia"
    assert aberta.opcoes == ("Sim", "Não")
    assert aberta.criada_em == AGORA
    assert aberta.expira_em == pergunta.expira_em
    assert eventos.registrados == []


async def test_perguntar_com_renderizacao_falha_registra_recusado_e_descarta() -> None:
    executor, _repositorio, eventos, _pausa, perguntas, usuario_id = _montar()
    pergunta = _pergunta(opcoes=(ChaveTexto("referencia.inexistente"),))

    fase2 = await executor.fase1(usuario_id, [pergunta], _contexto(usuario_id))

    assert fase2 == []
    assert await perguntas.por_id(pergunta.pergunta_id) is None
    assert len(eventos.registrados) == 1
    evento = eventos.registrados[0]
    assert evento.tipo == "estado.recusado"
    assert evento.usuario_id == usuario_id
    assert evento.ocorrido_em == AGORA
    assert evento.dados == {"codigo": "texto.chave_ausente"}
