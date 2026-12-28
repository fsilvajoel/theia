"""Envio depois do commit, sem repetir, e a tarefa periódica atrás da flag."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Final

from procrastinate import App
from procrastinate.testing import InMemoryConnector
from structlog.testing import capture_logs
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

from tehia.adaptadores.procrastinate.fila import FilaProcrastinate
from tehia.apps.worker.composicao import (
    Compartilhadas,
    EventosEmBuffer,
    IAIndisponivel,
    TranscricaoIndisponivel,
    criar_worker,
)
from tehia.apps.worker.salas_avisos import TASK_NAME, deliver
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.salas.dominio.notice import OutgoingNotice
from tehia.settings import Settings
from tehia.shared.portas.email import EmailPort

from .support import NOW

_BASE_SETTINGS: Final[dict[str, object]] = {
    "DATABASE_URL": "postgresql+psycopg://tehia:tehia@localhost:5460/nao_usado",
    "EVOLUTION_API_KEY": "x",
    "WEBHOOK_APIKEY": "x",
    "CHAVE_MESTRA": "x",
}
_ROOMS: Final[dict[str, object]] = {
    "WEB_ATIVA": True,
    "WEB_URL_BASE": "https://tehia.test",
    "WEB_SEGREDO": "s" * 32,
    "SMTP_HOST": "smtp.teste",
    "EMAIL_REMETENTE": "oi@tehia.test",
    "DESAFIOS_ATIVOS": True,
    "SALAS_ATIVAS": True,
}


@dataclass
class _FailingFirst(EmailPort):
    tried: list[str] = field(default_factory=list)

    async def send(self, to: str, subject: str, body: str) -> None:
        self.tried.append(to)
        if len(self.tried) == 1:
            raise RuntimeError(f"recusado {to} {body}")


async def test_falha_num_envio_nao_para_os_outros_nem_e_repetida_e_o_log_e_limpo() -> None:
    email = _FailingFirst()
    notices = [
        OutgoingNotice(f"{name}@exemplo.com", "assunto", "corpo#token-secreto")
        for name in ("ana", "leo", "rui")
    ]

    with capture_logs() as logs:
        sent = await deliver(notices, email)

    assert sent == 2
    assert email.tried == ["ana@exemplo.com", "leo@exemplo.com", "rui@exemplo.com"]
    assert [entry["event"] for entry in logs] == ["salas.aviso_falhou"]
    assert "exemplo.com" not in str(logs)
    assert "token-secreto" not in str(logs)


def _worker(settings: Settings, now: datetime = NOW) -> App:
    clock = FakeRelogio(now)
    compartilhadas = Compartilhadas(
        canal=FakeCanal(),
        fila=FilaProcrastinate(settings, app=App(connector=InMemoryConnector())),
        transcricao=TranscricaoIndisponivel(),
        ia=IAIndisponivel(),
        relogio=clock,
        config=FakeConfiguracao(),
        textos=Textos.carregar(),
        extrator=ExtrairTarefas(IAIndisponivel(), FakeConfiguracao(), EventosEmBuffer(), clock),
    )
    return criar_worker(settings, compartilhadas=compartilhadas)


def _periodic(app: App) -> dict[str, str]:
    return {p.task.name: p.cron for p in app.periodic_registry.periodic_tasks.values()}


def test_com_a_flag_desligada_nao_ha_tarefa() -> None:
    # Web e e-mail completos: só a flag das salas separa este caso do ligado.
    app = _worker(Settings.model_validate(_BASE_SETTINGS | _ROOMS | {"SALAS_ATIVAS": False}))
    assert TASK_NAME not in app.tasks
    assert TASK_NAME not in _periodic(app)


def test_com_a_flag_ligada_roda_a_cada_minuto() -> None:
    app = _worker(Settings.model_validate(_BASE_SETTINGS | _ROOMS))
    assert _periodic(app)[TASK_NAME] == "* * * * *"
