import json

import pytest
import structlog

from tehia.observabilidade.logs import configurar_logs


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
    assert dados["evento"] == "ia.falhou"
    assert dados["codigo"] == "http_402"
    assert dados["status"] == 402
    assert dados["provedor"] == "openrouter"
    assert dados["modelo"] == "m"
    assert "texto" not in dados
    assert "level" not in dados
