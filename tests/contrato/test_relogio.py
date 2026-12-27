from datetime import UTC, timedelta

from tehia.adaptadores.relogio.sistema import RelogioSistema


def test_relogio_sistema_retorna_hora_utc_com_fuso() -> None:
    instante = RelogioSistema().agora()
    assert instante.tzinfo is UTC
    assert instante.utcoffset() == timedelta(0)
