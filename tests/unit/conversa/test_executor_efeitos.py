from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from procrastinate.types import JSONValue
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.modulos.conversa.app.executor import ErroEfeito, ExecutorEfeitos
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
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.portas.fila import ErroFila
from tehia.shared.resultado import Err, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
DESTINO = "destino-de-teste"
NUMERO_OPERADOR = "+5511999999999"


class CanalQueFalha(FakeCanal):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        self.mensagens_enviadas.append((destino, texto))
        return Err(ErroCanal(codigo="canal.indisponivel", mensagem="O canal falhou."))


class FilaQueFalha(FakeFila):
    async def agendar(
        self,
        chave: str,
        quando: datetime,
        nome_tarefa: str,
        kwargs: dict[str, JSONValue],
    ) -> Resultado[str, ErroFila]:
        self.agendadas.append((chave, quando, nome_tarefa, kwargs))
        return Err(ErroFila(codigo="fila.indisponivel", mensagem="A fila falhou."))


def _contexto(usuario_id: UsuarioId, id_entrada: str = "entrada-teste") -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=usuario_id,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino=DESTINO,
        ),
        agora=AGORA,
        id_entrada=id_entrada,
        flags={},
    )


def _montar(
    canal: FakeCanal | None = None,
    config: FakeConfiguracao | None = None,
    fila: FakeFila | None = None,
) -> tuple[ExecutorEfeitos, FakeCanal, FakeFila, FakeRegistroExecucao, FakeConfiguracao, UsuarioId]:
    canal_usado = canal if canal is not None else FakeCanal()
    fila = fila if fila is not None else FakeFila()
    registro = FakeRegistroExecucao()
    config_usada = config if config is not None else FakeConfiguracao()
    usuario_id = UsuarioId(uuid4())
    executor = ExecutorEfeitos(canal_usado, fila, Textos.carregar(), registro, config_usada)
    return executor, canal_usado, fila, registro, config_usada, usuario_id


def _pergunta() -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(uuid4()),
        fluxo="referencia",
        chave=ChaveTexto("referencia.pergunta_nota"),
        opcoes=(ChaveTexto("referencia.opcao_sim"), ChaveTexto("referencia.opcao_nao")),
        expira_em=AGORA + timedelta(hours=1),
    )


async def test_enviar_texto_chama_canal_com_destino_do_contexto_e_texto_renderizado() -> None:
    executor, canal, _fila, registro, _config, usuario_id = _montar()

    await executor.fase2(
        [EnviarTexto(chave=ChaveTexto("referencia.nota_criada"))], _contexto(usuario_id)
    )

    assert canal.mensagens_enviadas == [(DESTINO, "Anotei aqui para você.")]
    assert registro.chaves == frozenset({"entrada-teste:0"})


async def test_perguntar_chama_canal_com_id_texto_e_opcoes_renderizados() -> None:
    executor, canal, _fila, _registro, _config, usuario_id = _montar()
    pergunta = _pergunta()

    await executor.fase2([pergunta], _contexto(usuario_id))

    assert canal.perguntas_feitas == [
        (DESTINO, str(pergunta.pergunta_id), "Quer anotar algo agora?", ("Sim", "Não"))
    ]
    assert canal.mensagens_enviadas == []


async def test_agendar_e_cancelar_chegam_a_fila_com_a_chave_da_acao() -> None:
    executor, _canal, fila, _registro, _config, usuario_id = _montar()
    quando = AGORA + timedelta(minutes=15)
    agendar = Agendar(
        chave="lembrete-1",
        quando=quando,
        fluxo="lembrete",
        tipo="lembrete_simples",
        dados={"nota": "oi", "tentativas": 2, "ativo": True, "extra": None},
    )

    await executor.fase2([agendar, Cancelar(chave="lembrete-1")], _contexto(usuario_id))

    assert fila.agendadas == [
        (
            "lembrete-1",
            quando,
            "disparar_evento_proativo",
            {
                "usuario_id": str(usuario_id),
                "fluxo": "lembrete",
                "tipo": "lembrete_simples",
                "id_evento": "lembrete-1",
                "dados": {"nota": "oi", "tentativas": 2, "ativo": True, "extra": None},
            },
        )
    ]
    assert fila.canceladas == ["lembrete-1"]


async def test_alertar_operador_envia_texto_fixo_ao_numero_da_configuracao() -> None:
    config = FakeConfiguracao({"numero_operador": NUMERO_OPERADOR})
    executor, canal, _fila, _registro, _config, usuario_id = _montar(config=config)

    await executor.fase2([AlertarOperador(motivo="crise")], _contexto(usuario_id))

    assert canal.mensagens_enviadas == [
        (NUMERO_OPERADOR, "Alerta: um usuário precisa de revisão humana agora.")
    ]
    # O texto fixo não inclui destino nem nenhum conteúdo do usuário.
    assert DESTINO not in canal.mensagens_enviadas[0][1]
    assert str(usuario_id) not in canal.mensagens_enviadas[0][1]


async def test_alertar_operador_sem_numero_desmarca_e_levanta_erro_efeito() -> None:
    executor, canal, _fila, registro, _config, usuario_id = _montar()
    contexto = _contexto(usuario_id)

    with pytest.raises(ErroEfeito) as excinfo:
        await executor.fase2([AlertarOperador(motivo="crise")], contexto)

    assert excinfo.value.codigo == "operador.sem_numero"
    assert canal.mensagens_enviadas == []
    assert registro.chaves == frozenset()
    # Desmarcada: marcar de novo a mesma chave funciona.
    assert await registro.marcar("entrada-teste:0", AGORA) is True


async def test_fase2_ignora_acoes_de_fase1_recebidas_por_engano() -> None:
    executor, canal, fila, registro, _config, usuario_id = _montar()
    acoes: list[Acao] = [
        SalvarEstado(fluxo="referencia", passo="inicio", dados={}),
        LimparEstado(),
        RegistrarEvento(tipo=TipoEvento("teste.feito"), dados={"valor": 1}),
        Pausar(motivo="pedido"),
        EnviarTexto(chave=ChaveTexto("geral.recomecar")),
    ]

    await executor.fase2(acoes, _contexto(usuario_id))

    assert canal.mensagens_enviadas == [
        (DESTINO, "Sem problema. Vamos de novo, um passo de cada vez.")
    ]
    assert fila.agendadas == []
    assert fila.canceladas == []
    assert registro.chaves == frozenset({"entrada-teste:4"})


async def test_fase2_executa_os_efeitos_na_ordem_recebida() -> None:
    executor, canal, fila, _registro, _config, usuario_id = _montar()
    acoes: list[Acao] = [
        EnviarTexto(chave=ChaveTexto("geral.em_breve")),
        Cancelar(chave="lembrete-9"),
        EnviarTexto(chave=ChaveTexto("geral.nao_entendi")),
    ]

    await executor.fase2(acoes, _contexto(usuario_id))

    assert canal.mensagens_enviadas == [
        (DESTINO, "Em breve eu te chamo aqui. Fica de olho."),
        (DESTINO, "Não entendi agora. Pode tentar de outro jeito?"),
    ]
    assert fila.canceladas == ["lembrete-9"]


async def test_rodar_fase2_duas_vezes_com_o_mesmo_id_resulta_em_um_envio() -> None:
    config = FakeConfiguracao({"numero_operador": NUMERO_OPERADOR})
    executor, canal, fila, registro, _config, usuario_id = _montar(config=config)
    contexto = _contexto(usuario_id)
    acoes: list[Acao] = [
        EnviarTexto(chave=ChaveTexto("geral.recomecar")),
        _pergunta(),
        Agendar(
            chave="lembrete-2",
            quando=AGORA + timedelta(minutes=15),
            fluxo="lembrete",
            tipo="lembrete_simples",
            dados={},
        ),
        Cancelar(chave="lembrete-2"),
        AlertarOperador(motivo="crise"),
    ]

    await executor.fase2(acoes, contexto)
    await executor.fase2(acoes, contexto)

    assert len(canal.mensagens_enviadas) == 2
    assert len(canal.perguntas_feitas) == 1
    assert len(fila.agendadas) == 1
    assert fila.canceladas == ["lembrete-2"]
    assert registro.chaves == frozenset(
        {
            "entrada-teste:0",
            "entrada-teste:1",
            "entrada-teste:2",
            "entrada-teste:3",
            "entrada-teste:4",
        }
    )


async def test_falha_no_envio_desmarca_a_chave_e_relança_para_nova_tentativa() -> None:
    canal = CanalQueFalha()
    executor, _canal, _fila, registro, config, usuario_id = _montar(canal=canal)
    contexto = _contexto(usuario_id)
    acao = EnviarTexto(chave=ChaveTexto("geral.recomecar"))

    with pytest.raises(ErroEfeito) as excinfo:
        await executor.fase2([acao], contexto)

    assert excinfo.value.codigo == "canal.indisponivel"
    assert canal.mensagens_enviadas == [
        (DESTINO, "Sem problema. Vamos de novo, um passo de cada vez.")
    ]
    assert registro.chaves == frozenset()

    # Nova tentativa com canal saudável e o mesmo registro: envia de novo.
    canal_ok = FakeCanal()
    executor_ok = ExecutorEfeitos(canal_ok, FakeFila(), Textos.carregar(), registro, config)
    await executor_ok.fase2([acao], contexto)

    assert canal_ok.mensagens_enviadas == [
        (DESTINO, "Sem problema. Vamos de novo, um passo de cada vez.")
    ]
    assert registro.chaves == frozenset({"entrada-teste:0"})


async def test_falha_na_renderizacao_desmarca_a_chave_e_levanta_erro_efeito() -> None:
    executor, canal, _fila, registro, _config, usuario_id = _montar()

    with pytest.raises(ErroEfeito) as excinfo:
        await executor.fase2(
            [EnviarTexto(chave=ChaveTexto("referencia.inexistente"))], _contexto(usuario_id)
        )

    assert excinfo.value.codigo == "texto.chave_ausente"
    assert canal.mensagens_enviadas == []
    assert registro.chaves == frozenset()


async def test_falha_ao_agendar_desmarca_a_chave_e_relança_para_nova_tentativa() -> None:
    fila = FilaQueFalha()
    executor, _canal, _fila, registro, _config, usuario_id = _montar(fila=fila)
    contexto = _contexto(usuario_id)
    acao = Agendar(
        chave="lembrete-3",
        quando=AGORA + timedelta(minutes=15),
        fluxo="lembrete",
        tipo="lembrete_simples",
        dados={},
    )

    with pytest.raises(ErroEfeito) as excinfo:
        await executor.fase2([acao], contexto)

    assert excinfo.value.codigo == "fila.indisponivel"
    assert len(fila.agendadas) == 1
    assert registro.chaves == frozenset()
    assert await registro.marcar("entrada-teste:0", AGORA) is True
