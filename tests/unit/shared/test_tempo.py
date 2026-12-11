from datetime import UTC, datetime

from tehia.shared.tempo import agora_utc, dia_local


def test_agora_utc_retorna_utc() -> None:
    instante = agora_utc()
    assert instante.tzinfo is not None
    assert instante.utcoffset() == UTC.utcoffset(None)


def test_dia_local_sao_paulo() -> None:
    # 2026-12-11 02:00 UTC = 2026-12-10 23:00 em Sao Paulo (UTC-3)
    instante = datetime(2026, 12, 11, 2, 0, 0, tzinfo=UTC)
    assert dia_local(instante, "America/Sao_Paulo") == "2026-12-10"


def test_dia_local_nao_naive() -> None:
    instante = datetime(2026, 12, 11, 2, 0, 0, tzinfo=UTC)
    assert dia_local(instante, "America/Sao_Paulo") == "2026-12-10"
