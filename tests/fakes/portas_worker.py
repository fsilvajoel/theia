"""Builder único de `Portas` com fakes para os testes do worker."""

from datetime import UTC, datetime, time

from tehia.apps.worker.composicao import Portas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.modulos.lembretes.fluxos.lembrete import ConclusaoSemPontos
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Err, Resultado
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
from tests.fakes.registro_execucao import FakeRegistroExecucao
from tests.fakes.turmas import reservar_vaga_livre

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


class _Uow:
    async def commit(self) -> None: ...

    async def rollback(self) -> None: ...


class _Transcricao:
    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        return Err(ErroTranscricao(codigo="transcricao.falhou", mensagem="sem"))


async def _concluir_onboarding(
    usuario_id: UsuarioId, nome: str, horario: time, agora: datetime
) -> Resultado[None, list[Erro]]:
    raise AssertionError("não deve ser chamado")


async def _apagar_dados(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    raise AssertionError("não deve ser chamado")


def portas_fake() -> tuple[Portas, FakeCanal, FakePausa, FakeEventos]:
    canal = FakeCanal()
    pausa = FakePausa()
    eventos = FakeEventos()
    portas = Portas(
        identidade=FakeIdentidade(),
        transcricao=_Transcricao(),
        repositorio_estado=FakeRepositorioEstado(),
        eventos=eventos,
        pausa=pausa,
        perguntas=FakePerguntas(),
        canal=canal,
        fila=FakeFila(),
        registro=FakeRegistroExecucao(),
        unidade_trabalho=_Uow(),
        relogio=FakeRelogio(AGORA),
        config=FakeConfiguracao(valores={"numero_operador": "+5511999999999"}),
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
    return portas, canal, pausa, eventos
