import pytest

from tehia.modulos.pontuacao.dominio.meta import ajustar_meta, sugerir_meta


@pytest.mark.parametrize(
    ("historico", "fator", "meta"),
    [
        ([], 1.0, 10),
        ([], 0.6, 10),
        ([0], 1.0, 3),
        ([1, 1, 1], 1.0, 3),
        ([8, 9], 1.0, 9),
        ([10, 10, 10, 10, 10, 10, 10], 0.6, 6),
        ([10, 10], 1.1, 11),
        ([100, 7, 7, 7, 7, 7, 7, 7], 1.0, 7),
    ],
)
def test_meta_sugerida(historico: list[int], fator: float, meta: int) -> None:
    assert sugerir_meta(historico, fator) == meta


@pytest.mark.parametrize(("pedida", "gravada"), [(-5, 3), (2, 3), (3, 3), (15, 15), (10**6, 1000)])
def test_meta_escolhida_respeita_os_limites(pedida: int, gravada: int) -> None:
    assert ajustar_meta(pedida) == gravada
