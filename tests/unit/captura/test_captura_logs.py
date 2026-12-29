"""Logs da extração de tarefas: só código e tipo, nunca o texto nem o usuário."""

import pytest
from structlog.testing import capture_logs
from tests.fakes.captura import FakeExtrator
from tests.unit.captura.support import USUARIO_ID, actions_of, build_context, sent_keys
from tests.unit.captura.test_captura import ORIGINAL, _fluxo, _msg

from tehia.shared.conversa.acoes import EnviarTexto, LimparEstado
from tehia.shared.erros import Erro
from tehia.shared.resultado import Err


@pytest.mark.asyncio
async def test_extrator_com_erro_loga_codigo_e_tipo_e_mantem_resposta() -> None:
    fluxo, _, _ = _fluxo()
    fluxo._extrator = FakeExtrator(Err(Erro("http_402", "sem credito")))  # noqa: SLF001
    with capture_logs() as logs:
        acoes = actions_of(await fluxo.iniciar(_msg(ORIGINAL, "audio"), build_context()))
    assert sent_keys(acoes) == ["captura.nao_entendi"]
    assert any(isinstance(a, LimparEstado) for a in acoes)
    assert any(isinstance(a, EnviarTexto) for a in acoes)
    eventos = [e for e in logs if e["event"] == "captura.extracao_falhou"]
    assert len(eventos) == 1
    assert eventos[0]["codigo"] == "http_402"
    assert eventos[0]["tipo"] == "audio"
    assert eventos[0]["log_level"] == "warning"
    assert "xyzoriginalunico" not in repr(logs)
    assert str(USUARIO_ID) not in repr(logs)


@pytest.mark.asyncio
async def test_lista_vazia_loga_sem_tarefas() -> None:
    fluxo, _, _ = _fluxo(tarefas=[])
    with capture_logs() as logs:
        acoes = actions_of(await fluxo.iniciar(_msg(ORIGINAL), build_context()))
    assert sent_keys(acoes) == ["captura.sem_tarefa"]
    assert [e["event"] for e in logs] == ["captura.sem_tarefas"]
    assert str(USUARIO_ID) not in repr(logs)
