"""Contagem de ausências consecutivas (função pura, sem relógio do sistema)."""

from datetime import UTC, datetime, timedelta

import pytest

from tehia.shared.portas.lembretes import OcorrenciaLembrada, contar_ausencias

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)


def _ocorrencia(toque: int, minutos: int, respondida: bool = False) -> OcorrenciaLembrada:
    enviado = AGORA - timedelta(minutes=minutos)
    return OcorrenciaLembrada(toque, enviado, enviado if respondida else None)


@pytest.mark.parametrize(
    ("ocorrencias", "esperado"),
    [
        ([], 0),
        ([_ocorrencia(3, 30)], 1),
        ([_ocorrencia(3, 29)], 0),
        ([_ocorrencia(1, 120)], 1),
        ([_ocorrencia(2, 119)], 0),
        ([_ocorrencia(3, 40), _ocorrencia(3, 90)], 2),
        ([_ocorrencia(1, 5), _ocorrencia(3, 40), _ocorrencia(3, 90)], 2),
        ([_ocorrencia(3, 40, respondida=True), _ocorrencia(3, 90)], 0),
        ([_ocorrencia(3, 40), _ocorrencia(3, 90, respondida=True), _ocorrencia(3, 200)], 1),
    ],
)
def test_contar_ausencias(ocorrencias: list[OcorrenciaLembrada], esperado: int) -> None:
    assert contar_ausencias(ocorrencias, AGORA) == esperado
