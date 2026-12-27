import json
import logging

import pytest
import structlog

from tehia.observabilidade.logs import configurar_logs, filtrar_health_do_access_log


def test_log_json_com_nivel_campos_novos_e_sem_campo_proibido(
    capsys: pytest.CaptureFixture[str],
) -> None:
    structlog.reset_defaults()
    configurar_logs()

    structlog.get_logger().warning(
        "ia.falhou",
        codigo="http_402",
        status=402,
        provedor="openrouter",
        modelo="m",
        texto="segredo do usuario",
    )

    dados = json.loads(capsys.readouterr().out)
    assert dados["nivel"] == "warning"
    assert dados["event"] == "ia.falhou"
    assert dados["codigo"] == "http_402"
    assert dados["status"] == 402
    assert dados["provedor"] == "openrouter"
    assert dados["modelo"] == "m"
    assert "texto" not in dados
    assert "level" not in dados


def _registro(mensagem: str) -> logging.LogRecord:
    return logging.LogRecord("uvicorn.access", logging.INFO, "", 0, mensagem, None, None)


def test_filtro_descarta_health_e_mantem_webhook() -> None:
    logger = logging.getLogger("uvicorn.access")
    filtrar_health_do_access_log()
    filtrar_health_do_access_log()  # idempotente
    try:
        assert not logger.filter(_registro('"GET /health HTTP/1.1" 200'))
        assert logger.filter(_registro('"POST /webhook/evolution HTTP/1.1" 200'))
    finally:
        for filtro in list(logger.filters):
            logger.removeFilter(filtro)
