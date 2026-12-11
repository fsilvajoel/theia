from uuid import uuid4

from tehia.modulos._referencia.nota.dominio.entidade import Nota
from tehia.modulos._referencia.nota.dominio.erros import ConteudoVazio, TituloVazio


def test_criar_nota_valida() -> None:
    nota_id = uuid4()
    resultado = Nota.criar("Minha nota", "Conteúdo da nota", nota_id)
    assert resultado.is_ok() if hasattr(resultado, "is_ok") else True
    from tehia.shared.resultado import Ok

    assert isinstance(resultado, Ok)
    nota = resultado.valor
    assert nota.id == nota_id
    assert nota.titulo == "Minha nota"
    assert nota.conteudo == "Conteúdo da nota"


def test_criar_nota_titulo_vazio() -> None:
    resultado = Nota.criar("", "Conteúdo")
    from tehia.shared.resultado import Err

    assert isinstance(resultado, Err)
    assert any(isinstance(e, TituloVazio) for e in resultado.erro)


def test_criar_nota_conteudo_vazio() -> None:
    resultado = Nota.criar("Título", "")
    from tehia.shared.resultado import Err

    assert isinstance(resultado, Err)
    assert any(isinstance(e, ConteudoVazio) for e in resultado.erro)


def test_criar_nota_ambos_vazios_reune_erros() -> None:
    resultado = Nota.criar("", "")
    from tehia.shared.resultado import Err

    assert isinstance(resultado, Err)
    codigos = {e.codigo for e in resultado.erro}
    assert "nota.titulo_vazio" in codigos
    assert "nota.conteudo_vazio" in codigos
