"""FL-19: registro dos fluxos de produção no worker."""

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest
from tests.fakes.bateria import FakeBateria
from tests.fakes.captura import FakeAlteracaoPeso, FakeExtrator, FakeRepositorioTarefas
from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository, FakeSummaryPreference
from tests.fakes.consent import FakeRecordConsent
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_cards import FakeCards
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias
from tests.fakes.guilds import FakeGuildRepository
from tests.fakes.ia import FakeIA
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.invites import FakeInviteRepository
from tests.fakes.muse import FakeMuseRepository
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.portas_worker import portas_fake
from tests.fakes.registro_execucao import FakeRegistroExecucao
from tests.fakes.turmas import reservar_vaga_livre

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.apps.worker.composicao import (
    Portas,
    montar_processador,
    registro_de_fluxos,
)
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.tarefa.casos_de_uso.actions import TaskActions
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem, StatusTarefa
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.desafios.fluxos.challenge_flow import ChallengeAccess
from tehia.modulos.guildas.casos_de_uso.guilds import GuildService
from tehia.modulos.lembretes.fluxos.lembrete import ConclusaoSemPontos
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.dominio.bateria import Bateria, ConsentimentoBateria
from tehia.modulos.pontuacao.fluxos.bateria import pergunta_bateria
from tehia.settings import Settings
from tehia.shared.conversa.acoes import EnviarTexto
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
FONE = "5511988887777@s.whatsapp.net"
FLUXOS_DE_PRODUCAO = {
    "onboarding",
    "captura",
    "listar",
    "lembrete",
    "apagar",
    "pausar",
    "voltar",
    "ajuda",
    "cutucada",
    "guilda",
    "card",
    "bateria_consentimento",
    "bateria",
    "bateria_revogar",
    "peso",
    "meta",
    "muse",
    "muse_sair",
    "concluir",
    "desafio",
    "progresso",
    "resumo_desligar",
    "resumo_ligar",
    "resumo_horario",
}


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _Transcricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        raise AssertionError("não deve transcrever")


async def _concluir(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _apagar(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _lock_account(user_id: UsuarioId) -> bool:
    return True


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://localhost:5432/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
        NUMERO_OPERADOR="5511999999999",
    )


class _Cenario:
    def __init__(self, extrator: FakeExtrator | None = None) -> None:
        self.canal = FakeCanal()
        self.eventos = FakeEventos()
        self.perguntas = FakePerguntas()
        self.extrator = extrator or FakeExtrator()
        self.identidade = FakeIdentidade()
        self.tarefas = FakeRepositorioTarefas()
        self.fila = FakeFila()
        self.usuario = UsuarioContexto(
            id=UsuarioId(uuid4()),
            status="ativo",
            fuso="America/Sao_Paulo",
            destino=FONE,
            consented=True,
        )
        self.identidade._por_chave[("evolution", FONE)] = self.usuario  # noqa: SLF001
        self.identidade._por_id[self.usuario.id] = self.usuario  # noqa: SLF001
        self.portas = Portas(
            muse=FakeMuseRepository(),
            summary=FakeSummaryPreference(),
            challenges=ChallengeAccess(FakeChallengeRepository(), FakeActiveDays(), _lock_account),
            identidade=self.identidade,
            transcricao=_Transcricao(),
            repositorio_estado=FakeRepositorioEstado(),
            eventos=self.eventos,
            pausa=FakePausa(),
            perguntas=self.perguntas,
            canal=self.canal,
            fila=self.fila,
            registro=FakeRegistroExecucao(),
            unidade_trabalho=_Uow(),
            relogio=FakeRelogio(AGORA),
            config=ConfiguracaoSettings(_settings()),
            textos=Textos.carregar(),
            extrator=self.extrator,
            tarefas=self.tarefas,
            alteracao_peso=FakeAlteracaoPeso(),
            lembretes=self.tarefas,
            ia=FakeIA(),
            concluir_onboarding=_concluir,
            record_consent=FakeRecordConsent(),
            reservar_vaga=reservar_vaga_livre,
            reminder_completion=ConclusaoSemPontos(self.tarefas),
            invites=InviteService(FakeInviteRepository()),
            bateria=BateriaCasoDeUso(FakeBateria(), FakeDias()),
            cards=FakeCards(),
            guilds=FakeGuildRepository(),
            apagar_dados=_apagar,
            dias=FakeDias(),
        )
        self.processador = montar_processador(self.portas)


def _msg(texto: str, id_externo: str = "m1") -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=FONE,
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def test_registro_tem_exatamente_os_fluxos_de_producao() -> None:
    registro = registro_de_fluxos(_Cenario().portas)
    assert set(registro.nomes) == FLUXOS_DE_PRODUCAO
    for nome in FLUXOS_DE_PRODUCAO:
        fluxo = registro.obter(nome)
        assert fluxo is not None
        assert fluxo.nome == nome


def test_todo_comando_e_toda_regra_apontam_para_fluxo_registrado() -> None:
    portas = replace(_Cenario().portas, task_actions=TaskActions(Mock(), Mock()))
    registro = registro_de_fluxos(portas)
    assert set(registro.comandos) >= {"apagar", "pausar", "parar", "voltar", "ajuda"}
    for destino in registro.comandos.values():
        assert registro.obter(destino) is not None
    for _padrao, destino in registro.regras:
        assert registro.obter(destino) is not None
    assert registro.obter("captura") is not None  # fluxo padrão
    assert registro.obter("onboarding") is not None  # fluxo de cadastro


async def test_texto_livre_vai_para_a_captura_e_pergunta_confirmacao() -> None:
    tarefa = TarefaExtraida(descricao="comprar pão", quando=None, peso=1)
    c = _Cenario(FakeExtrator(Ok([tarefa])))
    await c.processador.executar(_msg("comprar pão amanhã"))
    assert c.extrator.chamadas == [(c.usuario.id, "comprar pão amanhã")]
    aberta = await c.perguntas.aberta_mais_recente(c.usuario.id, AGORA)
    assert aberta is not None
    assert aberta.fluxo == "captura"
    assert len(c.canal.perguntas_feitas) == 1


async def test_evento_de_fluxo_nao_registrado_e_suprimido_sem_derrubar() -> None:
    c = _Cenario()
    evento = EventoProativo(
        id_evento="inexistente.x.1",
        usuario_id=c.usuario.id,
        fluxo="inexistente",
        tipo="inexistente.toque",
        dados={"toque": 1},
        disparado_em=AGORA,
    )
    resultado = await c.processador.executar(evento)
    assert isinstance(resultado, Ok)
    assert "proativo.suprimido" in [e.tipo for e in c.eventos.registrados]
    assert c.canal.mensagens_enviadas == []


async def _tarefa_lembrada(c: _Cenario) -> tuple[str, EventoProativo]:
    [tarefa] = await c.tarefas.criar(
        c.usuario.id, [NovaTarefa("Pagar a luz", Origem.TEXTO, 1, AGORA)], AGORA
    )
    evento = EventoProativo(
        id_evento=f"lembrete.{tarefa.id}.1",
        usuario_id=c.usuario.id,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={"tarefa_id": str(tarefa.id), "toque": 1, "devido_em": AGORA.isoformat()},
        disparado_em=AGORA,
    )
    return str(tarefa.id), evento


async def test_toque_do_lembrete_pergunta_e_agenda_o_proximo_uma_vez_so() -> None:
    c = _Cenario()
    tarefa_id, evento = await _tarefa_lembrada(c)
    assert isinstance(await c.processador.executar(evento), Ok)
    assert isinstance(await c.processador.executar(evento), Ok)  # reentrega do job
    assert len(c.canal.perguntas_feitas) == 1
    _, _, texto, opcoes = c.canal.perguntas_feitas[0]
    assert texto == "Hora de: Pagar a luz"
    assert opcoes == ("Fiz", "Adiar 15 min", "Hoje não")
    assert [a[0] for a in c.fila.agendadas] == [f"lembrete.{tarefa_id}.2"]


async def test_fiz_em_texto_conclui_e_cancela_o_proximo_toque_sem_captura() -> None:
    c = _Cenario()
    tarefa_id, evento = await _tarefa_lembrada(c)
    await c.processador.executar(evento)
    await c.processador.executar(_msg("Fiz", "m-fiz"))
    assert c.extrator.chamadas == []
    assert c.tarefas.tarefas[0].status is StatusTarefa.FEITA
    assert f"lembrete.{tarefa_id}.2" in c.fila.canceladas
    assert c.canal.mensagens_enviadas[-1][1] == "Feito! Marquei aqui como concluída."


async def test_adiar_por_numero_reagenda_em_15_minutos() -> None:
    c = _Cenario()
    tarefa_id, evento = await _tarefa_lembrada(c)
    await c.processador.executar(evento)
    await c.processador.executar(_msg("2", "m-adiar"))
    chave, quando, _, _ = c.fila.agendadas[-1]
    assert chave == f"lembrete.{tarefa_id}.2.adiado"
    assert quando == AGORA + timedelta(minutes=15)
    assert c.tarefas.tarefas[0].status is StatusTarefa.PENDENTE


async def test_usuario_pausado_nao_recebe_lembrete() -> None:
    c = _Cenario()
    _, evento = await _tarefa_lembrada(c)
    pausado = replace(c.usuario, status="pausado")
    c.identidade._por_id[c.usuario.id] = pausado  # noqa: SLF001
    await c.processador.executar(evento)
    assert c.canal.perguntas_feitas == []
    assert c.fila.agendadas == []
    assert "proativo.suprimido" in [e.tipo for e in c.eventos.registrados]


@pytest.mark.parametrize("resposta", ["1", "Baixa"])
async def test_resposta_de_bateria_so_muda_a_meta_e_nao_deixa_rastro(
    resposta: str, caplog: pytest.LogCaptureFixture, capsys: pytest.CaptureFixture[str]
) -> None:
    c = _Cenario()
    repositorio = FakeBateria()
    repositorio.consentimentos[c.usuario.id] = ConsentimentoBateria.ACEITO
    config = FakeConfiguracao(
        {"bateria_ativa": "true", "bateria_encerramento": "2027-03-01"},
    )
    portas = replace(
        c.portas, config=config, bateria=BateriaCasoDeUso(repositorio, repositorio.dias)
    )
    pergunta = pergunta_bateria(AGORA, c.usuario.fuso)
    opcoes = tuple(portas.textos.renderizar(chave, {}) for chave in pergunta.opcoes)
    rotulos = tuple(opcao.valor for opcao in opcoes if isinstance(opcao, Ok))
    await c.perguntas.registrar(c.usuario.id, pergunta, rotulos, AGORA)

    await montar_processador(portas).executar(_msg(resposta))

    assert list(repositorio.valores.values()) == [Bateria.BAIXA]
    [(_, texto)] = c.canal.mensagens_enviadas
    assert "10 pontos" in texto
    saida = capsys.readouterr()
    registrado = caplog.text + saida.out + saida.err
    registrado += "".join(f"{e.tipo} {dict(e.dados)}" for e in c.eventos.registrados)
    assert "baixa" not in registrado.lower()
    assert c.extrator.chamadas == []


async def test_reprocessar_resposta_depois_do_encerramento_nao_restaura_o_valor() -> None:
    c = _Cenario()
    repositorio = FakeBateria()
    repositorio.consentimentos[c.usuario.id] = ConsentimentoBateria.ACEITO
    encerrada = _settings().model_copy(
        update={"BATERIA_ATIVA": True, "BATERIA_ENCERRAMENTO": "2026-01-01"}
    )
    portas = replace(
        c.portas,
        config=ConfiguracaoSettings(encerrada),
        bateria=BateriaCasoDeUso(repositorio, repositorio.dias),
    )
    pergunta = pergunta_bateria(AGORA, c.usuario.fuso)
    await c.perguntas.registrar(c.usuario.id, pergunta, ("Baixa", "Média", "Cheia", "Pular"), AGORA)

    await montar_processador(portas).executar(_msg("1"))

    assert repositorio.valores == {}
    assert repositorio.dias.dias == {}


async def test_link_de_guilda_passa_pelo_cadastro_e_entra_ao_terminar() -> None:
    c = _Cenario()
    guilds = FakeGuildRepository()
    owner = UsuarioId(uuid4())
    await GuildService(guilds).create(owner, "Firmes", AGORA)
    [guild] = guilds.guilds.values()
    c.identidade._por_id[c.usuario.id] = replace(c.usuario, status="novo")  # noqa: SLF001
    c.identidade._por_chave[("evolution", FONE)] = replace(c.usuario, status="novo")  # noqa: SLF001
    config = FakeConfiguracao({"guildas_ativas": "true", "guildas_bloqueio_dia8": "false"})
    processador = montar_processador(replace(c.portas, config=config, guilds=guilds))

    for index, texto in enumerate((f"ENTRAR {guild.code}", "1", "Bia", "pular", "bia")):
        assert isinstance(await processador.executar(_msg(texto, f"m{index}")), Ok)

    assert c.usuario.id in guilds.members[guild.id]
    assert c.extrator.chamadas == []


async def test_onboarding_sends_the_terms_link_from_the_configured_portal() -> None:
    portas, _, _, _ = portas_fake()
    portas = replace(portas, config=FakeConfiguracao({"web_url_base": "https://tehia.example"}))
    flow = registro_de_fluxos(portas).obter("onboarding")
    assert flow is not None
    context = Contexto(
        usuario=UsuarioContexto(UsuarioId(uuid4()), "novo", "America/Sao_Paulo", FONE),
        agora=AGORA,
        id_entrada="m1",
        flags={},
    )
    message = MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente=FONE,
        tipo="texto",
        texto="oi",
        encaminhada=False,
        recebida_em="",
    )
    result = await flow.iniciar(message, context)
    assert isinstance(result, Ok)
    links = [a.variaveis.get("link") for a in result.valor if isinstance(a, EnviarTexto)]
    assert "https://tehia.example/termo" in links
