"""Um funil só de log: uma linha JSON por evento, com lista de campos permitidos (ADR 0021).

Os registros do ``structlog`` (código da Tehia) passam pelo processador de campos; os do
``logging`` padrão (uvicorn, Procrastinate, SQLAlchemy etc.) têm a mensagem livre, os
argumentos e o traceback descartados: saem só origem, nível, tipo e código do erro e os
identificadores do job.
"""

import json
import logging
import sys
import threading
from collections.abc import Mapping
from datetime import UTC, datetime
from types import TracebackType

import structlog

CAMPOS_PERMITIDOS = {
    "evento",
    "canal",
    "id_externo",
    "tipo",
    "latencia_ms",
    "decisao_ms",
    "envio_ms",
    # Só números: espera na fila, idas ao banco e duração de cada etapa da decisão.
    "fila_ms",
    "idas_banco",
    "banco_ms",
    "download_ms",
    "preparo_ms",
    "identificacao_ms",
    "transcricao_ms",
    "estado_ms",
    "roteamento_ms",
    "ia_ms",
    "gravacao_ms",
    "versao",
    "fluxo",
    "passo",
    "etapa",
    "acao",
    "tipo_evento",
    "id_entrada",
    "codigo",
    "status",
    "status_http",
    "provedor",
    "modelo",
    "tentativa",
    "nivel",
    "servico",
    # Registros de bibliotecas: nome do logger e identificadores do job.
    "origem",
    "tarefa",
    "id_job",
    # Nome de uma chave de configuração (constante no código), nunca o valor.
    "parametro",
    # Endereço de redirecionamento recusado pelo conector do Muse (nunca a consulta).
    "uri_esquema",
    "uri_host",
    "uri_caminho",
    # Contagem agregada de itens, nunca conteúdo.
    "quantidade",
    # Carimbo de tempo do structlog.
    "timestamp",
}

_EVENTO_BIBLIOTECA = "log.biblioteca"
_EVENTO_NAO_TRATADO = "processo.erro_nao_tratado"
_LOGGERS_UVICORN = ("uvicorn", "uvicorn.error", "uvicorn.asgi")


def silence_library_loggers() -> None:
    """Desativa logs detalhados de httpx e httpcore para não vazar URLs nem tokens."""
    for nome in ("httpx", "httpcore"):
        logging.getLogger(nome).setLevel(logging.WARNING)


def configurar_logs(servico: str = "api") -> None:
    """Configura ``structlog`` e ``logging`` para o processo do serviço informado.

    Deve rodar na importação do app: o ``basicConfig`` da CLI do Procrastinate vem depois
    e não faz nada quando o logger raiz já tem handler.
    """

    def _marcar_servico(
        logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
    ) -> dict[str, object]:
        evento_dicionario["servico"] = servico
        return evento_dicionario

    structlog.configure(
        processors=[
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _marcar_servico,  # type: ignore[list-item]
            _renomear_chaves,  # type: ignore[list-item]
            _processador_campos_permitidos,  # type: ignore[list-item]
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    _configurar_logging_padrao(servico)


def _configurar_logging_padrao(servico: str) -> None:
    handler = _SaidaPadrao()
    handler.setFormatter(_FormatadorBiblioteca(servico))
    raiz = logging.getLogger()
    raiz.handlers = [handler]
    raiz.setLevel(logging.INFO)
    # O uvicorn instala handlers próprios antes de importar o app.
    for nome in _LOGGERS_UVICORN:
        logger = logging.getLogger(nome)
        logger.handlers = []
        logger.propagate = True
    # Access log sempre desligado: o caminho traz tokens (ex.: ``/g/{token}``) e o IP.
    acesso = logging.getLogger("uvicorn.access")
    acesso.handlers = []
    acesso.propagate = False
    logging.captureWarnings(True)
    sys.excepthook = _registrar_nao_tratado
    threading.excepthook = _registrar_nao_tratado_em_thread


class _SaidaPadrao(logging.Handler):
    """Escreve no ``stdout`` vigente no momento de cada registro."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            sys.stdout.write(self.format(record) + "\n")
            sys.stdout.flush()
        except Exception:  # noqa: BLE001
            self.handleError(record)

    def handleError(self, record: logging.LogRecord) -> None:
        # O padrão do ``logging`` imprimiria a mensagem e os argumentos no stderr.
        sys.stderr.write('{"evento": "log.falha_de_escrita"}\n')


class _FormatadorBiblioteca(logging.Formatter):
    """JSON só com campos permitidos; mensagem, argumentos e traceback não são lidos."""

    def __init__(self, servico: str) -> None:
        super().__init__()
        self._servico = servico

    def format(self, record: logging.LogRecord) -> str:
        dados: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "nivel": record.levelname.lower(),
            "servico": self._servico,
            "origem": record.name,
            "evento": _EVENTO_BIBLIOTECA,
        }
        # ``exc_info=False`` chega cru (o Procrastinate passa assim em todo fim de job).
        if record.exc_info and record.exc_info[1] is not None:
            dados.update(_campos_do_erro(record.exc_info[1]))
        if record.name.startswith("procrastinate"):
            dados.update(_campos_do_job(record.__dict__))
        permitidos = {c: v for c, v in dados.items() if c in CAMPOS_PERMITIDOS}
        return json.dumps(permitidos)


def _campos_do_erro(erro: BaseException) -> dict[str, str]:
    """Tipo do erro e, em erro de banco, o SQLSTATE. Nunca ``str(erro)``."""
    campos = {"tipo": type(erro).__name__}
    codigo = getattr(erro, "sqlstate", None) or getattr(
        getattr(erro, "orig", None), "sqlstate", None
    )
    if isinstance(codigo, str):
        campos["codigo"] = codigo
    return campos


def _campos_do_job(registro: Mapping[str, object]) -> dict[str, str | int]:
    """Do ``extra`` do Procrastinate saem só tarefa, id, tentativa e a ação (constante).

    O ``job`` também traz ``task_kwargs``, ``lock`` e ``call_string``: nunca são copiados.
    """
    campos: dict[str, str | int] = {}
    acao = registro.get("action")
    if isinstance(acao, str):
        campos["acao"] = acao
    job = registro.get("job")
    if isinstance(job, dict):
        tarefa = job.get("task_name")
        if isinstance(tarefa, str):
            campos["tarefa"] = tarefa
        for destino, origem in (("id_job", "id"), ("tentativa", "attempts")):
            valor = job.get(origem)
            if isinstance(valor, int):
                campos[destino] = valor
    return campos


def _registrar_nao_tratado(
    tipo: type[BaseException], erro: BaseException, rastro: TracebackType | None
) -> None:
    logging.getLogger("tehia").critical(_EVENTO_NAO_TRATADO, exc_info=(tipo, erro, rastro))


def _registrar_nao_tratado_em_thread(args: threading.ExceptHookArgs) -> None:
    erro = args.exc_value or args.exc_type()
    _registrar_nao_tratado(args.exc_type, erro, args.exc_traceback)


def _renomear_chaves(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    """``level`` vira ``nivel``; o nome posicional do evento (``event``) vira ``evento``."""
    if "level" in evento_dicionario:
        evento_dicionario["nivel"] = evento_dicionario.pop("level")
    if "event" in evento_dicionario:
        evento_dicionario.setdefault("evento", evento_dicionario.pop("event"))
    return evento_dicionario


def _processador_campos_permitidos(
    logger: object, nome_metodo: str, evento_dicionario: dict[str, object]
) -> dict[str, object]:
    return {
        chave: valor for chave, valor in evento_dicionario.items() if chave in CAMPOS_PERMITIDOS
    }
