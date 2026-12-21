import logging

import structlog

CAMPOS_PERMITIDOS = {
    "evento",
    "canal",
    "id_externo",
    "tipo",
    "latencia_ms",
    "versao",
    "fluxo",
    "passo",
    "etapa",
    "acao",
    "tipo_evento",
    "id_entrada",
}


def silence_library_loggers() -> None:
    """Desativa logs detalhados de httpx e httpcore para não vazar URLs nem tokens."""
    for nome in ("httpx", "httpcore"):
        logging.getLogger(nome).setLevel(logging.WARNING)


def configurar_logs() -> None:
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _processador_campos_permitidos,  # type: ignore[list-item]
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def _processador_campos_permitidos(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    return {
        chave: valor for chave, valor in evento_dicionario.items() if chave in CAMPOS_PERMITIDOS
    }
