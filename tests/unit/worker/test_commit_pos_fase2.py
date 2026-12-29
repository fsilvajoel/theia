"""MC-17: marcas do registro feitas após o commit da fase 1 precisam de commit próprio."""

from datetime import UTC, datetime, time

import pytest
from tests.fakes.bateria import FakeBateria
from tests.fakes.captura import FakeAlteracaoPeso, FakeExtrator, FakeRepositorioTarefas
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
from tests.fakes.pausa import FakePausa
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.turmas import reservar_vaga_livre

from tehia.apps.worker.composicao import Portas, montar_processador
from tehia.modulos.conversa.app.executor import ErroEfeito
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.lembretes.fluxos.lembrete import ConclusaoSemPontos
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, MensagemRecebida, ReciboEnvio
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Err, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


class Sessao:
    """Marcas só viram visíveis a outra sessão depois do commit (como no banco)."""

    def __init__(self) -> None:
        self.visiveis: set[str] = set()
        self.pendentes_add: set[str] = set()
        self.pendentes_del: set[str] = set()

    async def commit(self) -> None:
        self.visiveis |= self.pendentes_add
        self.visiveis -= self.pendentes_del
        self.pendentes_add.clear()
        self.pendentes_del.clear()

    async def rollback(self) -> None:
        self.pendentes_add.clear()
        self.pendentes_del.clear()

    async def marcar(self, chave: str, agora: datetime) -> bool:
        if chave in (self.visiveis | self.pendentes_add) - self.pendentes_del:
            return False
        self.pendentes_add.add(chave)
        self.pendentes_del.discard(chave)
        return True

    async def desmarcar(self, chave: str) -> None:
        self.pendentes_add.discard(chave)
        self.pendentes_del.add(chave)


class _Transcricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Err(ErroTranscricao(codigo="transcricao.falhou", mensagem="sem"))


class CanalFora(FakeCanal):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        return Err(ErroCanal(codigo="canal.fora", mensagem="fora"))


async def _concluir_onboarding(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    raise AssertionError("não deve ser chamado")


async def _apagar_dados(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    raise AssertionError("não deve ser chamado")


def _msg() -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente="5511988887777",
        tipo="texto",
        texto="oi",
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _montar(sessao: Sessao, canal: FakeCanal, config: dict[str, str]) -> Portas:
    return Portas(
        identidade=FakeIdentidade(),
        transcricao=_Transcricao(),
        repositorio_estado=FakeRepositorioEstado(),
        eventos=FakeEventos(),
        pausa=FakePausa(),
        perguntas=FakePerguntas(),
        canal=canal,
        fila=FakeFila(),
        registro=sessao,
        unidade_trabalho=sessao,
        relogio=FakeRelogio(AGORA),
        config=FakeConfiguracao(valores=config),
        dias=FakeDias(),
        textos=Textos.carregar(),
        extrator=FakeExtrator(),
        tarefas=FakeRepositorioTarefas(),
        alteracao_peso=FakeAlteracaoPeso(),
        lembretes=FakeRepositorioTarefas(),
        ia=FakeIA(),
        concluir_onboarding=_concluir_onboarding,
        record_consent=FakeRecordConsent(),
        reservar_vaga=reservar_vaga_livre,
        reminder_completion=ConclusaoSemPontos(FakeRepositorioTarefas()),
        invites=InviteService(FakeInviteRepository()),
        bateria=BateriaCasoDeUso(FakeBateria(), FakeDias()),
        cards=FakeCards(),
        guilds=FakeGuildRepository(),
        apagar_dados=_apagar_dados,
    )


async def test_marca_da_fase2_e_commitada_e_visivel_a_outra_sessao() -> None:
    sessao = Sessao()
    proc = montar_processador(_montar(sessao, FakeCanal(), {}))
    await proc.executar(_msg())
    assert "m1:0" in sessao.visiveis
    assert not sessao.pendentes_add


async def test_marca_do_eco_e_commitada() -> None:
    sessao = Sessao()
    proc = montar_processador(_montar(sessao, FakeCanal(), {"eco_ativo": "true"}))
    await proc.executar(_msg())
    assert "m1:eco" in sessao.visiveis


async def test_desmarcar_apos_falha_de_efeito_tambem_e_commitado() -> None:
    sessao = Sessao()
    proc = montar_processador(_montar(sessao, CanalFora(), {}))
    with pytest.raises(ErroEfeito):
        await proc.executar(_msg())
    assert "m1:0" not in sessao.visiveis
    assert not sessao.pendentes_add
    assert not sessao.pendentes_del
    assert "m1:entrada" in sessao.visiveis  # fase 1 já commitada: o retry não a refaz
