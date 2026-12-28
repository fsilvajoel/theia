from datetime import datetime, timedelta, timezone
from uuid import uuid4

from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.composicao import EventosEmBuffer, ExtratorEmThread
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 11, 10, 0, tzinfo=timezone(timedelta(hours=-3)))


class _IAQueAnotaPrompt:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.prompts.append(prompt)
        return Ok({"tarefas": [{"descricao": "comprar pão", "peso": 1}]})

    def classificar_intencao(self, texto: str, intencoes: object) -> Resultado[str, ErroIA]:
        raise AssertionError


async def test_extracao_em_thread_repassa_a_lista_pendente() -> None:
    ia = _IAQueAnotaPrompt()
    base = ExtrairTarefas(ia, FakeConfiguracao(), EventosEmBuffer(), FakeRelogio(AGORA))
    eventos = FakeEventos()

    resultado = await ExtratorEmThread(base, eventos).executar(
        UsuarioId(uuid4()), "pode salvar", pendentes=(TarefaExtraida("comprar pão"),)
    )

    assert isinstance(resultado, Ok)
    assert ia.prompts[0].startswith("[revisar_tarefas rev-v1]")
    assert eventos.registrados[0].dados["prompt"] == "rev-v1"
