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
    "codigo",
    "status",
    "provedor",
    "modelo",
    "tentativa",
    "nivel",
    # Endereço de redirecionamento recusado pelo conector do Muse (nunca a consulta).
    "uri_esquema",
    "uri_host",
    "uri_caminho",
    # Chaves nativas do structlog: nome do evento (constante no código) e carimbo de tempo.
    "event",
    "timestamp",
}


def silence_library_loggers() -> None:
    """Desativa logs detalhados de httpx e httpcore para não vazar URLs nem tokens."""
    for nome in ("httpx", "httpcore"):
        logging.getLogger(nome).setLevel(logging.WARNING)


def configurar_logs() -> None:
    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _renomear_nivel,  # type: ignore[list-item]
            _processador_campos_permitidos,  # type: ignore[list-item]
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def _renomear_nivel(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    """Troca a chave `level` (nativa do structlog) por `nivel`."""
    if "level" in evento_dicionario:
        evento_dicionario["nivel"] = evento_dicionario.pop("level")
    return evento_dicionario


class _FiltroHealth(logging.Filter):
    """Descarta registros do access log que mencionam `/health`."""

    def filter(self, record: logging.LogRecord) -> bool:
        return "/health" not in record.getMessage()


def filtrar_health_do_access_log() -> None:
    """Instala no logger `uvicorn.access` um filtro que descarta as linhas de `/health`."""
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _FiltroHealth) for f in logger.filters):
        logger.addFilter(_FiltroHealth())


_CONNECTOR_PREFIXES = ("/muse", "/.well-known/oauth-")


class _ConnectorQueryFilter(logging.Filter):
    """Tira os parâmetros de consulta das rotas do conector no access log do uvicorn."""

    def filter(self, record: logging.LogRecord) -> bool:
        # Argumentos do uvicorn: cliente, método, caminho com consulta, versão HTTP e status.
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3:
            path = args[2]
            if isinstance(path, str) and path.startswith(_CONNECTOR_PREFIXES):
                record.args = (*args[:2], path.split("?", 1)[0], *args[3:])
        return True


def redact_connector_query_in_access_log() -> None:
    """Pedido, código, desafio PKCE e ``state`` do conector não vão para o access log."""
    logger = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, _ConnectorQueryFilter) for f in logger.filters):
        logger.addFilter(_ConnectorQueryFilter())


def _processador_campos_permitidos(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    return {
        chave: valor for chave, valor in evento_dicionario.items() if chave in CAMPOS_PERMITIDOS
    }
