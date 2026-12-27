from datetime import UTC, datetime

from tehia.shared.tempo import dia_local


def test_dia_local_sao_paulo() -> None:
    # 2026-12-11 02:00 UTC = 2026-12-10 23:00 em Sao Paulo (UTC-3)
    instante = datetime(2026, 12, 11, 2, 0, 0, tzinfo=UTC)
    assert dia_local(instante, "America/Sao_Paulo") == "2026-12-10"
