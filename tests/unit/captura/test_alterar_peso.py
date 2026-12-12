from uuid import uuid4

from tehia.modulos.captura.casos_de_uso.alterar_peso import (
    TAREFA_INDISPONIVEL,
    AlterarPesoCasoDeUso,
    AlterarPesoIn,
)
from tehia.modulos.captura.dominio.peso import PESO_INVALIDO
from tehia.modulos.captura.providers.repositorio import TarefaRepositorio
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.resultado import Err, Ok


class TarefaRepositorioFake(TarefaRepositorio):
    def __init__(self, encontrada: bool = True) -> None:
        self.encontrada = encontrada
        self.pesos_alterados: list[PesoTarefa] = []

    def alterar_peso(
        self,
        usuario_id: object,
        tarefa_id: object,
        peso: PesoTarefa,
    ) -> bool:
        if self.encontrada:
            self.pesos_alterados.append(peso)
        return self.encontrada

    def concluir(self, usuario_id: object, tarefa_id: object) -> PesoTarefa | None:
        return None


def test_alterar_peso_aceita_apenas_pesos_definidos() -> None:
    repositorio = TarefaRepositorioFake()
    caso = AlterarPesoCasoDeUso(repositorio)

    resultado = caso.executar(AlterarPesoIn(usuario_id=uuid4(), tarefa_id=uuid4(), peso=3))

    assert isinstance(resultado, Ok)
    assert repositorio.pesos_alterados == [PesoTarefa.MEDIA]


def test_alterar_peso_recusa_valor_invalido_sem_chamar_repositorio() -> None:
    repositorio = TarefaRepositorioFake()
    caso = AlterarPesoCasoDeUso(repositorio)

    resultado = caso.executar(AlterarPesoIn(usuario_id=uuid4(), tarefa_id=uuid4(), peso=10))

    assert isinstance(resultado, Err)
    assert resultado.erro == PESO_INVALIDO
    assert repositorio.pesos_alterados == []


def test_alterar_peso_nao_expoe_tarefa_de_outra_pessoa() -> None:
    repositorio = TarefaRepositorioFake(encontrada=False)
    caso = AlterarPesoCasoDeUso(repositorio)

    resultado = caso.executar(AlterarPesoIn(usuario_id=uuid4(), tarefa_id=uuid4(), peso=1))

    assert isinstance(resultado, Err)
    assert resultado.erro == TAREFA_INDISPONIVEL
