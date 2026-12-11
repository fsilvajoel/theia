import io
import logging

import structlog

from tehia.observabilidade.logs import CAMPOS_PERMITIDOS


def test_log_descarta_campos_nao_permitidos() -> None:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setLevel(logging.DEBUG)

    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _processador_campos_permitidos,  # type: ignore[list-item]
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(file=stream),
        cache_logger_on_first_use=False,
    )

    log = structlog.get_logger()
    log.info(
        "mensagem_recebida",
        evento="mensagem_recebida",
        telefone="+5511999999999",
        texto="oi, tudo bem?",
        id_externo="msg-123",
        latencia_ms=42,
    )

    saida = stream.getvalue()
    assert "+5511999999999" not in saida
    assert "oi, tudo bem?" not in saida
    assert "mensagem_recebida" in saida
    assert "msg-123" in saida
    assert "42" in saida


def _processador_campos_permitidos(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    return {
        chave: valor for chave, valor in evento_dicionario.items() if chave in CAMPOS_PERMITIDOS
    }
