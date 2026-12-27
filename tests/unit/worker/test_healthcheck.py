"""Healthcheck leve do worker (heartbeat no banco)."""

import pytest

from tehia.apps.worker import healthcheck


class _Resultado:
    def __init__(self, linha: tuple[bool] | None) -> None:
        self._linha = linha

    def fetchone(self) -> tuple[bool] | None:
        return self._linha


class _Conexao:
    def __init__(self, linha: tuple[bool] | None) -> None:
        self.linha = linha
        self.args: tuple[object, ...] = ()

    def __enter__(self) -> "_Conexao":
        return self

    def __exit__(self, *_: object) -> None:
        return None

    def execute(self, _sql: str, params: tuple[object, ...]) -> _Resultado:
        self.args = params
        return _Resultado(self.linha)


def _fake_connect(
    monkeypatch: pytest.MonkeyPatch, linha: tuple[bool] | None, vistos: list[str]
) -> _Conexao:
    conexao = _Conexao(linha)

    def connect(info: str, **_: object) -> _Conexao:
        vistos.append(info)
        return conexao

    monkeypatch.setattr("psycopg.connect", connect)
    return conexao


def test_conninfo_remove_driver_sqlalchemy() -> None:
    assert healthcheck.conninfo("postgresql+psycopg://u:p@h/db") == "postgresql://u:p@h/db"


def test_worker_vivo_true_e_passa_janela(monkeypatch: pytest.MonkeyPatch) -> None:
    vistos: list[str] = []
    conexao = _fake_connect(monkeypatch, (True,), vistos)
    assert healthcheck.worker_vivo("postgresql+psycopg://u:p@h/db", 30) is True
    assert vistos == ["postgresql://u:p@h/db"]
    assert conexao.args == (30,)


def test_worker_vivo_false_sem_heartbeat_recente(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_connect(monkeypatch, (False,), [])
    assert healthcheck.worker_vivo("postgresql://x") is False


def test_main_saida_0_quando_vivo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setattr(healthcheck, "worker_vivo", lambda _url: True)
    assert healthcheck.main() == 0


def test_main_saida_1_quando_morto_ou_erro(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://x")
    monkeypatch.setattr(healthcheck, "worker_vivo", lambda _url: False)
    assert healthcheck.main() == 1

    def explode(_url: str) -> bool:
        raise OSError("banco fora")

    monkeypatch.setattr(healthcheck, "worker_vivo", explode)
    assert healthcheck.main() == 1
