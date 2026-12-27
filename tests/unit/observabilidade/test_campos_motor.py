import pytest
import structlog

from tehia.observabilidade.logs import CAMPOS_PERMITIDOS, configurar_logs

CAMPOS_NOVOS = {"fluxo", "passo", "etapa", "acao", "tipo_evento", "id_entrada"}


def test_campos_do_motor_sao_permitidos() -> None:
    assert CAMPOS_NOVOS <= CAMPOS_PERMITIDOS
    assert "telefone" not in CAMPOS_PERMITIDOS
    assert "texto" not in CAMPOS_PERMITIDOS


def test_log_mantem_campos_do_motor_e_descarta_telefone_e_texto(
    capsys: pytest.CaptureFixture[str],
) -> None:
    structlog.reset_defaults()
    configurar_logs()

    log = structlog.get_logger()
    log.info(
        "evento_motor",
        evento="evento_motor",
        fluxo="captura",
        passo="perguntar_horario",
        etapa="inicio",
        acao="registrar_evento",
        tipo_evento="mensagem.recebida",
        id_entrada="entrada-123",
        telefone="+5511999999999",
        texto="oi, tudo bem?",
        destino="+5511888888888",
    )

    saida = capsys.readouterr().out
    assert "captura" in saida
    assert "perguntar_horario" in saida
    assert "inicio" in saida
    assert "registrar_evento" in saida
    assert "mensagem.recebida" in saida
    assert "entrada-123" in saida
    assert "+5511999999999" not in saida
    assert "oi, tudo bem?" not in saida
    assert "+5511888888888" not in saida
