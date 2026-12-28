"""Vigia externo da API: avisa o dono no Telegram quando ela cai e quando volta.

Roda uma conferência por execução (um timer do systemd repete), fora dos contêineres do app e,
de preferência, em outra máquina. Só usa a biblioteca padrão. Configuração só por ambiente:
``MONITOR_TARGET_URL``, ``TELEGRAM_BOT_TOKEN`` e ``TELEGRAM_CHAT_ID``; opcionais
``MONITOR_STATE_FILE``, ``MONITOR_FAILURE_THRESHOLD`` e ``TELEGRAM_API_BASE``.
Nada de URL ou token é escrito na saída.
"""

import json
import os
import sys
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path

_REQUIRED = ("MONITOR_TARGET_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")
_TIMEOUT_SECONDS = 10
_DEFAULT_THRESHOLD = 3


@dataclass
class State:
    failures: int = 0
    alerted: bool = False


def load_state(path: Path) -> State:
    """Arquivo ausente ou ilegível recomeça do zero."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return State(failures=int(data["failures"]), alerted=bool(data["alerted"]))
    except (OSError, ValueError, KeyError, TypeError):
        return State()


def save_state(path: Path, state: State) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(asdict(state)), encoding="utf-8")
    temporary.replace(path)


def is_healthy(url: str) -> bool:
    """Exige 200 com ``{"status": "ok"}``: página de erro ou de outro serviço conta como queda."""
    try:
        with urllib.request.urlopen(url, timeout=_TIMEOUT_SECONDS) as response:  # noqa: S310
            body = json.loads(response.read(1024))
            return response.status == 200 and isinstance(body, dict) and body.get("status") == "ok"
    except (OSError, HTTPException, ValueError):
        return False


def send_telegram(env: Mapping[str, str], text: str) -> bool:
    base = env.get("TELEGRAM_API_BASE") or "https://api.telegram.org"
    try:
        request = urllib.request.Request(  # noqa: S310 (endereço vem da configuração)
            f"{base}/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage",
            data=json.dumps({"chat_id": env["TELEGRAM_CHAT_ID"], "text": text}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=_TIMEOUT_SECONDS):  # noqa: S310
            return True
    except (OSError, HTTPException, ValueError) as error:
        # Só o tipo: a mensagem do erro pode trazer a URL com o token.
        print(f"telegram falhou: {type(error).__name__}", file=sys.stderr)  # noqa: T201
        return False


def run_check(env: Mapping[str, str], state_file: Path, threshold: int) -> int:
    """Uma rodada. Alerta uma vez por queda; envio que falha é repetido na rodada seguinte."""
    state = load_state(state_file)
    now = datetime.now(UTC).strftime("%H:%M UTC")
    delivered = True
    if is_healthy(env["MONITOR_TARGET_URL"]):
        state.failures = 0
        if state.alerted:
            delivered = send_telegram(env, f"Tehia: a API voltou ({now}).")
            state.alerted = not delivered
    else:
        state.failures += 1
        if not state.alerted and state.failures >= threshold:
            delivered = send_telegram(env, f"Tehia: a API não responde ({now}).")
            state.alerted = delivered
    save_state(state_file, state)
    return 0 if delivered else 1


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    arguments = sys.argv[1:] if argv is None else argv
    environment = os.environ if env is None else env
    missing = [name for name in _REQUIRED if not environment.get(name)]
    if missing:
        print(f"faltam variáveis: {', '.join(missing)}", file=sys.stderr)  # noqa: T201
        return 2
    if "--test" in arguments:
        return 0 if send_telegram(environment, "Tehia: teste de alerta do vigia.") else 1
    # O systemd define STATE_DIRECTORY quando a unidade usa StateDirectory=.
    default_state = Path(environment.get("STATE_DIRECTORY") or ".") / "monitor-state.json"
    state_file = Path(environment.get("MONITOR_STATE_FILE") or default_state)
    threshold = int(environment.get("MONITOR_FAILURE_THRESHOLD") or _DEFAULT_THRESHOLD)
    return run_check(environment, state_file, threshold)


if __name__ == "__main__":
    sys.exit(main())
