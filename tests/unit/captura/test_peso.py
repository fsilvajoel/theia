from tehia.modulos.captura.tarefa.dominio.peso import PESO_INVALIDO, PesoTarefa, validar_peso
from tehia.shared.resultado import Err, Ok


def test_peso_leve_valido() -> None:
    resultado = validar_peso(1)
    assert isinstance(resultado, Ok)
    assert resultado.valor is PesoTarefa.LEVE


def test_peso_medio_valido() -> None:
    resultado = validar_peso(3)
    assert isinstance(resultado, Ok)
    assert resultado.valor is PesoTarefa.MEDIA


def test_peso_critico_valido() -> None:
    resultado = validar_peso(5)
    assert isinstance(resultado, Ok)
    assert resultado.valor is PesoTarefa.CRITICA


def test_peso_fora_da_escala() -> None:
    resultado = validar_peso(10)
    assert isinstance(resultado, Err)
    assert resultado.erro == PESO_INVALIDO


def test_booleano_nao_e_peso_valido() -> None:
    resultado = validar_peso(True)
    assert isinstance(resultado, Err)
    assert resultado.erro == PESO_INVALIDO
