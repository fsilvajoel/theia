"""O ``logging`` padrão passa pelo mesmo funil: sem mensagem livre, argumento ou traceback."""

import json
import logging
import sys
import warnings

import pytest
import structlog

from tehia.observabilidade.logs import configurar_logs

SECRETS = ("token-ficticio", "+5511999999999", "texto-privado")


@pytest.fixture
def _logs() -> None:
    structlog.reset_defaults()
    configurar_logs("worker")


def _lines(output: str) -> list[dict[str, object]]:
    return [json.loads(line) for line in output.splitlines()]


@pytest.mark.usefixtures("_logs")
def test_library_record_keeps_only_origin_level_and_error_type(
    capsys: pytest.CaptureFixture[str],
) -> None:
    try:
        raise ValueError("texto-privado +5511999999999")
    except ValueError:
        logging.getLogger("biblioteca").exception(
            "GET https://exemplo.invalid/ping/%s", "token-ficticio", extra={"tarefa": "texto"}
        )

    output = capsys.readouterr().out
    [line] = _lines(output)
    assert set(line) == {"timestamp", "nivel", "servico", "origem", "evento", "tipo"}
    assert (line["nivel"], line["servico"], line["origem"]) == ("error", "worker", "biblioteca")
    assert line["tipo"] == "ValueError"
    assert not any(secret in output for secret in SECRETS)


@pytest.mark.usefixtures("_logs")
def test_procrastinate_record_keeps_only_task_job_and_attempt(
    capsys: pytest.CaptureFixture[str],
) -> None:
    job = {
        "id": 7,
        "task_name": "tarefa_ficticia",
        "attempts": 2,
        "lock": "+5511999999999",
        "task_kwargs": {"texto": "texto-privado"},
        "call_string": "tarefa_ficticia[7](texto='texto-privado')",
    }
    logging.getLogger("procrastinate.worker").info(
        "Starting job texto-privado", extra={"action": "start_job", "job": job}
    )

    output = capsys.readouterr().out
    [line] = _lines(output)
    assert (line["tarefa"], line["id_job"], line["tentativa"]) == ("tarefa_ficticia", 7, 2)
    assert line["acao"] == "start_job"
    assert not any(secret in output for secret in SECRETS)


@pytest.mark.usefixtures("_logs")
def test_positional_event_name_becomes_evento(capsys: pytest.CaptureFixture[str]) -> None:
    structlog.get_logger().warning("monitor.ping_falhou", tipo="ConnectError")

    [line] = _lines(capsys.readouterr().out)
    assert line["evento"] == "monitor.ping_falhou"
    assert line["servico"] == "worker"
    assert "event" not in line


@pytest.mark.usefixtures("_logs")
def test_uncaught_error_and_warning_do_not_show_messages(
    capsys: pytest.CaptureFixture[str],
) -> None:
    error = RuntimeError("texto-privado")
    sys.excepthook(type(error), error, None)
    with warnings.catch_warnings():
        warnings.simplefilter("always")
        logging.captureWarnings(False)
        logging.captureWarnings(True)
        warnings.warn("token-ficticio", stacklevel=1)

    captured = capsys.readouterr()
    assert _lines(captured.out)[0]["tipo"] == "RuntimeError"
    assert not any(secret in captured.out + captured.err for secret in SECRETS)


def test_access_log_is_off_even_when_uvicorn_configured_it() -> None:
    access = logging.getLogger("uvicorn.access")
    access.addHandler(logging.StreamHandler())
    configurar_logs("api")

    assert not access.hasHandlers()


@pytest.mark.usefixtures("_logs")
def test_record_with_exc_info_false_is_written(capsys: pytest.CaptureFixture[str]) -> None:
    logging.getLogger("procrastinate.worker").info(
        "Job ended", exc_info=False, extra={"action": "job_success"}
    )

    captured = capsys.readouterr()
    assert captured.err == ""
    [line] = _lines(captured.out)
    assert line["acao"] == "job_success"
