from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok
from tehia.shared.validar import validar


def test_validar_todos_ok_devolve_tupla_de_valores() -> None:
    r1: Ok[object] = Ok(1)
    r2: Ok[object] = Ok("a")
    resultado: Ok[tuple[object, ...]] | Err[list[Erro]] = validar(r1, r2)
    assert isinstance(resultado, Ok)
    assert resultado.valor == (1, "a")


def test_validar_um_err_devolve_todos_os_erros() -> None:
    e1 = Erro(codigo="E1", mensagem="erro 1")
    e2 = Erro(codigo="E2", mensagem="erro 2")
    r1: Ok[object] = Ok(1)
    r2: Err[Erro] = Err(e1)
    r3: Err[Erro] = Err(e2)
    resultado: Ok[tuple[object, ...]] | Err[list[Erro]] = validar(r1, r2, r3)
    assert isinstance(resultado, Err)
    assert resultado.erro == [e1, e2]


def test_validar_todos_err_reune_todos_os_erros() -> None:
    e1 = Erro(codigo="E1", mensagem="erro 1")
    e2 = Erro(codigo="E2", mensagem="erro 2")
    r1: Err[Erro] = Err(e1)
    r2: Err[Erro] = Err(e2)
    resultado: Ok[tuple[object, ...]] | Err[list[Erro]] = validar(r1, r2)
    assert isinstance(resultado, Err)
    assert resultado.erro == [e1, e2]
