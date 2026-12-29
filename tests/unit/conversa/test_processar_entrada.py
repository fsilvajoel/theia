"""Caso de uso ProcessarEntrada: identifica, transcreve, roteia, fase 1, commit, fase 2."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

import pytest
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

from tehia.modulos.conversa.app import processar_entrada
from tehia.modulos.conversa.app.etapas import Decisao
from tehia.modulos.conversa.app.executor import ExecutorEfeitos, ExecutorTransacional
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.processar_entrada import Origem, ProcessarEntrada
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
REMETENTE = "5511988887777"
ORIGEM = Origem(canal="evolution", remetente=REMETENTE)
GATILHO = "quero sumir"


def _msg(texto: str, tipo: str = "texto", id_externo: str = "m1") -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=REMETENTE,
        tipo=tipo,
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


class FakeTranscricao(TranscricaoPort):
    def __init__(self, texto: str | None) -> None:
        self.texto = texto
        self.recebidos: list[bytes] = []

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        self.recebidos.append(audio_bytes)
        if self.texto is None:
            return Err(ErroTranscricao(codigo="transcricao.falhou", mensagem="falhou"))
        return Ok(self.texto)


@dataclass
class FakeUnidadeTrabalho:
    canal: FakeCanal
    commits: int = 0
    rollbacks: int = 0
    enviadas_no_commit: list[int] = field(default_factory=list)

    async def commit(self) -> None:
        self.commits += 1
        self.enviadas_no_commit.append(len(self.canal.mensagens_enviadas))

    async def rollback(self) -> None:
        self.rollbacks += 1


@dataclass
class EtapaFake:
    """Etapa que decide sempre e guarda a entrada, o estado e o contexto recebidos."""

    nome: str = "padrao"
    chamadas: list[tuple[Entrada, EstadoConversa | None, Contexto]] = field(default_factory=list)

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        self.chamadas.append((entrada, estado, contexto))
        return Decisao(
            etapa="padrao",
            acoes=[
                EnviarTexto(ChaveTexto("geral.em_breve")),
                SalvarEstado("captura", "inicio", {"n": 1}),
            ],
        )


class EventosQueFalham(FakeEventos):
    async def registrar(self, evento: object) -> None:
        raise RuntimeError("banco indisponivel")


@dataclass
class Cenario:
    uc: ProcessarEntrada
    canal: FakeCanal
    uow: FakeUnidadeTrabalho
    etapa: EtapaFake
    estado: FakeRepositorioEstado
    eventos: FakeEventos
    pausa: FakePausa
    identidade: FakeIdentidade
    transcricao: FakeTranscricao
    config: FakeConfiguracao
    fila: FakeFila


def _montar(
    transcricao: str | None = "oi transcrito",
    config: dict[str, str] | None = None,
    eventos: FakeEventos | None = None,
) -> Cenario:
    canal = FakeCanal()
    uow = FakeUnidadeTrabalho(canal)
    etapa = EtapaFake()
    estado = FakeRepositorioEstado()
    eventos_usados = eventos if eventos is not None else FakeEventos()
    pausa = FakePausa()
    identidade = FakeIdentidade()
    tr = FakeTranscricao(transcricao)
    cfg = FakeConfiguracao(valores=dict(config or {"numero_operador": "+5511999999999"}))
    fila = FakeFila()
    textos = Textos.carregar()
    detector = FakeDetectorCrise({GATILHO: SinalCrise(termo_id="t1", versao_lista="v1")})
    etapa_crise = EtapaCrise(detector)
    roteador = Roteador(RegistroFluxos(), cfg, etapas=[etapa_crise, etapa])
    uc = ProcessarEntrada(
        identidade=identidade,
        transcricao=tr,
        repositorio_estado=estado,
        roteador=roteador,
        etapa_crise=etapa_crise,
        transacional=ExecutorTransacional(estado, eventos_usados, pausa, FakePerguntas(), textos),
        efeitos=ExecutorEfeitos(canal, fila, textos, FakeRegistroExecucao(), cfg),
        unidade_trabalho=uow,
        relogio=FakeRelogio(AGORA),
        config=cfg,
    )
    return Cenario(uc, canal, uow, etapa, estado, eventos_usados, pausa, identidade, tr, cfg, fila)


async def test_texto_roteia_grava_estado_commita_e_so_depois_envia() -> None:
    c = _montar()
    resultado = await c.uc.executar(_msg("oi"), origem=ORIGEM)
    assert resultado == Ok(None)
    assert c.uow.commits == 1
    assert c.uow.enviadas_no_commit == [0]  # nada enviado antes do commit
    assert len(c.canal.mensagens_enviadas) == 1
    assert c.canal.mensagens_enviadas[0][0] == REMETENTE
    usuario = await c.identidade.identificar("evolution", REMETENTE, AGORA)
    salvo = await c.estado.obter(usuario.id, AGORA)
    assert salvo is not None
    assert salvo.fluxo == "captura"
    assert [e.tipo for e in c.eventos.registrados] == ["rota.decidida"]


async def test_contexto_leva_id_da_mensagem_agora_e_flags_da_config() -> None:
    c = _montar(config={"bateria_ativa": "true", "roteamento_ia_ativo": "false"})
    await c.uc.executar(_msg("oi", id_externo="abc"), origem=ORIGEM)
    _, estado, contexto = c.etapa.chamadas[0]
    assert estado is None
    assert contexto.id_entrada == "abc"
    assert contexto.agora == AGORA
    assert contexto.usuario.destino == REMETENTE
    assert contexto.flags["bateria_ativa"] is True
    assert contexto.flags["roteamento_ia_ativo"] is False
    assert contexto.flags["eco_ativo"] is False


async def test_estado_vigente_chega_ao_roteador() -> None:
    c = _montar()
    usuario = await c.identidade.identificar("evolution", REMETENTE, AGORA)
    await c.estado.salvar(usuario.id, "captura", "pedir_nota", {}, AGORA)
    await c.uc.executar(_msg("oi"), origem=ORIGEM)
    _, estado, _ = c.etapa.chamadas[0]
    assert estado is not None
    assert estado.passo == "pedir_nota"


async def test_audio_e_transcrito_e_a_etapa_recebe_o_texto() -> None:
    c = _montar(transcricao="comprar pao")
    resultado = await c.uc.executar(_msg("", tipo="audio"), audio=b"\x00\x01", origem=ORIGEM)
    assert resultado == Ok(None)
    assert c.transcricao.recebidos == [b"\x00\x01"]
    entrada, _, _ = c.etapa.chamadas[0]
    assert isinstance(entrada, MensagemRecebida)
    assert entrada.texto == "comprar pao"
    assert entrada.tipo == "texto"


async def test_falha_de_transcricao_responde_audio_falhou_sem_rotear() -> None:
    c = _montar(transcricao=None)
    resultado = await c.uc.executar(_msg("", tipo="audio"), audio=b"\x00", origem=ORIGEM)
    assert resultado == Ok(None)
    assert c.etapa.chamadas == []
    assert len(c.canal.mensagens_enviadas) == 1
    assert c.canal.mensagens_enviadas[0][1] == Textos.carregar().textos["geral.audio_falhou"]


async def test_audio_sem_bytes_tambem_vira_audio_falhou() -> None:
    c = _montar()
    await c.uc.executar(_msg("", tipo="audio"), origem=ORIGEM)
    assert c.etapa.chamadas == []
    assert c.canal.mensagens_enviadas[0][1] == Textos.carregar().textos["geral.audio_falhou"]


async def test_audio_nunca_aparece_em_eventos_estado_ou_envios() -> None:
    c = _montar(transcricao="anota isso")
    await c.uc.executar(_msg("", tipo="audio"), audio=b"SEGREDO-AUDIO", origem=ORIGEM)
    tudo = repr(c.eventos.registrados) + repr(c.canal.mensagens_enviadas)
    usuario = await c.identidade.identificar("evolution", REMETENTE, AGORA)
    tudo += repr(await c.estado.obter(usuario.id, AGORA))
    assert "SEGREDO-AUDIO" not in tudo


async def test_eco_ativo_com_crise_responde_protocolo_e_nao_ecoa() -> None:
    c = _montar(config={"eco_ativo": "true", "numero_operador": "+5511999999999"})
    await c.identidade.set_status("evolution", REMETENTE, "ativo", AGORA)
    await c.uc.executar(_msg(f"as vezes {GATILHO}"), origem=ORIGEM)
    textos = Textos.carregar().textos
    enviados = [t for _, t in c.canal.mensagens_enviadas]
    assert textos["crise.resposta_fixa"] in enviados
    assert f"as vezes {GATILHO}" not in enviados
    assert len(c.pausa.pausas) == 1
    assert c.etapa.chamadas == []


async def test_crise_em_audio_transcrito_dispara_o_protocolo() -> None:
    c = _montar(transcricao=GATILHO)
    await c.identidade.set_status("evolution", REMETENTE, "ativo", AGORA)
    await c.uc.executar(_msg("", tipo="audio"), audio=b"\x01", origem=ORIGEM)
    assert len(c.pausa.pausas) == 1
    assert Textos.carregar().textos["crise.resposta_fixa"] in [
        t for _, t in c.canal.mensagens_enviadas
    ]


async def test_evento_proativo_identifica_por_id_do_usuario() -> None:
    c = _montar()
    usuario = await c.identidade.identificar("evolution", REMETENTE, AGORA)
    evento = EventoProativo(
        id_evento="lembrete:1:0",
        usuario_id=usuario.id,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={},
        disparado_em=AGORA,
    )
    resultado = await c.uc.executar(evento)
    assert resultado == Ok(None)
    _, _, contexto = c.etapa.chamadas[0]
    assert contexto.id_entrada == "lembrete:1:0"
    assert contexto.usuario.id == usuario.id


async def test_evento_proativo_de_usuario_inexistente_devolve_err() -> None:
    c = _montar()
    evento = EventoProativo(
        id_evento="x",
        usuario_id=UsuarioId(uuid4()),
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={},
        disparado_em=AGORA,
    )
    resultado = await c.uc.executar(evento)
    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro[0], Erro)
    assert c.etapa.chamadas == []


async def test_resposta_de_opcao_sem_origem_devolve_err() -> None:
    c = _montar()
    resultado = await c.uc.executar(RespostaOpcao(opcao_id="p:0", texto="Sim"))
    assert isinstance(resultado, Err)
    assert c.etapa.chamadas == []


async def test_resposta_de_opcao_com_origem_e_roteada() -> None:
    c = _montar()
    await c.uc.executar(RespostaOpcao(opcao_id="p:0", texto="Sim"), origem=ORIGEM)
    entrada, _, contexto = c.etapa.chamadas[0]
    assert isinstance(entrada, RespostaOpcao)
    assert contexto.id_entrada == "p:0"


async def test_falha_na_fase1_faz_rollback_sem_commit_e_sem_envio() -> None:
    c = _montar(eventos=EventosQueFalham())
    with pytest.raises(RuntimeError):
        await c.uc.executar(_msg("oi"), origem=ORIGEM)
    assert c.uow.commits == 0
    assert c.uow.rollbacks == 1
    assert c.canal.mensagens_enviadas == []


async def test_reprocessar_a_mesma_entrada_envia_uma_vez_so() -> None:
    c = _montar()
    await c.uc.executar(_msg("oi", id_externo="dup"), origem=ORIGEM)
    await c.uc.executar(_msg("oi", id_externo="dup"), origem=ORIGEM)
    assert len(c.canal.mensagens_enviadas) == 1


async def test_audio_without_consent_is_not_transcribed() -> None:
    c = _montar()
    c.identidade.consented = False
    resultado = await c.uc.executar(_msg("", tipo="audio"), audio=b"\x00", origem=ORIGEM)
    assert resultado == Ok(None)
    assert c.transcricao.recebidos == []
    assert c.etapa.chamadas == []
    assert c.canal.mensagens_enviadas == [
        (REMETENTE, Textos.carregar().textos["onboarding.audio_sem_aceite"])
    ]


@pytest.mark.parametrize("eco", ["false", "true"])
async def test_decisao_e_marcada_depois_do_commit_e_antes_de_enviar(
    monkeypatch: pytest.MonkeyPatch, eco: str
) -> None:
    c = _montar(config={"eco_ativo": eco})
    sent_at_mark: list[tuple[int, int]] = []
    monkeypatch.setattr(
        processar_entrada,
        "mark_decided",
        lambda: sent_at_mark.append((len(c.canal.mensagens_enviadas), c.uow.commits)),
    )

    await c.uc.executar(_msg("oi"), origem=ORIGEM)

    assert sent_at_mark == [(0, 0 if eco == "true" else 1)]
    assert len(c.canal.mensagens_enviadas) == 1
