"""Ligação dos adaptadores reais no worker, sem rede: fila, extração, eco, voto e áudio."""

import threading
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from procrastinate import App
from procrastinate.testing import InMemoryConnector
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.perguntas import FakePerguntas
from tests.unit.worker.test_registro_fluxos import _Cenario

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.worker.bateria import NOME_TAREFA_APAGAR_BATERIA
from tehia.apps.worker.cards import NOME_TAREFA_CARDS
from tehia.apps.worker.checkin import NOME_TAREFA_CHECKIN
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    ExtratorEmThread,
    IAIndisponivel,
    Portas,
    TranscricaoIndisponivel,
    criar_worker,
    montar_processador,
    resolver_voto,
)
from tehia.apps.worker.fechamento import NOME_TAREFA_FECHAMENTO
from tehia.apps.worker.guilds import TASK_NAME
from tehia.apps.worker.processador import EntregaMotor, ProcessadorEco
from tehia.apps.worker.tarefas import (
    NOME_TAREFA,
    NOME_TAREFA_LIMPEZA,
    NOME_TAREFA_PROATIVA,
)
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.app.processar_entrada import Origem
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.settings import Settings
from tehia.shared.conversa.acoes import ChaveTexto, Perguntar
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.portas.ia import ErroIA
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
TESTE = "remetente-teste@s.whatsapp.net"


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/nao_usado",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


def _msg(texto: str, remetente: str = TESTE, tipo: str = "texto") -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo=f"m-{uuid4()}",
        remetente=remetente,
        tipo=tipo,
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


# --- fila -----------------------------------------------------------------------


def _fila() -> tuple[FilaProcrastinate, InMemoryConnector]:
    conector = InMemoryConnector()
    return FilaProcrastinate(_settings(), app=App(connector=conector)), conector


async def test_agendar_tarefa_nao_registrada_no_app_da_fila_nao_da_keyerror() -> None:
    fila, conector = _fila()
    resultado = await fila.agendar(
        "lembrete.t1.1", AGORA + timedelta(hours=1), NOME_TAREFA_PROATIVA, {"id_evento": "x"}
    )
    assert isinstance(resultado, Ok)
    [job] = conector.jobs.values()
    assert job["task_name"] == NOME_TAREFA_PROATIVA
    assert job["queueing_lock"] == "lembrete.t1.1"


async def test_agendar_a_mesma_chave_duas_vezes_nao_duplica() -> None:
    fila, conector = _fila()
    quando = AGORA + timedelta(hours=1)
    await fila.agendar("lembrete.t1.1", quando, NOME_TAREFA_PROATIVA, {})
    repetido = await fila.agendar("lembrete.t1.1", quando, NOME_TAREFA_PROATIVA, {})
    assert not isinstance(repetido, Ok)
    assert repetido.erro.codigo == "fila.ja_enfileirado"
    assert len(conector.jobs) == 1


async def test_cancelar_cancela_o_job_pendente_da_chave() -> None:
    fila, conector = _fila()
    quando = AGORA + timedelta(hours=1)
    await fila.agendar("lembrete.t1.1", quando, NOME_TAREFA_PROATIVA, {})
    await fila.agendar("lembrete.t2.1", quando, NOME_TAREFA_PROATIVA, {})

    resultado = await fila.cancelar("lembrete.t1.1")

    assert isinstance(resultado, Ok)
    status = {job["queueing_lock"]: job["status"] for job in conector.jobs.values()}
    assert status == {"lembrete.t1.1": "cancelled", "lembrete.t2.1": "todo"}


async def test_cancelar_chave_sem_job_e_sucesso() -> None:
    fila, _ = _fila()
    assert isinstance(await fila.cancelar("nao-existe"), Ok)


async def test_enfileirar_leva_o_lock_do_remetente() -> None:
    fila, conector = _fila()
    await fila.enfileirar("qualquer", {"mensagem_id": "m1"}, queueing_lock="q1", lock="conversa:x")
    [job] = conector.jobs.values()
    assert job["lock"] == "conversa:x"
    assert job["queueing_lock"] == "q1"


# --- extração fora do loop ------------------------------------------------------


class _IAQueAnotaThread:
    def __init__(self) -> None:
        self.threads: list[int] = []
        self.prompts: list[str] = []

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.threads.append(threading.get_ident())
        self.prompts.append(prompt)
        return Ok({"tarefas": [{"descricao": "comprar pão", "peso": 1}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        raise AssertionError


async def test_extracao_roda_em_outra_thread_e_grava_eventos_na_sessao_do_job() -> None:
    ia = _IAQueAnotaThread()
    base = ExtrairTarefas(ia, FakeConfiguracao(), EventosEmBuffer(), FakeRelogio(AGORA))
    eventos = FakeEventos()

    resultado = await ExtratorEmThread(base, eventos).executar(UsuarioId(uuid4()), "comprar pão")

    assert isinstance(resultado, Ok)
    assert [t.descricao for t in resultado.valor] == ["Comprar pão"]
    assert ia.threads
    assert threading.get_ident() not in ia.threads
    assert [e.tipo for e in eventos.registrados] == ["captura.ia_chamada"]


async def test_extracao_em_thread_repassa_a_referencia_de_tempo_da_encaminhada() -> None:
    ia = _IAQueAnotaThread()
    base = ExtrairTarefas(ia, FakeConfiguracao(), EventosEmBuffer(), FakeRelogio(AGORA))
    recebida = AGORA - timedelta(days=5)

    resultado = await ExtratorEmThread(base, FakeEventos()).executar(
        UsuarioId(uuid4()), "comprar pão", recebida
    )

    assert isinstance(resultado, Ok)
    assert recebida.astimezone(ZoneInfo("America/Sao_Paulo")).isoformat() in ia.prompts[0]


async def test_extracao_sem_ia_configurada_vira_erro() -> None:
    base = ExtrairTarefas(
        IAIndisponivel(), FakeConfiguracao(), EventosEmBuffer(), FakeRelogio(AGORA)
    )
    resultado = await ExtratorEmThread(base, FakeEventos()).executar(UsuarioId(uuid4()), "x")
    assert not isinstance(resultado, Ok)


# --- eco controlado depois da crise ---------------------------------------------


class _Motor:
    def __init__(self) -> None:
        self.entradas: list[Entrada] = []

    async def executar(
        self, entrada: Entrada, *, audio: bytes | None = None, origem: Origem | None = None
    ) -> Resultado[None, list[Erro]]:
        self.entradas.append(entrada)
        return Ok(None)


class _Baixador:
    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        return None


class _Detector:
    def __init__(self, crise: bool) -> None:
        self._crise = crise

    def detectar(self, texto: str) -> SinalCrise | None:
        return SinalCrise(termo_id="t", versao_lista="v") if self._crise else None


def _entrega(crise: bool = False) -> tuple[EntregaMotor, _Motor, FakeCanal]:
    canal, motor = FakeCanal(), _Motor()
    eco = ProcessadorEco(canal=canal, eco_ativo=True, destino_teste=TESTE)
    return EntregaMotor(motor, _Baixador(), eco=eco, detector=_Detector(crise)), motor, canal


async def test_eco_ativo_devolve_a_mensagem_de_teste_sem_passar_pelo_motor() -> None:
    entrega, motor, canal = _entrega()
    await entrega.executar(_msg("teste-wa-abc123"))
    assert canal.mensagens_enviadas == [(TESTE, "teste-wa-abc123")]
    assert motor.entradas == []


async def test_eco_ativo_com_sinal_de_crise_vai_ao_motor() -> None:
    entrega, motor, canal = _entrega(crise=True)
    await entrega.executar(_msg("teste-wa-abc123"))
    assert canal.mensagens_enviadas == []
    assert len(motor.entradas) == 1


async def test_eco_ativo_outras_mensagens_vao_ao_motor() -> None:
    entrega, motor, canal = _entrega()
    await entrega.executar(_msg("comprar pão"))
    await entrega.executar(_msg("teste-wa-abc", remetente="outro@s.whatsapp.net"))
    assert canal.mensagens_enviadas == []
    assert len(motor.entradas) == 2


# --- voto de enquete ------------------------------------------------------------


async def test_voto_vira_resposta_da_pergunta_aberta_mais_recente() -> None:
    identidade, perguntas = FakeIdentidade(), FakePerguntas()
    usuario = await identidade.identificar("evolution", TESTE, AGORA)
    pergunta_id = PerguntaId(uuid4())
    await perguntas.registrar(
        usuario.id,
        Perguntar(
            pergunta_id=pergunta_id,
            fluxo="captura",
            chave=ChaveTexto("captura.confirmar"),
            opcoes=(),
            expira_em=AGORA + timedelta(hours=1),
        ),
        ("Salvar", "Mudar", "Descartar"),
        AGORA,
    )
    portas = _portas_minimas(identidade, perguntas)

    voto = await resolver_voto(portas, replace(_msg("2"), tipo="voto"))

    assert voto is not None
    resposta, origem = voto
    assert resposta.opcao_id == str(pergunta_id)
    assert resposta.texto == "2"
    assert origem == Origem(canal="evolution", remetente=TESTE)


async def test_voto_sem_pergunta_aberta_e_descartado() -> None:
    portas = _portas_minimas(FakeIdentidade(), FakePerguntas())
    assert await resolver_voto(portas, replace(_msg("1"), tipo="voto")) is None


def _portas_minimas(identidade: FakeIdentidade, perguntas: FakePerguntas) -> Portas:
    cenario = _Cenario()
    return replace(
        cenario.portas,
        identidade=identidade,
        perguntas=perguntas,
        relogio=FakeRelogio(AGORA),
    )


# --- app do worker --------------------------------------------------------------


def test_criar_worker_registra_todas_as_tarefas_sem_tocar_a_rede() -> None:
    settings = _settings()
    compartilhadas = Compartilhadas(
        canal=FakeCanal(),
        fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
        transcricao=TranscricaoIndisponivel(),
        ia=IAIndisponivel(),
        relogio=FakeRelogio(AGORA),
        config=FakeConfiguracao(),
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(
            IAIndisponivel(), FakeConfiguracao(), EventosEmBuffer(), FakeRelogio(AGORA)
        ),
    )

    app = criar_worker(settings, compartilhadas=compartilhadas)

    assert {
        "tehia.adaptadores.procrastinate.tarefas.processar_mensagem",
        NOME_TAREFA,
        NOME_TAREFA_PROATIVA,
        NOME_TAREFA_LIMPEZA,
        NOME_TAREFA_FECHAMENTO,
        NOME_TAREFA_CHECKIN,
        NOME_TAREFA_APAGAR_BATERIA,
        NOME_TAREFA_CARDS,
        TASK_NAME,
    } <= set(app.tasks)
    periodicas = [p.task.name for p in app.periodic_registry.periodic_tasks.values()]
    assert sorted(periodicas) == sorted(
        [
            NOME_TAREFA_LIMPEZA,
            NOME_TAREFA_FECHAMENTO,
            NOME_TAREFA_CHECKIN,
            NOME_TAREFA_APAGAR_BATERIA,
            NOME_TAREFA_CARDS,
            TASK_NAME,
        ]
    )


# --- transcrição fora do loop ----------------------------------------------------


class _TranscricaoQueAnotaThread:
    def __init__(self) -> None:
        self.threads: list[int] = []

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        self.threads.append(threading.get_ident())
        return Ok("comprar pão")


async def test_transcricao_roda_em_outra_thread_e_o_texto_vai_ao_fluxo() -> None:
    cenario = _Cenario()
    transcricao = _TranscricaoQueAnotaThread()
    portas = replace(cenario.portas, transcricao=transcricao)
    processador = montar_processador(portas)

    await processador.executar(
        _msg("", remetente=cenario.usuario.destino, tipo="audio"), audio=b"x"
    )

    assert transcricao.threads
    assert threading.get_ident() not in transcricao.threads
    assert [texto for _, texto in cenario.extrator.chamadas] == ["comprar pão"]
