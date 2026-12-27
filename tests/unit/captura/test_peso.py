import pytest

from tehia.modulos.captura.tarefa.dominio.peso import PESO_INVALIDO, PesoTarefa, validar_peso
from tehia.shared.resultado import Err, Ok


@pytest.mark.parametrize(
    ("valor", "esperado_tipo", "esperado_ok"),
    [
        (1, PesoTarefa.LEVE, True),
        (3, PesoTarefa.MEDIA, True),
        (5, PesoTarefa.CRITICA, True),
        (10, None, False),
        (True, None, False),
    ],
)
def test_validar_peso(valor: object, esperado_tipo: PesoTarefa | None, esperado_ok: bool) -> None:
    resultado = validar_peso(valor)
    if esperado_ok:
        assert isinstance(resultado, Ok)
        assert resultado.valor is esperado_tipo
    else:
        assert isinstance(resultado, Err)
        assert resultado.erro == PESO_INVALIDO
