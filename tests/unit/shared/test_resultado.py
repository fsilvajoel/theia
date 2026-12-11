from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok


def test_ok_contem_valor() -> None:
    resultado: Ok[int] = Ok(42)
    assert resultado.valor == 42


def test_err_contem_erro() -> None:
    erro = Erro(codigo="E001", mensagem="algo deu errado")
    resultado: Err[Erro] = Err(erro)
    assert resultado.erro == erro
