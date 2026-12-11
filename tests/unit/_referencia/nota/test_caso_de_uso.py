from tehia.modulos._referencia.nota.casos_de_uso.criar_nota import (
    CriarNotaCasoDeUso,
    CriarNotaIn,
)
from tehia.modulos._referencia.nota.dominio.entidade import Nota
from tehia.shared.resultado import Err, Ok


class FakeRepositorio:
    def __init__(self) -> None:
        self.salvo: Nota | None = None

    def salvar(self, nota: Nota) -> None:
        self.salvo = nota

    def buscar_por_id(self, nota_id: object) -> Nota | None:
        return None


def test_caso_de_uso_criar_nota_sucesso() -> None:
    repo = FakeRepositorio()
    caso = CriarNotaCasoDeUso(repo)
    resultado = caso.executar(CriarNotaIn(titulo="Título", conteudo="Conteúdo"))
    assert isinstance(resultado, Ok)
    assert repo.salvo is not None
    assert repo.salvo.titulo == "Título"


def test_caso_de_uso_criar_nota_erro() -> None:
    repo = FakeRepositorio()
    caso = CriarNotaCasoDeUso(repo)
    resultado = caso.executar(CriarNotaIn(titulo="", conteudo=""))
    assert isinstance(resultado, Err)
    assert repo.salvo is None
