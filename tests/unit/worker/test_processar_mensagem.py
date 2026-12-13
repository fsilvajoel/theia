"""MC-17: a tarefa do worker desserializa a entrada e chama o motor, com lock e idempotência."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import cast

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
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.apps.worker.tarefas import (
    EfeitosLembrados,
    ProcessadorIdempotente,
    chave_lock,
    diferir_mensagem,
    registrar_tarefas,
    serializar_entrada,
)
from tehia.modulos.conversa.app.etapas import Decisao
from tehia.modulos.conversa.app.executor import ErroEfeito, ExecutorTransacional
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.processar_entrada import Origem, ProcessarEntrada
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto, SalvarEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import (
    ErroCanal,
    MensagemRecebida,
    ReciboEnvio,
    RespostaOpcao,
)
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.portas.eventos import EventoDominio
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FONE = "5511988887777"


def _msg(
    texto: str = "oi", tipo: str = "texto", id_externo: str = "m1", remetente: str = FONE
) -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=tipo,
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


@dataclass
class ProcessadorFake:
    resultado: Resultado[None, list[Erro]] = field(default_factory=lambda: Ok(None))
    chamadas: list[tuple[Entrada, bytes | None, Origem | None]] = field(default_factory=list)

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        self.chamadas.append((entrada, audio, origem))
        return self.resultado


@dataclass
class BaixadorFake:
    conteudo: bytes | None = b"ogg"
    pedidos: list[str] = field(default_factory=list)

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        self.pedidos.append(mensagem.id_externo)
        return self.conteudo


def _app(processador: ProcessadorFake, baixador: BaixadorFake | None = None) -> App:
    app = App(connector=InMemoryConnector())
    registrar_tarefas(app, processador, baixador if baixador is not None else BaixadorFake())
    return app


async def _rodar(app: App) -> None:
    async with app.open_async():
        await app.run_worker_async(wait=False)


async def _diferir_e_rodar(
    app: App, entrada: MensagemRecebida | RespostaOpcao, origem: Origem | None = None
) -> None:
    async with app.open_async():
        await diferir_mensagem(app, entrada, origem)
        await app.run_worker_async(wait=False)


# --- tarefa: desserializa e chama o motor -------------------------------------------------


async def test_tarefa_desserializa_mensagem_de_texto_e_chama_o_processador() -> None:
    proc = ProcessadorFake()
    await _diferir_e_rodar(_app(proc), _msg("comprar pão"))
    assert proc.chamadas == [(_msg("comprar pão"), None, None)]


async def test_tarefa_desserializa_resposta_de_opcao_com_a_origem() -> None:
    proc = ProcessadorFake()
    origem = Origem(canal="evolution", remetente=FONE)
    await _diferir_e_rodar(_app(proc), RespostaOpcao(opcao_id="p1:0", texto="Sim"), origem)
    assert proc.chamadas == [(RespostaOpcao(opcao_id="p1:0", texto="Sim"), None, origem)]


async def test_audio_e_baixado_pelo_adaptador_e_passado_em_audio() -> None:
    proc = ProcessadorFake()
    baixador = BaixadorFake(conteudo=b"bytes-do-audio")
    await _diferir_e_rodar(_app(proc, baixador), _msg("", tipo="audio", id_externo="a1"))
    assert baixador.pedidos == ["a1"]
    assert proc.chamadas[0][1] == b"bytes-do-audio"


async def test_audio_que_nao_baixa_segue_sem_bytes() -> None:
    proc = ProcessadorFake()
    await _diferir_e_rodar(_app(proc, BaixadorFake(conteudo=None)), _msg("", tipo="audio"))
    assert proc.chamadas[0][1] is None


async def test_texto_nao_aciona_o_baixador() -> None:
    baixador = BaixadorFake()
    await _diferir_e_rodar(_app(ProcessadorFake(), baixador), _msg("oi"))
    assert baixador.pedidos == []


async def test_erro_do_processador_faz_a_tarefa_falhar() -> None:
    proc = ProcessadorFake(resultado=Err([Erro("usuario.nao_encontrado", "x")]))
    app = _app(proc)
    tarefa = app.tasks["processar_mensagem"]
    async with app.open_async():
        with pytest.raises(RuntimeError, match="usuario.nao_encontrado"):
            await tarefa.func(entrada=serializar_entrada(_msg(), None))


# --- lock por usuário/remetente -----------------------------------------------------------


def test_lock_e_igual_para_o_mesmo_remetente_e_diferente_entre_remetentes() -> None:
    assert chave_lock("evolution", FONE) == chave_lock("evolution", FONE)
    assert chave_lock("evolution", FONE) != chave_lock("evolution", "5511977776666")
    assert chave_lock("evolution", FONE) != chave_lock("meta", FONE)


def test_lock_nao_expoe_o_telefone() -> None:
    assert FONE not in chave_lock("evolution", FONE)


async def test_job_diferido_leva_o_lock_do_remetente() -> None:
    app = _app(ProcessadorFake())
    async with app.open_async():
        await diferir_mensagem(app, _msg(id_externo="m1"))
        await diferir_mensagem(app, _msg(id_externo="m2"))
        await diferir_mensagem(app, _msg(id_externo="m3", remetente="5511977776666"))
        connector = cast(InMemoryConnector, app.connector)
        locks = [job["lock"] for job in connector.jobs.values()]
    assert locks[0] == locks[1] == chave_lock("evolution", FONE)
    assert locks[2] == chave_lock("evolution", "5511977776666")


# --- idempotência por id_entrada: retry da fase 2 não refaz a fase 1 -----------------------


class CanalQueFalhaUmaVez(FakeCanal):
    def __init__(self, falhas: int) -> None:
        super().__init__()
        self.falhas = falhas

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        if self.falhas > 0:
            self.falhas -= 1
            return Err(ErroCanal(codigo="canal.fora", mensagem="fora do ar"))
        return await super().enviar_texto(destino, texto)


class FakeUnidadeTrabalho:
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


@dataclass
class EtapaFake:
    nome: str = "padrao"
    chamadas: int = 0

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        self.chamadas += 1
        return Decisao(
            etapa="padrao",
            acoes=[
                EnviarTexto(ChaveTexto("geral.em_breve")),
                SalvarEstado("captura", "inicio", {"n": 1}),
            ],
        )


class EventosQueFalham(FakeEventos):
    falhar = True

    async def registrar(self, evento: EventoDominio) -> None:
        if self.falhar:
            raise RuntimeError("banco indisponivel")
        await super().registrar(evento)


@dataclass
class Cenario:
    proc: ProcessadorIdempotente
    canal: CanalQueFalhaUmaVez
    uow: FakeUnidadeTrabalho
    etapa: EtapaFake
    eventos: FakeEventos
    registro: FakeRegistroExecucao


def _montar(falhas_canal: int = 0, eventos: FakeEventos | None = None) -> Cenario:
    canal = CanalQueFalhaUmaVez(falhas_canal)
    uow = FakeUnidadeTrabalho()
    etapa = EtapaFake()
    estado = FakeRepositorioEstado()
    usados = eventos if eventos is not None else FakeEventos()
    cfg = FakeConfiguracao(valores={"numero_operador": "+5511999999999"})
    textos = Textos.carregar()
    detector = FakeDetectorCrise({"quero sumir": SinalCrise(termo_id="t1", versao_lista="v1")})
    etapa_crise = EtapaCrise(detector)
    efeitos = EfeitosLembrados(canal, FakeFila(), textos, FakeRegistroExecucao(), cfg)
    uc = ProcessarEntrada(
        identidade=FakeIdentidade(),
        transcricao=_SemTranscricao(),
        repositorio_estado=estado,
        roteador=Roteador(RegistroFluxos(), cfg, etapas=[etapa_crise, etapa]),
        etapa_crise=etapa_crise,
        transacional=ExecutorTransacional(estado, usados, FakePausa(), FakePerguntas(), textos),
        efeitos=efeitos,
        unidade_trabalho=uow,
        relogio=FakeRelogio(AGORA),
        config=cfg,
    )
    registro = FakeRegistroExecucao()
    proc = ProcessadorIdempotente(uc, efeitos, registro, FakeRelogio(AGORA))
    return Cenario(proc, canal, uow, etapa, usados, registro)


class _SemTranscricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Err(ErroTranscricao(codigo="transcricao.falhou", mensagem="sem"))


ORIGEM = Origem(canal="evolution", remetente=FONE)


async def test_retry_da_fase2_nao_reexecuta_a_fase1_nem_duplica_eventos() -> None:
    c = _montar(falhas_canal=1)
    with pytest.raises(ErroEfeito):
        await c.proc.executar(_msg("oi"), origem=ORIGEM)
    assert c.etapa.chamadas == 1
    assert c.uow.commits == 1
    assert [e.tipo for e in c.eventos.registrados] == ["rota.decidida"]

    resultado = await c.proc.executar(_msg("oi"), origem=ORIGEM)  # retry do job

    assert resultado == Ok(None)
    assert c.etapa.chamadas == 1  # fase 1 não rodou de novo
    assert c.uow.commits == 1
    assert [e.tipo for e in c.eventos.registrados] == ["rota.decidida"]
    assert len(c.canal.mensagens_enviadas) == 1  # a fase 2 pendente foi concluída


async def test_entrada_ja_processada_e_ignorada_sem_novos_efeitos() -> None:
    c = _montar()
    await c.proc.executar(_msg("oi"), origem=ORIGEM)
    await c.proc.executar(_msg("oi"), origem=ORIGEM)  # reentrega do mesmo id
    assert c.etapa.chamadas == 1
    assert c.uow.commits == 1
    assert len(c.canal.mensagens_enviadas) == 1
    assert [e.tipo for e in c.eventos.registrados] == ["rota.decidida"]


async def test_ids_diferentes_sao_processados_independentemente() -> None:
    c = _montar()
    await c.proc.executar(_msg("a", id_externo="m1"), origem=ORIGEM)
    await c.proc.executar(_msg("b", id_externo="m2"), origem=ORIGEM)
    assert c.etapa.chamadas == 2
    assert len(c.canal.mensagens_enviadas) == 2


async def test_falha_na_fase1_libera_a_entrada_para_o_retry_executar_a_fase1() -> None:
    eventos = EventosQueFalham()
    c = _montar(eventos=eventos)
    with pytest.raises(RuntimeError):
        await c.proc.executar(_msg("oi"), origem=ORIGEM)
    assert c.uow.commits == 0
    assert c.canal.mensagens_enviadas == []

    eventos.falhar = False
    resultado = await c.proc.executar(_msg("oi"), origem=ORIGEM)

    assert resultado == Ok(None)
    assert c.uow.commits == 1
    assert len(c.canal.mensagens_enviadas) == 1
