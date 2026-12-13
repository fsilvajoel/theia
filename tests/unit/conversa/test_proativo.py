"""MC-18: entrada proativa (evento agendado) vai direto ao `iniciar` do fluxo do evento."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from tests.fakes.detector_crise import FakeDetectorCrise
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.adaptadores.procrastinate.fila import serializar_evento_proativo
from tehia.apps.worker.tarefas import (
    EfeitosLembrados,
    ProcessadorIdempotente,
    desserializar_evento_proativo,
    registrar_tarefa_proativa,
)
from tehia.modulos.conversa.app.etapa_proativo import EtapaProativo
from tehia.modulos.conversa.app.etapas import EtapaFluxoAtivo
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.processar_entrada import Origem, ProcessarEntrada
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.portas.fila import JSONValue
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
FONE = "5511988887777"


class FluxoLembrete:
    """Fluxo do evento: ao iniciar, avisa, salva estado e (opcional) limpa e reagenda."""

    def __init__(self, nome: str = "lembrete", falha: str | None = None) -> None:
        self._nome = nome
        self._falha = falha
        self.iniciar_chamadas: list[Entrada] = []
        self.tratar_chamadas: int = 0

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.iniciar_chamadas.append(entrada)
        if self._falha == "excecao":
            raise RuntimeError("falha de teste")
        if self._falha == "err":
            return Err([Erro("teste.erro", "erro")])
        return Ok(
            [
                EnviarTexto(ChaveTexto("geral.em_breve")),
                SalvarEstado(self._nome, "aguardando", {"n": 1}),
                LimparEstado(),
                Agendar("lembrete:u1:2", AGORA, self._nome, "lembrete.toque", {"toque": 2}),
            ]
        )

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.tratar_chamadas += 1
        return Ok([])


def _contexto(status: StatusUsuario = "ativo") -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status=status, fuso="America/Sao_Paulo", destino=FONE
        ),
        agora=AGORA,
        id_entrada="ev1",
        flags={},
    )


def _evento(id_evento: str = "ev1", fluxo: str = "lembrete") -> EventoProativo:
    return EventoProativo(
        id_evento=id_evento,
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        tipo="lembrete.toque",
        dados={"toque": 1, "titulo": "agua"},
        disparado_em=AGORA,
    )


def _estado(fluxo: str) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        passo="inicio",
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA,
    )


def _etapa(*fluxos: FluxoLembrete) -> EtapaProativo:
    return EtapaProativo(RegistroFluxos(fluxos=list(fluxos)))


def _msg() -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=FONE,
        tipo="texto",
        texto="oi",
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


# --- etapa ------------------------------------------------------------------------------


def test_nome_da_etapa() -> None:
    assert _etapa().nome == "proativo"


async def test_mensagem_nao_e_evento_proativo() -> None:
    fluxo = FluxoLembrete()
    assert await _etapa(fluxo).aplicar(_msg(), None, _contexto()) is None
    assert fluxo.iniciar_chamadas == []


async def test_evento_vai_direto_ao_iniciar_do_fluxo_do_evento() -> None:
    fluxo = FluxoLembrete()
    evento = _evento()
    decisao = await _etapa(fluxo).aplicar(evento, None, _contexto())
    assert decisao is not None
    assert decisao.etapa == "proativo"
    assert fluxo.iniciar_chamadas == [evento]
    assert fluxo.tratar_chamadas == 0
    assert any(isinstance(a, EnviarTexto) for a in decisao.acoes)


async def test_sem_outro_fluxo_ativo_mantem_salvar_e_limpar_estado() -> None:
    decisao = await _etapa(FluxoLembrete()).aplicar(_evento(), None, _contexto())
    assert decisao is not None
    assert any(isinstance(a, SalvarEstado) for a in decisao.acoes)
    assert any(isinstance(a, LimparEstado) for a in decisao.acoes)


async def test_estado_do_mesmo_fluxo_mantem_salvar_e_limpar_estado() -> None:
    decisao = await _etapa(FluxoLembrete()).aplicar(_evento(), _estado("lembrete"), _contexto())
    assert decisao is not None
    assert any(isinstance(a, SalvarEstado) for a in decisao.acoes)
    assert any(isinstance(a, LimparEstado) for a in decisao.acoes)


async def test_outro_fluxo_ativo_descarta_salvar_e_limpar_mas_mantem_o_resto() -> None:
    decisao = await _etapa(FluxoLembrete()).aplicar(_evento(), _estado("nota_rapida"), _contexto())
    assert decisao is not None
    assert not any(isinstance(a, SalvarEstado | LimparEstado) for a in decisao.acoes)
    assert any(isinstance(a, EnviarTexto) for a in decisao.acoes)
    assert any(isinstance(a, Agendar) for a in decisao.acoes)


async def test_usuario_pausado_descarta_com_evento_suprimido() -> None:
    fluxo = FluxoLembrete()
    decisao = await _etapa(fluxo).aplicar(_evento(), None, _contexto("pausado"))
    assert decisao is not None
    assert decisao.etapa == "proativo"
    assert fluxo.iniciar_chamadas == []
    assert len(decisao.acoes) == 1
    acao = decisao.acoes[0]
    assert isinstance(acao, RegistrarEvento)
    assert acao.tipo == "proativo.suprimido"
    assert FONE not in str(acao.dados)


async def test_fluxo_desconhecido_suprime_sem_enviar() -> None:
    decisao = await _etapa().aplicar(_evento(fluxo="inexistente"), None, _contexto())
    assert decisao is not None
    assert [type(a) for a in decisao.acoes] == [RegistrarEvento]
    acao = decisao.acoes[0]
    assert isinstance(acao, RegistrarEvento)
    assert acao.tipo == "proativo.suprimido"


@pytest.mark.parametrize("falha", ["excecao", "err"])
async def test_falha_do_fluxo_vira_erro_generico_sem_estado(falha: str) -> None:
    decisao = await _etapa(FluxoLembrete(falha=falha)).aplicar(_evento(), None, _contexto())
    assert decisao is not None
    assert EnviarTexto(ChaveTexto("geral.erro_generico")) in decisao.acoes


# --- serialização ---------------------------------------------------------------------------


def test_serializacao_ida_e_volta_do_evento() -> None:
    evento = _evento()
    carga = serializar_evento_proativo(evento)
    assert carga == {
        "id_evento": "ev1",
        "usuario_id": str(USUARIO_ID),
        "fluxo": "lembrete",
        "tipo": "lembrete.toque",
        "dados": {"toque": 1, "titulo": "agua"},
    }
    assert desserializar_evento_proativo(carga, AGORA) == evento


def test_serializacao_bate_com_o_que_o_executor_agenda() -> None:
    # o job agendado pelo executor (Agendar) precisa ser aceito pela tarefa
    evento = _evento("lembrete:u1:2")
    carga = serializar_evento_proativo(evento)
    assert set(carga) == {"id_evento", "usuario_id", "fluxo", "tipo", "dados"}


@pytest.mark.parametrize("campo", ["id_evento", "usuario_id", "fluxo", "tipo"])
def test_carga_sem_campo_texto_e_recusada(campo: str) -> None:
    carga = dict(serializar_evento_proativo(_evento()))
    carga[campo] = 7
    with pytest.raises(ValueError, match="evento.invalido"):
        desserializar_evento_proativo(carga, AGORA)


def test_dados_com_valor_invalido_e_recusado() -> None:
    carga = dict(serializar_evento_proativo(_evento()))
    carga["dados"] = {"x": [1, 2]}
    with pytest.raises(ValueError, match="evento.invalido"):
        desserializar_evento_proativo(carga, AGORA)


# --- tarefa ---------------------------------------------------------------------------------


@dataclass
class ProcessadorFake:
    resultado: Resultado[None, list[Erro]] = field(default_factory=lambda: Ok(None))
    chamadas: list[Entrada] = field(default_factory=list)

    async def executar(
        self, entrada: Entrada, *, audio: bytes | None = None, origem: Origem | None = None
    ) -> Resultado[None, list[Erro]]:
        self.chamadas.append(entrada)
        return self.resultado


def _app_com_tarefa(processador: ProcessadorFake) -> App:
    app = App(connector=InMemoryConnector())
    registrar_tarefa_proativa(app, processador, FakeRelogio(AGORA))
    return app


async def test_tarefa_desserializa_e_chama_o_motor_com_o_evento() -> None:
    proc = ProcessadorFake()
    app = _app_com_tarefa(proc)
    kwargs: dict[str, JSONValue] = dict(serializar_evento_proativo(_evento()))
    async with app.open_async():
        await app.tasks["disparar_evento_proativo"].func(**kwargs)
    assert proc.chamadas == [_evento()]


async def test_tarefa_falha_quando_o_motor_devolve_erro() -> None:
    proc = ProcessadorFake(resultado=Err([Erro("usuario.nao_encontrado", "x")]))
    app = _app_com_tarefa(proc)
    kwargs: dict[str, JSONValue] = dict(serializar_evento_proativo(_evento()))
    async with app.open_async():
        with pytest.raises(RuntimeError, match="usuario.nao_encontrado"):
            await app.tasks["disparar_evento_proativo"].func(**kwargs)


async def test_tarefa_e_diferivel_com_a_chave_como_queueing_lock() -> None:
    proc = ProcessadorFake()
    app = _app_com_tarefa(proc)
    kwargs: dict[str, JSONValue] = dict(serializar_evento_proativo(_evento()))
    async with app.open_async():
        await (
            app.tasks["disparar_evento_proativo"]
            .configure(queueing_lock="ev1")
            .defer_async(**kwargs)
        )
        await app.run_worker_async(wait=False)
    assert len(proc.chamadas) == 1


# --- ponta a ponta no motor (portas fake) ---------------------------------------------------


class _Identidade:
    def __init__(self, status: StatusUsuario) -> None:
        self.status = status

    async def identificar(self, canal: str, remetente: str, agora: datetime) -> UsuarioContexto:
        return await self._usuario()

    async def por_id(self, usuario_id: UsuarioId) -> UsuarioContexto | None:
        return await self._usuario()

    async def _usuario(self) -> UsuarioContexto:
        return UsuarioContexto(
            id=USUARIO_ID, status=self.status, fuso="America/Sao_Paulo", destino=FONE
        )


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _SemTranscricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Err(ErroTranscricao(codigo="transcricao.falhou", mensagem="sem"))


@dataclass
class Cenario:
    proc: ProcessadorIdempotente
    canal: FakeCanal
    eventos: FakeEventos
    fila: FakeFila
    estado: FakeRepositorioEstado
    fluxo: FluxoLembrete


def _montar(status: StatusUsuario = "ativo") -> Cenario:
    canal = FakeCanal()
    eventos = FakeEventos()
    fila = FakeFila()
    estado = FakeRepositorioEstado()
    fluxo = FluxoLembrete()
    fluxos = RegistroFluxos(fluxos=[fluxo])
    cfg = FakeConfiguracao(valores={"numero_operador": "+5511999999999"})
    textos = Textos.carregar()
    etapa_crise = EtapaCrise(FakeDetectorCrise({"x": SinalCrise(termo_id="t", versao_lista="v")}))
    efeitos = EfeitosLembrados(canal, fila, textos, FakeRegistroExecucao(), cfg)
    uc = ProcessarEntrada(
        identidade=_Identidade(status),
        transcricao=_SemTranscricao(),
        repositorio_estado=estado,
        roteador=Roteador(
            fluxos,
            cfg,
            etapas=[etapa_crise, EtapaProativo(fluxos), EtapaFluxoAtivo(fluxos)],
        ),
        etapa_crise=etapa_crise,
        transacional=ExecutorTransacional(estado, eventos, FakePausa(), FakePerguntas(), textos),
        efeitos=efeitos,
        unidade_trabalho=_Uow(),
        relogio=FakeRelogio(AGORA),
        config=cfg,
    )
    proc = ProcessadorIdempotente(uc, efeitos, FakeRegistroExecucao(), FakeRelogio(AGORA))
    return Cenario(proc, canal, eventos, fila, estado, fluxo)


async def test_motor_envia_o_proativo_e_registra_a_rota() -> None:
    c = _montar()
    resultado = await c.proc.executar(_evento())
    assert resultado == Ok(None)
    assert len(c.canal.mensagens_enviadas) == 1
    assert [e.tipo for e in c.eventos.registrados] == ["rota.decidida"]
    assert c.eventos.registrados[0].dados == {"etapa": "proativo"}
    assert [a[0] for a in c.fila.agendadas] == ["lembrete:u1:2"]


async def test_disparo_repetido_do_mesmo_id_evento_envia_uma_vez() -> None:
    c = _montar()
    await c.proc.executar(_evento("ev9"))
    await c.proc.executar(_evento("ev9"))
    assert len(c.fluxo.iniciar_chamadas) == 1
    assert len(c.canal.mensagens_enviadas) == 1
    assert len(c.fila.agendadas) == 1


async def test_ids_diferentes_enviam_cada_um() -> None:
    c = _montar()
    await c.proc.executar(_evento("ev1"))
    await c.proc.executar(_evento("ev2"))
    assert len(c.canal.mensagens_enviadas) == 2
    assert len(c.fila.agendadas) == 1


async def test_usuario_pausado_nao_recebe_e_registra_suprimido() -> None:
    c = _montar("pausado")
    resultado = await c.proc.executar(_evento())
    assert resultado == Ok(None)
    assert c.canal.mensagens_enviadas == []
    assert c.fluxo.iniciar_chamadas == []
    assert c.fila.agendadas == []
    tipos = [e.tipo for e in c.eventos.registrados]
    assert tipos == ["proativo.suprimido", "rota.decidida"]
